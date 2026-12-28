//! Keeps the game at 60 frames a second by trading render resolution, which temporal upscaling mostly hides.
//! Falling is quick, a handful of frames, because a late frame is seen at once; climbing is slow and only into room to spare.
const STEPS: [f32; 10] = [1.0, 0.88, 0.77, 0.67, 0.59, 0.52, 0.45, 0.39, 0.32, 0.26];
const SPAN: usize = 8;
/// Of the 16.7 ms between frames: where the picture is kept, and how much of it may be used before climbing is off the table.
const AIM: f32 = 12.4;
const ROOM: f32 = 13.4;
/// The same as AIM when the picture is meant to stay as sharp as it can.
const SHARP: f32 = 14.6;
/// Below this share the picture visibly suffers, so more of the time may be used to get out of there. A chip with little to do lowers its own clock and
/// reports nearly the same time at every size: judged by ROOM alone, one hiccup would leave it at the bottom for good.
const POOR: f32 = 0.50;
const TRY: f32 = 14.4;
pub struct Pacer { step: usize, best: usize, /// The least it may fall to, and where falling aims.
    worst: usize, aim: f32, /// Load that counts as too much, and load under which a bigger picture may be tried.
    full: f32, room: f32, settle: u32, dts: [f32; SPAN], gpus: [f32; SPAN], n: usize, wait: u32, calm: u32, need: u32, rose: u32,
    /// The display's own time between frames: 60 a second, unless it turns out to be held lower from outside (battery saving, a slow screen).
    beat: f32, idle: u32 }
/// Share of a full-size frame's cost at scale `k`: some passes do not depend on it.
fn cost(k: f32) -> f32 { 0.35 + 0.65 * k * k }
/// The mean, in which no single frame counts for more than twice the usual one: other programs and the browser itself slip work in between now and then.
fn steady(v: &[f32]) -> f32 { let m = median(v); v.iter().map(|x| x.min(2.0 * m)).sum::<f32>() / v.len() as f32 }
fn median(v: &[f32]) -> f32 { let mut v = v.to_vec(); v.sort_by(|a, b| a.total_cmp(b)); v[v.len() / 2] }
impl Pacer {
    pub fn held(&self) -> bool { self.beat > 20.0 }
    pub fn new(scale: f32, best: f32) -> Self {
        let at = |x: f32| STEPS.iter().position(|s| *s <= x + 0.02).unwrap_or(STEPS.len() - 1);
        Pacer { step: at(scale), best: at(best), worst: STEPS.len() - 1, aim: AIM, full: 15.6, room: ROOM, settle: 20, dts: [16.7; SPAN], gpus: [0.0; SPAN], n: 0, wait: 120, calm: 0, need: 70, rose: 0, beat: 16.7, idle: 0 }
    }
    /// For players who chose the full picture: it stays full for as long as it fits, gives up no more than it must, and never goes below `least`.
    pub fn sharp(least: f32) -> Self { let mut p = Pacer::new(1.0, 1.0); p.worst = STEPS.iter().position(|s| *s <= least + 0.02).unwrap_or(STEPS.len() - 1); p.aim = SHARP; p.full = 16.2; p.room = 0.0; p.settle = 60; p }
    /// Feed the real time between frames and the time the GPU needed (both ms). Returns a new scale when one is due.
    pub fn update(&mut self, dt: f32, gpu: f32) -> Option<f32> {
        // A gap this long is loading, not drawing. The page passes on 100 ms at most.
        if dt > 90.0 { self.wait = self.wait.max(self.settle); self.calm = 0; return None; }
        self.dts[self.n % SPAN] = dt; self.gpus[self.n % SPAN] = gpu; self.n += 1; self.rose = self.rose.saturating_sub(1);
        // Loading, shader warm-up and the frames right after a change say nothing about the scene.
        if self.wait > 0 { self.wait -= 1; self.idle = 0; return None; }
        let (mid, load) = (median(&self.dts), steady(&self.gpus));
        // The chip is done in half the time and the next frame still comes late: fewer pixels cannot help, so stop giving them up.
        if mid > 24.0 && mid > 1.9 * load { self.idle += 1; if self.idle > 30 { self.beat = mid; } } else { self.idle = 0; if mid < 0.8 * self.beat { self.beat = mid.max(16.7); } }
        let b = self.beat / 16.7;
        let late = self.dts.iter().filter(|d| **d > 21.0 * b).count();
        // Late frames only count against the picture when the graphics chip is what's busy; a hiccup elsewhere gains nothing from fewer pixels.
        if (late >= 2 || load > self.full * b) && load > 11.0 * b {
            self.calm = 0;
            if self.step >= self.worst { return None; }
            // A step up that did not last is tried again later and later.
            self.need = if self.rose > 0 { (self.need * 2).max(150).min(3600) } else { 90 };
            let now = cost(STEPS[self.step]);
            let fits = (self.step + 1..=self.worst).find(|s| load * cost(STEPS[*s]) / now <= self.aim * b).unwrap_or(self.worst);
            self.step = fits.min(self.step + 2);
            self.wait = SPAN as u32 + 4;
            return Some(STEPS[self.step]);
        }
        if self.step <= self.best { return None; }
        // Climb only when the bigger picture is expected to fit with room to spare for the next cloud of smoke.
        let next = cost(STEPS[self.step - 1]) / cost(STEPS[self.step]);
        // Asked to stay full, it finds out by trying: a chip that has slowed its clock looks busy at every size. A try that fails is put off longer each time.
        let room = if self.room == 0.0 { load < 15.2 * b } else { load * next < if STEPS[self.step] < POOR { TRY } else { self.room } * b };
        self.calm = if late == 0 && room { self.calm + 1 } else { self.calm.saturating_sub(4) };
        if self.calm >= self.need { self.calm = 0; self.rose = 900; self.step -= 1; self.wait = SPAN as u32 + 4;
            // Only a try: start from a clean slate and call it off at the second late frame.
            if self.room == 0.0 { self.dts = [self.beat; SPAN]; self.gpus = [load; SPAN]; self.wait = 2; }
            return Some(STEPS[self.step]); }
        None
    }
}

#[test]
fn finds_its_level() {
    // A chip that needs `full` ms at full size, on a display that beats every `beat` ms.
    let play = |full: f32, beat: f32| { let mut p = Pacer::new(0.59, 1.0); let mut k = 0.59f32; for _ in 0..12000 { let gpu = full * cost(k); let dt = beat.max(gpu * 1.02); if let Some(n) = p.update(dt, gpu) { k = n; } } (k, p.held()) };
    let (fast, slow, held) = (play(11.0, 16.7), play(34.0, 16.7), play(30.0, 33.3));
    println!("fast chip {fast:?}, slow chip {slow:?}, display held at 30 {held:?}");
    assert!(fast.0 == 1.0 && !fast.1);
    assert!(slow.0 <= 0.45 && !slow.1);
    assert!(held.0 >= 0.77 && held.1);
}
#[test]
fn full_stays_full() {
    // Fits: never touched. A heavy stretch in the middle: one step down at once, never below the floor, and back up afterwards.
    let play = |heavy: f32| { let (mut p, mut k, mut low, mut late) = (Pacer::sharp(0.67), 1.0f32, 1.0f32, 0); for i in 0..3000 { let gpu = if (600..1200).contains(&i) { heavy } else { 12.5 } * cost(k); let dt = if gpu > 16.2 { late += 1; 25.0 } else { 16.7 }; if let Some(n) = p.update(dt, gpu) { k = n; low = low.min(k); } } (low, k, late) };
    let (fits, busy, far) = (play(14.8), play(16.8), play(40.0));
    println!("fits {fits:?}, busy {busy:?}, far too much {far:?}");
    assert!(fits == (1.0, 1.0, 0));
    assert!(busy.0 == 0.88 && busy.1 == 1.0 && busy.2 < 20);
    assert!(far.0 == 0.67 && far.1 == 1.0);
}
#[test]
fn full_survives_loading_and_a_slowed_clock() {
    // What Safari showed on the pass: gaps while the run loads, then 15.4 ms at full size and never under 13.4 ms at any smaller one.
    let play = |full: f32, slow_from: usize| { let (mut p, mut k, mut low, mut late, mut turns) = (Pacer::sharp(0.67), 1.0f32, 1.0f32, 0, 0);
        for i in 0..7200 { let gpu = if i >= slow_from && i < slow_from + 60 { 24.0 } else { (full * cost(k)).max(13.4) }; let dt = match i { 200 => 100.0, 201..=210 => 35.0, 310 => 100.0, 311..=318 => 34.0, _ if gpu > 16.6 => { late += (i >= 130) as i32; 25.0 } _ => 16.7 };
            if let Some(n) = p.update(dt, gpu) { k = n; turns += 1; low = low.min(k); } } (low, k, late, turns) };
    let (plain, hit, heavy) = (play(15.4, 99999), play(15.4, 2000), play(18.5, 99999));
    println!("loading only {plain:?}, a second of trouble {hit:?}, never fits {heavy:?}");
    assert!(plain == (1.0, 1.0, 0, 0));
    assert!(hit.1 == 1.0);
    assert!(heavy.1 < 1.0 && heavy.2 < 40 && heavy.3 < 20);
}
#[test]
fn comes_back_after_a_hiccup() {
    // A chip that slows its clock when it can: 13 ms at any size it manages easily. Two seconds of trouble must not cost the picture the rest of the run.
    let (mut p, mut k, mut low, mut late) = (Pacer::new(0.52, 1.0), 0.52f32, 1.0f32, 0);
    for i in 0..6000 { let gpu = if (300..420).contains(&i) { 40.0 * cost(k) } else { (25.0 * cost(k)).max(13.0) }; let dt = if gpu > 16.7 { late += (i >= 420) as i32; 25.0 } else { 16.7 }; if let Some(n) = p.update(dt, gpu) { k = n; low = low.min(k); } }
    println!("down to {low}, back at {k}, {late} late frames on the way");
    assert!(low < 0.5 && k >= 0.52 && late == 0);
}
#[test]
fn gives_way_at_once() {
    // Something else takes a third of the chip in the middle of a run: how many frames come late before the picture gives way?
    let (mut p, mut k, mut late) = (Pacer::new(0.67, 1.0), 0.67f32, 0);
    for i in 0..1200 { let gpu = 17.0 * cost(k) * if i > 600 { 1.6 } else { 1.0 }; let dt = if gpu > 16.7 { late += 1; 25.0 } else { 16.7 }; if let Some(n) = p.update(dt, gpu) { k = n; } }
    println!("{late} late frames, then {k}");
    assert!(late <= 12);
}
