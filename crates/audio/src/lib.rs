//! Afterglow's sound. Everything is synthesised here: feed in the state of the car and what happened, get stereo samples out.
//! No dependencies and no I/O, so the same code runs in a browser's audio thread, in a native app and in the test tools.
pub mod car;
pub mod dsp;
pub mod engine;
pub mod fft;
pub mod kit;
pub mod music;
pub mod tyre;
pub mod voices;
pub mod world;
use dsp::*;

/// What the sound needs to know about the game, in the order the shells send it.
#[derive(Clone, Copy, Debug)]
#[repr(C)]
pub struct State {
    /// 0 menu, 1 driving, 2 the run is over.
    pub mode: f32, /// m/s
    pub speed: f32, /// 0..1 of the rev range
    pub rpm: f32, pub gear: f32, pub throttle: f32, pub slip: f32, pub sliding: f32, /// Rear and front tyre sliding speed, m/s.
    pub slide: f32, pub front_slide: f32, pub heat: f32, pub locked: f32, pub burn: f32,
    pub wet: f32, pub rain: f32, pub storm: f32, pub tunnel: f32, pub region: f32, /// Distance to the nearest other vehicle, how fast it goes past, which side.
    pub near: f32, pub near_v: f32, pub near_side: f32, /// 0..1, how well it is going.
    pub energy: f32, pub dusk: f32, /// Speed of time; below 1 in slow motion.
    pub rate: f32, pub voice: f32, /// 1 mutes the car and its surroundings.
    pub quiet: f32, /// 0..1, foot on the brake.
    pub brake: f32,
}
pub const FIELDS: usize = std::mem::size_of::<State>() / 4;
impl Default for State { fn default() -> Self { let mut a = [0.0; FIELDS]; a[2] = 0.14; a[3] = 1.0; a[17] = 999.0; a[22] = 1.0; State::from(&a) } }
impl State { pub fn from(a: &[f32]) -> Self { let mut s = [0.0; FIELDS]; for (x, y) in s.iter_mut().zip(a) { if y.is_finite() { *x = *y; } } unsafe { std::mem::transmute(s) } } }

pub const BLOCK: usize = 128;
pub struct Audio {
    pub car: car::Car, pub world: world::World, pub music: music::Music, pub state: State, limit: Limiter, room: Room, tail: f32, rate: Lp, tape: (f32, f32), prev: (f32, f32), at: f32, sr: f32, stop: f32,
    /// Volumes, 0..1, and their eased values.
    pub vol: [f32; 3], ease: [Lp; 3], under: Lp, thin: [Dc; 2], cut: [Svf; 2], air: [Svf; 2],
    a: Vec<[f32; 2]>, b: Vec<[f32; 2]>, z: Vec<[f32; 2]>,
}
impl Audio {
    pub fn new(sr: f32) -> Self {
        Audio { car: car::Car::new(sr), world: world::World::new(sr), music: music::Music::new(sr), state: State::default(), limit: Limiter::new(sr), room: Room::new(sr, 0.8, 0.9, 4200.0, 0.018), tail: 0.9, rate: Lp { y: 1.0 }, tape: (0.0, 0.0), prev: (0.0, 0.0), at: 0.0, sr, stop: 1.0,
            vol: [1.0; 3], ease: [Lp::default(); 3], under: Lp { y: 1.0 }, thin: [Dc::default(); 2], cut: [Svf::new(38.0, 0.7, sr); 2], air: [Svf::new(4200.0, 0.6, sr); 2], a: vec![[0.0; 2]; BLOCK], b: vec![[0.0; 2]; BLOCK], z: vec![[0.0; 2]; BLOCK] }
    }
    pub fn begin(&mut self, seed: u32, area: usize) { self.music.begin(seed, area); self.stop = 1.0; self.rate.y = 1.0; }
    /// One of the game's events, by number (see `code` in the core's `cue` module).
    pub fn event(&mut self, code: u32, a: f32, b: f32) {
        let (m, w, c) = (&mut self.music, &mut self.world, &mut self.car);
        match code {
            2 => {} 3 => { c.light(); m.ask(5, 0.8); } 4 => { w.post(); m.ask(0, a); } 5 => m.ask(0, a + 2.0), 6 => { w.miss(1.0); m.ask(0, a); }
            8 => m.ask(1, a), 9 => w.scrape(a), 10 => { w.crash(a); m.stumble(0.35 + 0.65 * a); } 11 => m.ask(4, 1.0), 12 => if b >= 1.5 { m.ask(2, b) },
            13 => m.area(a as usize), 14 => m.dusk(a > 0.5), 15 => m.ask(0, 3.0 + a), 16 => { self.stop = 0.0; } 17 => c.backfire(a), 18 => m.ask(0, 4.0), 19 => m.ask(5, 1.0), 20 => m.ask(if a > 0.5 { 7 } else { 4 }, 1.0), 21 => m.ask(0, a),
            24 => w.fireworks(), 25 => m.ask(7, a), 26 => m.ask(5, 0.6), 27 => w.knock(a as usize, false), 28 => { w.knock(a as usize, true); m.stumble(0.5); } 29 => w.slip(), 30 => w.splash(), 31 => m.ask(0, 6.0), 32 => { w.miss(if a > 0.5 { 1.3 } else { 0.8 }); m.ask(0, b); }
            34 => w.bolt(a), 35 => w.crash(a * 0.8), 36 => m.stumble(0.8), 37 => m.ask(3, 1.0), 38 => if a > 0.5 { m.ask(5, 1.0) }, 40 => m.ask(0, a), _ => {}
        }
    }
    /// Fills up to `BLOCK` samples a side.
    pub fn render(&mut self, l: &mut [f32], r: &mut [f32]) {
        let n = l.len().min(r.len()).min(BLOCK); let s = self.state; let sr = self.sr; let dt = 1.0 / sr;
        self.a[..n].fill([0.0; 2]); self.b[..n].fill([0.0; 2]); self.z[..n].fill([0.0; 2]);
        self.car.run(&s, &mut self.a[..n]); self.world.run(&s, &mut self.b[..n], &mut self.z[..n]);
        self.music.energy(if s.mode > 0.5 && s.mode < 1.5 { (s.energy + 0.12 * s.burn).max(0.2) } else { 0.0 }); self.music.live = s.mode > 0.5;
        // tunnels ring, streets answer, open country swallows the sound
        let (tail, send) = if s.tunnel > 0.3 { (2.6, 0.55 * s.tunnel) } else { [(0.7, 0.07), (0.9, 0.11), (0.95, 0.17), (0.6, 0.06)][s.region as usize % 4] }; if (tail - self.tail).abs() > 0.05 { self.tail += (tail - self.tail) * 0.03; self.room.tail(self.tail); }
        // the end of the light runs the music down like a tape
        if self.stop < 1.0 && s.mode > 1.5 { self.stop = (self.stop + n as f32 * dt / 1.7).min(1.0); } let brake = if s.mode > 1.5 && self.stop < 1.0 { (1.0 - self.stop).powf(0.7).max(0.02) } else { 1.0 }; let goal = lerp(0.55, 1.0, s.rate.clamp(0.0, 1.0)) * brake;
        for i in 0..n {
            for (e, v) in self.ease.iter_mut().zip(self.vol) { e.run(v * v, 14.0 * dt); }
            let rate = self.rate.run(goal, 9.0 * dt); self.at += rate; while self.at >= 1.0 { self.at -= 1.0; self.prev = self.tape; self.tape = self.music.next(s.burn); }
            let (ml, mr) = (lerp(self.prev.0, self.tape.0, self.at), lerp(self.prev.1, self.tape.1, self.at));
            let (ml, mr) = (ml + 0.9 * self.air[0].hp(ml), mr + 0.9 * self.air[1].hp(mr)); // the glue above dulls the cymbals; this gives the air back
            let (c, w, z) = (self.a[i], self.b[i], self.z[i]); let (rl, rr) = self.room.run((c[0] + w[0]) * send + z[0] * 0.30, (c[1] + w[1]) * send + z[1] * 0.30);
            // the music steps back a little when the car is at its loudest
            let loud = (c[0].abs() + c[1].abs()) * 0.5; let u = self.under.run(1.0 - 0.22 * smooth(0.18, 0.55, loud), 4.0 * dt);
            let fx = self.ease[1].y; let mu = self.ease[0].y * u * 0.80; let all = self.ease[2].y;
            let x = self.cut[0].hp(c[0] * 0.70 + w[0] * 0.90 + rl) * fx + ml * mu; let y = self.cut[1].hp(c[1] * 0.70 + w[1] * 0.90 + rr) * fx + mr * mu;
            let (x, y) = self.limit.run(self.thin[0].run(x) * all * 0.84, self.thin[1].run(y) * all * 0.84, 0.84); l[i] = x; r[i] = y;
        }
    }
}

/// Plain functions for a browser's audio thread, which loads this file on its own.
#[cfg(target_arch = "wasm32")]
mod web {
    use super::*;
    static mut A: Option<Audio> = None;
    static mut IN: [f32; 64] = [0.0; 64];
    static mut OUT: [[f32; BLOCK]; 2] = [[0.0; BLOCK]; 2];
    #[allow(static_mut_refs)] fn a() -> &'static mut Audio { unsafe { A.as_mut().unwrap() } }
    #[no_mangle] pub extern "C" fn init(sr: f32) { unsafe { A = Some(Audio::new(sr)); } }
    #[no_mangle] pub extern "C" fn inbox() -> *mut f32 { &raw mut IN as *mut f32 }
    #[no_mangle] pub extern "C" fn outbox() -> *const f32 { &raw const OUT as *const f32 }
    #[no_mangle] #[allow(static_mut_refs)] pub extern "C" fn state() { a().state = State::from(unsafe { &IN[..FIELDS] }); }
    #[no_mangle] pub extern "C" fn event(code: u32, x: f32, y: f32) { a().event(code, x, y); }
    #[no_mangle] pub extern "C" fn begin(seed: u32, area: u32) { a().begin(seed, area as usize & 3); }
    #[no_mangle] pub extern "C" fn volume(music: f32, fx: f32, all: f32) { a().vol = [music, fx, all]; }
    #[no_mangle] #[allow(static_mut_refs)] pub extern "C" fn render(n: u32) { let n = (n as usize).min(BLOCK); unsafe { let (l, r) = OUT.split_at_mut(1); a().render(&mut l[0][..n], &mut r[0][..n]); } }
}
