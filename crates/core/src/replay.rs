//! Playing a run back. The rules are exact, so what was pressed at every step is the whole recording: starting from the same first
//! moment, the same run happens again. `highlights` drives it once more in secret and keeps the best drifts.
use crate::car::Input;
use crate::game::*;
use crate::math::*;

/// Game steps per second.
const HZ: usize = 120;
/// The run is judged in slices of a quarter of a second.
const SLICE: usize = HZ / 4;
/// Slices in one highlight, and how much of the run before it is played unseen, so that smoke and tyre marks are already there.
const LONG: usize = 22;
pub const RUN_UP: usize = HZ * 3 / 2;

/// A run being recorded: how it began and every input since.
#[derive(Clone)]
pub struct Tape { pub start: Game, pub steps: Vec<Input> }
impl Tape {
    pub fn new(g: &Game) -> Self { let mut start = g.clone(); start.events.clear(); Tape { start, steps: Vec::with_capacity(HZ * 60) } }
    /// `Game::update`, remembering what was pressed.
    pub fn drive(&mut self, g: &mut Game, dt: f32, input: Input) {
        let steps = &mut self.steps;
        g.update_with(dt, |g| { if g.phase == Phase::Run { steps.push(input); } input });
    }
    pub fn at(&self, i: usize) -> Input { self.steps.get(i).copied().unwrap_or_default() }
}

/// One highlight.
#[derive(Clone)]
pub struct Take {
    /// The game `RUN_UP` steps before the picture starts (less at the very start of a run), and the step it is at.
    pub game: Game, pub from: usize,
    /// First and last step shown, and the one that deserves a slower look.
    pub begin: usize, pub end: usize, pub peak: usize,
    pub points: f32, pub mult: f32, pub angle: f32, pub speed: f32,
    pub best: bool,
}

#[derive(Clone, Copy, Default)]
struct Slice { points: f32, worth: f32, slide: f32, mult: f32, angle: f32, speed: f32, region: u8, bad: bool }

/// Up to `n` of the best moments, in the order they happened.
pub fn highlights(tape: &Tape, n: usize) -> Vec<Take> {
    let mut g = tape.start.clone();
    let mut run: Vec<Slice> = Vec::with_capacity(tape.steps.len() / SLICE + 1);
    for (i, input) in tape.steps.iter().enumerate() {
        if i % SLICE == 0 { run.push(Slice { region: g.region as u8, ..Default::default() }); }
        let x = run.last_mut().unwrap();
        let (before, mult) = (g.pending, g.mult);
        g.tick(*input);
        let got = (g.pending - before).max(0.0) * mult;
        x.points += got;
        x.worth += got.powf(0.8);
        if g.car.drifting && !g.car.spun { x.slide += 1.0 / SLICE as f32; if g.car.slip.abs() > x.angle { x.angle = g.car.slip.abs(); } }
        x.mult = x.mult.max(g.mult);
        x.speed = x.speed.max(g.car.speed);
        for e in g.events.drain(..) {
            match e {
                Event::Crash(_) | Event::Spin | Event::Smash { .. } => x.bad = true,
                Event::Contact { .. } | Event::Scrape(_) => x.worth -= 60.0,
                Event::Clip { .. } | Event::Switch { .. } | Event::Threaded { .. } => x.worth += 90.0,
                Event::NearMiss { .. } | Event::Save => x.worth += 140.0,
                Event::Boost(_) => x.worth += 50.0,
                _ => {}
            }
        }
    }
    // The best stretch, then the best of what is left, and so on; other surroundings are worth something too.
    let len = LONG.min(run.len());
    if len < 8 { return vec![]; }
    let value = |a: usize| -> f32 {
        let w = &run[a..a + len];
        if w.iter().any(|x| x.bad) || w.iter().map(|x| x.slide).sum::<f32>() < 5.0 { return 0.0; }
        // It should start and end in the slide or near it, not on a straight.
        w.iter().map(|x| x.worth).sum::<f32>() * if w[1..4].iter().any(|x| x.slide > 0.5) { 1.0 } else { 0.8 }
    };
    let worth: Vec<f32> = (0..=run.len() - len).map(value).collect();
    let mut picks: Vec<usize> = vec![];
    while picks.len() < n {
        let score = |a: usize| -> f32 {
            if picks.iter().any(|p| p.abs_diff(a) < len + 4) { return 0.0; }
            worth[a] * 0.7f32.powi(picks.iter().filter(|p| run[**p + len / 2].region == run[a + len / 2].region).count() as i32)
        };
        let Some((a, v)) = (0..worth.len()).map(|a| (a, score(a))).max_by(|a, b| a.1.total_cmp(&b.1)) else { break };
        if v <= 0.0 { break; }
        picks.push(a);
    }
    let points = |a: usize| run[a..a + len].iter().map(|x| x.points).sum::<f32>();
    let best = picks.iter().copied().max_by(|a, b| points(*a).total_cmp(&points(*b)));
    picks.sort();
    // Once more from the top, stopping by to pick up the game as it was before each of them.
    let mut g = tape.start.clone();
    let mut now = 0;
    picks.iter().map(|&a| {
        let (begin, end) = (a * SLICE, (a + len) * SLICE);
        let from = begin.saturating_sub(RUN_UP);
        while now < from { g.tick(tape.steps[now]); g.events.clear(); now += 1; }
        let w = &run[a..a + len];
        let peak = (3..len - 3).max_by(|x, y| { let v = |i: usize| w[i - 1].worth + w[i].worth * 1.5 + w[i + 1].worth + w[i].angle * 40.0; v(*x).total_cmp(&v(*y)) }).unwrap_or(len / 2);
        let max = |f: fn(&Slice) -> f32| w.iter().map(f).fold(0.0, f32::max);
        Take { game: g.clone(), from, begin, end, peak: (a + peak) * SLICE + SLICE / 2, points: points(a), mult: max(|x| x.mult), angle: max(|x| x.angle), speed: max(|x| x.speed), best: best == Some(a) }
    }).collect()
}

/// Is anything solid within `r` of `p`, or between `p` and the car? Returns how close it is, 0 for inside, and whether the view is blocked.
pub fn clear(g: &Game, p: glam::Vec3) -> (f32, bool) {
    let car = g.pose().0 + glam::Vec3::Y * 0.7;
    let mut near = 99.0f32;
    let mut hidden = false;
    let mut solid = |c: glam::Vec3, yaw: f32, h: glam::Vec3| {
        // Everything stands upright, so a box in the thing's own directions is enough.
        let (s, k) = yaw.sin_cos();
        let own = |v: glam::Vec3| { let d = v - c; glam::Vec3::new(d.x * k + d.z * s, d.y, d.z * k - d.x * s) };
        let (a, b) = (own(p), own(car));
        near = near.min((a.abs() - h).max(glam::Vec3::ZERO).length());
        // Slab test of the line of sight against the box.
        let d = b - a;
        let (mut t0, mut t1) = (0.0f32, 1.0f32);
        for i in 0..3 {
            if d[i].abs() < 1e-5 { if a[i].abs() > h[i] { return; } continue; }
            let (x, y) = ((-h[i] - a[i]) / d[i], (h[i] - a[i]) / d[i]);
            t0 = t0.max(x.min(y)); t1 = t1.min(x.max(y));
        }
        if t0 < t1 { hidden = true; }
    };
    for t in &g.traffic { let r = t.rigid(); if (r.c - p).length_squared() < 3600.0 { solid(r.c, t.yaw, r.h); } }
    if let Some(r) = &g.rival { solid(r.car.pos + glam::Vec3::Y * 0.65, r.car.yaw, glam::Vec3::new(2.2, 0.65, 0.9)); }
    for b in &g.hazards.bodies { if (b.p - p).length_squared() < 1600.0 { let h = b.body.h; solid(b.p + glam::Vec3::Y * h.y, b.yaw, h); } }
    for q in &g.gates { solid(q.p + glam::Vec3::Y * 0.9, 0.0, glam::Vec3::new(0.45, 0.9, 0.45)); }
    (near, hidden)
}

/// Is the line between two points over the road, where nothing but what `clear` knows can be in the way?
pub fn open(g: &Game, a: glam::Vec3, b: glam::Vec3) -> bool {
    (0..=6).all(|i| { let p = lerp3(a, b, i as f32 / 6.0); let (s, l) = g.track.project(p.x, p.z, g.car.s); l.abs() < g.track.at(s).hw + 0.4 })
}
