//! Keeps the game at 60 frames a second by trading render resolution, which temporal upscaling mostly hides.
//! Falling is quick, a handful of frames, because a late frame is seen at once; climbing is slow and only into room to spare.
const STEPS: [f32; 8] = [1.0, 0.88, 0.77, 0.67, 0.59, 0.52, 0.45, 0.39];
const SPAN: usize = 8;
/// Of the 16.7 ms between frames: where the picture is kept, and how much of it may be used before climbing is off the table.
const AIM: f32 = 11.5;
const ROOM: f32 = 12.5;
/// Below this share the picture visibly suffers, so more of the time may be used to get out of there. A chip with little to do lowers its own clock and
/// reports nearly the same time at every size: judged by ROOM alone, one hiccup would leave it at the bottom for good.
const POOR: f32 = 0.50;
const TRY: f32 = 14.6;
pub struct Pacer { step: usize, best: usize, dts: [f32; SPAN], gpus: [f32; SPAN], n: usize, wait: u32, calm: u32, need: u32, rose: u32,
    /// The display's own time between frames: 60 a second, unless it turns out to be held lower from outside (battery saving, a slow screen).
    beat: f32, idle: u32 }
/// Share of a full-size frame's cost at scale `k`: some passes do not depend on it.
fn cost(k: f32) -> f32 { 0.35 + 0.65 * k * k }
fn median(v: &[f32]) -> f32 { let mut v = v.to_vec(); v.sort_by(|a, b| a.total_cmp(b)); v[v.len() / 2] }
impl Pacer {
    pub fn held(&self) -> bool { self.beat > 20.0 }
    pub fn new(scale: f32, best: f32) -> Self {
        let at = |x: f32| STEPS.iter().position(|s| *s <= x + 0.02).unwrap_or(STEPS.len() - 1);
        Pacer { step: at(scale), best: at(best), dts: [16.7; SPAN], gpus: [0.0; SPAN], n: 0, wait: 120, calm: 0, need: 150, rose: 0, beat: 16.7, idle: 0 }
    }
    /// Feed the real time between frames and the time the GPU needed (both ms). Returns a new scale when one is due.
    pub fn update(&mut self, dt: f32, gpu: f32) -> Option<f32> {
        if dt > 250.0 { self.wait = self.wait.max(20); self.calm = 0; return None; }
        self.dts[self.n % SPAN] = dt; self.gpus[self.n % SPAN] = gpu; self.n += 1; self.rose = self.rose.saturating_sub(1);
        // Loading, shader warm-up and the frames right after a change say nothing about the scene.
        if self.wait > 0 { self.wait -= 1; self.idle = 0; return None; }
        let (mid, load) = (median(&self.dts), median(&self.gpus));
        // The chip is done in half the time and the next frame still comes late: fewer pixels cannot help, so stop giving them up.
        if mid > 24.0 && mid > 1.9 * load { self.idle += 1; if self.idle > 30 { self.beat = mid; } } else { self.idle = 0; if mid < 0.8 * self.beat { self.beat = mid.max(16.7); } }
        let b = self.beat / 16.7;
        let late = self.dts.iter().filter(|d| **d > 21.0 * b).count();
        // Late frames only count against the picture when the graphics chip is what's busy; a hiccup elsewhere gains nothing from fewer pixels.
        if (late >= 2 || load > 15.6 * b) && load > 11.0 * b {
            self.calm = 0;
            if self.step + 1 >= STEPS.len() { return None; }
            // A step up that did not last is tried again later and later.
            self.need = if self.rose > 0 { (self.need * 2).min(3600) } else { 150 };
            let now = cost(STEPS[self.step]);
            let fits = (self.step + 1..STEPS.len()).find(|s| load * cost(STEPS[*s]) / now <= AIM * b).unwrap_or(STEPS.len() - 1);
            self.step = fits.min(self.step + 2);
            self.wait = SPAN as u32 + 4;
            return Some(STEPS[self.step]);
        }
        if self.step <= self.best { return None; }
        // Climb only when the bigger picture is expected to fit with room to spare for the next cloud of smoke.
        let next = cost(STEPS[self.step - 1]) / cost(STEPS[self.step]);
        self.calm = if late == 0 && load * next < if STEPS[self.step] < POOR { TRY } else { ROOM } * b { self.calm + 1 } else { self.calm.saturating_sub(4) };
        if self.calm >= self.need { self.calm = 0; self.rose = 900; self.step -= 1; self.wait = SPAN as u32 + 4; return Some(STEPS[self.step]); }
        None
    }
}

#[test]
fn finds_its_level() {
    // A chip that needs `full` ms at full size, on a display that beats every `beat` ms.
    let play = |full: f32, beat: f32| { let mut p = Pacer::new(0.59, 1.0); let mut k = 0.59f32; for _ in 0..12000 { let gpu = full * cost(k); let dt = beat.max(gpu * 1.02); if let Some(n) = p.update(dt, gpu) { k = n; } } (k, p.held()) };
    let (fast, slow, held) = (play(12.0, 16.7), play(34.0, 16.7), play(30.0, 33.3));
    println!("fast chip {fast:?}, slow chip {slow:?}, display held at 30 {held:?}");
    assert!(fast.0 == 1.0 && !fast.1);
    assert!(slow.0 <= 0.45 && !slow.1);
    assert!(held.0 >= 0.77 && held.1);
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
