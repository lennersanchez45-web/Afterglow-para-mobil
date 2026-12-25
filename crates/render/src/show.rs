//! The replay after a run: the best drifts once more, through film cameras. For every shot a couple of dozen cameras are tried out in
//! secret; the one that keeps the car in clear view, and is not the kind just seen, gets the shot.
use crate::film::{Film, Kind};
use crate::look::Camera;
use crate::Stage;
use afterglow_core::math::*;
use afterglow_core::replay::*;
use afterglow_core::track::Region;
use afterglow_core::world::World;
use afterglow_core::{Event, Game};

const HZ: f32 = 120.0;
/// Seconds of a take that run in the dark, so light and mirrors have settled when the picture opens.
const DARK: f32 = 0.35;
/// How often a camera is judged while trying it out, in game steps.
const LOOK: usize = 8;

struct Shot { from: usize, to: usize, film: Film }
pub struct Show {
    tape: Tape,
    pub takes: Vec<Take>,
    pub at: usize,
    step: usize,
    shots: Vec<Shot>,
    shot: usize,
    slow: bool,
    /// The world around the next take, built bit by bit while this one plays.
    next: Option<World>,
    /// Speed of time in the last frame, and how dark the picture should be.
    pub rate: f32,
    pub dark: f32,
    rng: Rng,
    seen: Vec<u8>,
}

impl Show {
    pub fn new(tape: Tape) -> Option<Self> {
        let takes = highlights(&tape, 5);
        let rng = Rng::new(tape.start.track.seed ^ tape.steps.len() as u64 ^ 0xCA3E);
        (!takes.is_empty()).then(|| Show { tape, takes, at: 0, step: 0, shots: vec![], shot: 0, slow: false, next: None, rate: 1.0, dark: 1.0, rng, seen: vec![] })
    }
    /// The run it is cut from, and the step it is at.
    pub fn reel(&self) -> (&Tape, usize) { (&self.tape, self.step) }
    pub fn take(&self) -> &Take { &self.takes[self.at] }
    /// How far through this take we are, 0 to 1.
    pub fn through(&self) -> f32 { let t = self.take(); ((self.step as f32 - t.begin as f32) / (t.end - t.begin) as f32).clamp(0.0, 1.0) }

    /// Go to take `k`.
    pub fn open(&mut self, k: usize, g: &mut Game, st: &mut Stage, aspect: f32) {
        self.at = k.min(self.takes.len() - 1);
        self.shots = self.direct();
        let t = &self.takes[self.at];
        *g = t.game.clone();
        self.step = t.from;
        self.slow = t.best || self.at % 2 == 1;
        self.shot = usize::MAX;
        self.dark = 1.0;
        let world = self.next.take().filter(|_| self.at > 0).unwrap_or_else(|| World::new(g.track.seed));
        st.swap(g, world);
        st.cam.orbit = None;
        // Smoke and tyre marks from just before.
        let quiet = t.begin.saturating_sub((DARK * HZ) as usize);
        while self.step < quiet { for e in self.play(1.0 / 60.0, g) { st.event(&e, g); } st.tick(g, 1.0 / 60.0, aspect); }
    }
    fn play(&mut self, dt: f32, g: &mut Game) -> Vec<Event> {
        let (tape, step) = (&self.tape, &mut self.step);
        g.update_with(dt, |_| { *step += 1; tape.at(*step - 1) });
        std::mem::take(&mut g.events)
    }
    /// One frame. Returns what happened in it, whether the camera has just cut, and whether this take is over.
    pub fn frame(&mut self, real: f32, g: &mut Game, st: &mut Stage, aspect: f32) -> (Vec<Event>, bool, bool) {
        let (begin, end, peak) = { let t = self.take(); (t.begin, t.end, t.peak) };
        let x = (self.step as f32 - peak as f32) / HZ;
        self.rate = if self.slow { 1.0 - 0.70 * smooth(-0.45, -0.10, x) * (1.0 - smooth(0.25, 0.60, x)) } else { 1.0 };
        let dt = real * self.rate;
        let events = self.play(dt, g);
        for e in &events { st.event(e, g); }
        let k = self.shots.iter().position(|s| self.step < s.to).unwrap_or(self.shots.len() - 1);
        let cut = k != self.shot;
        self.shot = k;
        let s = &mut self.shots[k];
        let u = (self.step as f32 - s.from as f32) / (s.to - s.from) as f32;
        let mut cam = st.cam;
        s.film.frame(&mut cam, g, u, dt, st.time);
        st.held = Some(cam);
        st.tick(g, dt, aspect);
        // The next stretch of road is built in the gaps between frames.
        if let Some(n) = self.takes.get(self.at + 1) {
            let w = self.next.get_or_insert_with(|| World::new(n.game.track.seed));
            w.update(&n.game.track, n.game.car.s, 1);
        }
        let left = (end as f32 - self.step as f32) / HZ;
        let shown = (self.step as f32 - begin as f32) / HZ;
        self.dark = (1.0 - smooth(0.0, 0.22, shown)).max(smooth(0.22, 0.03, left));
        (events, cut, self.step >= end)
    }

    /// Cut the take into shots and find a camera for each.
    fn direct(&mut self) -> Vec<Shot> {
        let t = self.takes[self.at].clone();
        let r = &mut self.rng;
        let len = (t.end - t.begin) as f32;
        let mut cuts: Vec<usize> = [[0.36, 0.70], [0.30, 0.64], [0.40, 0.74]][r.below(3)].iter().map(|c| t.begin + (c * len) as usize).collect();
        // Never cut away in the very moment worth seeing.
        for c in &mut cuts { let d = *c as i32 - t.peak as i32; if d.abs() < 50 { *c = (t.peak as i32 + if d < 0 { -50 } else { 60 }) as usize; } }
        cuts.retain(|c| *c > t.begin + 120 && *c + 120 < t.end);
        cuts.insert(0, t.begin); cuts.push(t.end); cuts.dedup();
        let mut g = t.game.clone();
        let mut step = t.from;
        let mut to = |g: &mut Game, k: usize| { while step < k { g.tick(self.tape.at(step)); g.events.clear(); step += 1; } };
        let mut shots = vec![];
        for w in cuts.windows(2) {
            let (from, end) = (if w[0] == t.begin { t.begin.saturating_sub((DARK * HZ) as usize).max(t.from) } else { w[0] }, w[1]);
            to(&mut g, from);
            // Where the car will come by, for cameras that wait for it.
            let mut ahead = g.clone();
            let mut path = vec![];
            for i in from..end { if (i - from) % LOOK == 0 { path.push((ahead.car.s, ahead.car.pos, ahead.car.slip)); } ahead.tick(self.tape.at(i)); ahead.events.clear(); }
            let mut tries = vec![];
            let slide = path.iter().map(|p| p.2).sum::<f32>().signum();
            for side in [-1.0f32, 1.0] {
                let j = |r: &mut Rng, a: f32, b: f32| r.range(a, b);
                let a = j(r, 24.0, 44.0); tries.push((0, 1.0, Film::of(Kind::Rig, &[(side * a, side * (a + 14.0)), (0.45, 0.55), (5.0, 4.6), (42.0, 42.0)])));
                let a = j(r, 78.0, 96.0); tries.push((1, 0.7, Film::of(Kind::Rig, &[(side * a, side * (a - 22.0)), (0.62, 0.55), (4.9, 4.7), (43.0, 43.0)])));
                let a = j(r, 128.0, 150.0); tries.push((2, 0.85, Film::of(Kind::Rig, &[(side * a, side * (a + 16.0)), (0.55, 0.75), (4.7, 5.1), (46.0, 46.0)])));
                tries.push((3, 0.75, Film::of(Kind::Body, &[(side * 126.0, side * 130.0), (0.36, 0.40), (2.45, 2.55), (50.0, 50.0), (0.36, 0.36)])));
                tries.push((4, 0.55, Film::of(Kind::Body, &[(side * 48.0, side * 44.0), (0.40, 0.44), (2.75, 2.9), (50.0, 50.0), (0.42, 0.42)])));
                let a = j(r, 150.0, 172.0); tries.push((5, 0.8, Film::of(Kind::Rig, &[(side * a, side * (a - 24.0)), (2.7, 3.9), (7.6, 9.4), (43.0, 43.0)])));
                let a = j(r, 14.0, 30.0); tries.push((6, 0.75, Film::of(Kind::Rig, &[(side * a, side * (a + 12.0)), (2.1, 2.7), (7.2, 8.2), (40.0, 40.0)])));
                for part in [0.6f32, 0.78, 0.92] {
                    let (s, p, _) = path[((path.len() - 1) as f32 * part) as usize];
                    let q = g.track.at(s);
                    let spot = q.at(side * (q.hw - 0.45), j(r, 0.45, 0.8));
                    if (spot - p).length() < 2.6 { continue; }
                    tries.push((7, 1.0 + if side * slide > 0.0 { 0.0 } else { 0.1 }, Film::post(spot, 0.95, 38.0, 0.6)));
                }
            }
            // Try them all on the same piece of driving.
            let (mut bad, mut worst) = (vec![0.0f32; tries.len()], vec![0.0f32; tries.len()]);
            let mut cam = Camera::default();
            let n = path.len() as f32;
            for i in from..end {
                to(&mut g, i);
                if (i - from) % LOOK != 0 { continue; }
                let u = (i - from) as f32 / (end - from) as f32;
                let car = g.car.pos + glam::Vec3::Y * 0.6;
                for (k, (kind, _, film)) in tries.iter_mut().enumerate() {
                    film.frame(&mut cam, &g, u, LOOK as f32 / HZ, i as f32 / HZ);
                    let (near, hidden) = clear(&g, cam.pos);
                    let d = (cam.pos - car).length();
                    let size = 2.2 / (d * (cam.fov.to_radians() * 0.5).tan());
                    let mut x = if near < 0.45 { 9.0 } else if near < 1.0 { 2.0 } else { 0.0 };
                    if hidden { x += 3.5; }
                    if !open(&g, cam.pos, car) { x += 3.0; }
                    if d < 2.2 { x += 5.0; }
                    // Branches hang over the edge of the road.
                    let (s, lat) = g.track.project(cam.pos.x, cam.pos.z, g.car.s);
                    if cam.pos.y - g.car.pos.y > 1.6 && g.track.at(s).hw - lat.abs() < 1.7 { x += 1.6; }
                    x += (0.14 - size).max(0.0) * 14.0;
                    if *kind == 7 { x += (0.55 - size).max(0.0) * 6.0; }
                    // A camera squeezed against the barrier ends up somewhere else than meant.
                    if matches!(kind, 0..=2) { x += (3.6 - d).max(0.0) * 1.5; }
                    bad[k] += x / n;
                    worst[k] = worst[k].max(x);
                }
            }
            // After dark a car seen from the kerb is a shadow; the shop windows light it from close by.
            let dark = 0.55 * g.track.at(g.car.s).weight(Region::City);
            let mut mark = |k: usize| {
                let kind = tries[k].0;
                let again = self.seen.iter().rev().enumerate().take(5).filter(|(_, s)| **s == kind).map(|(i, _)| [2.2, 1.1, 0.7, 0.3, 0.2][i]).sum::<f32>();
                tries[k].1 - if matches!(kind, 5..=7) { dark } else { 0.0 } + r.range(0.0, 0.7) - again - bad[k] * 1.4 - worst[k] * 0.12
            };
            let k = (0..tries.len()).map(|k| (k, mark(k))).max_by(|a, b| a.1.total_cmp(&b.1)).unwrap().0;
            let (kind, _, film) = tries.swap_remove(k);
            self.seen.push(kind);
            if std::env::var("VERBOSE").is_ok() { println!("  shot {:.1}-{:.1} s: camera {kind}, trouble {:.2} worst {:.1}", from as f32 / HZ, end as f32 / HZ, bad[k], worst[k]); }
            shots.push(Shot { from, to: end, film: film.fresh() });
        }
        shots
    }
}
