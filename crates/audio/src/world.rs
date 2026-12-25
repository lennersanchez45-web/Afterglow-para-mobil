//! Everything outside the car: what it hits, what passes by, the weather and the place it is in.
use crate::dsp::*;
use crate::State;

/// One struck object: a few ringing modes, a burst of noise and a low thump.
#[derive(Clone)]
struct Hit { wait: f32, t: f32, end: f32, modes: [[f32; 4]; 6], n: usize, noise: [f32; 4], f: Svf, thump: [f32; 4], ph: f32, l: f32, r: f32, wet: f32 }

/// Modes as (frequency, strength, seconds), noise as (strength, seconds, from Hz, to Hz), thump as (strength, seconds, from Hz, to Hz).
struct Stuff { modes: &'static [(f32, f32, f32)], noise: [f32; 4], thump: [f32; 4] }
const BODY: Stuff = Stuff { modes: &[(214.0, 0.30, 0.16), (347.0, 0.26, 0.20), (531.0, 0.20, 0.13), (873.0, 0.15, 0.22), (1310.0, 0.10, 0.17), (1987.0, 0.07, 0.12)], noise: [0.75, 0.085, 4200.0, 700.0], thump: [1.0, 0.13, 118.0, 42.0] };
const CONE: Stuff = Stuff { modes: &[(236.0, 0.5, 0.045), (418.0, 0.3, 0.035), (702.0, 0.15, 0.02)], noise: [0.35, 0.03, 2600.0, 900.0], thump: [0.25, 0.05, 150.0, 90.0] };
const DRUM: Stuff = Stuff { modes: &[(128.0, 0.6, 0.14), (217.0, 0.4, 0.10), (342.0, 0.25, 0.08), (560.0, 0.12, 0.05)], noise: [0.3, 0.05, 2200.0, 600.0], thump: [0.6, 0.10, 110.0, 60.0] };
const SHEET: Stuff = Stuff { modes: &[(383.0, 0.28, 0.35), (617.0, 0.26, 0.42), (1121.0, 0.20, 0.30), (1574.0, 0.15, 0.26), (2390.0, 0.10, 0.20), (3320.0, 0.06, 0.14)], noise: [0.55, 0.06, 5200.0, 1500.0], thump: [0.5, 0.07, 160.0, 70.0] };
const WALL: Stuff = Stuff { modes: &[(97.0, 0.5, 0.10), (163.0, 0.35, 0.08), (281.0, 0.2, 0.05)], noise: [0.7, 0.07, 1900.0, 400.0], thump: [1.0, 0.14, 95.0, 40.0] };
const GLASS: Stuff = Stuff { modes: &[(3160.0, 0.10, 0.10), (4730.0, 0.09, 0.08), (6420.0, 0.08, 0.06), (8390.0, 0.05, 0.05)], noise: [0.10, 0.015, 8000.0, 6000.0], thump: [0.0, 0.01, 100.0, 100.0] };
const POST: Stuff = Stuff { modes: &[(520.0, 0.22, 0.05), (1090.0, 0.14, 0.04), (1650.0, 0.08, 0.03)], noise: [0.35, 0.05, 3000.0, 900.0], thump: [0.2, 0.05, 140.0, 80.0] };
const JOINT: Stuff = Stuff { modes: &[(74.0, 0.7, 0.06), (131.0, 0.3, 0.04)], noise: [0.18, 0.03, 900.0, 300.0], thump: [0.55, 0.06, 88.0, 48.0] };
const BOOM: Stuff = Stuff { modes: &[(61.0, 0.5, 0.3)], noise: [0.7, 0.30, 1500.0, 160.0], thump: [0.8, 0.22, 90.0, 36.0] };
const SPARK: Stuff = Stuff { modes: &[(2600.0, 0.05, 0.012)], noise: [0.16, 0.010, 6000.0, 3500.0], thump: [0.0, 0.01, 100.0, 100.0] };

struct Whoosh { t: f32, len: f32, g: f32, a: f32, b: f32, f: f32, l: Svf }
struct Roll { wait: f32, t: f32, km: f32, seed: f32 }

pub struct World {
    sr: f32, rng: Rng, hits: Vec<Hit>, swish: Vec<Whoosh>, thunder: Vec<Roll>, brown: [Lp; 2], rumble: [Svf; 2], crack: Svf,
    grind: f32, steel: [Svf; 5], bite: Lp, pink: [Pink; 2],
    rain: [Svf; 2], drops: [(f32, f32, f32, f32); 6], level: Lp, pour: Lp,
    sea: [Svf; 2], swell: [f32; 2], bugs: [(f32, f32); 3], hum: [Svf; 2], cable: Svf, place: [f32; 4],
    car: [Svf; 2], pass: Lp, drone: f32, gap: f32, bend: Lp, joint: f32, far: Lp,
}
impl World {
    pub fn new(sr: f32) -> Self {
        World {
            sr, rng: Rng(0xCAFE), hits: Vec::with_capacity(40), swish: Vec::with_capacity(8), thunder: Vec::with_capacity(6), brown: [Lp::default(); 2], rumble: [Svf::new(95.0, 0.7, sr), Svf::new(110.0, 0.7, sr)], crack: Svf::new(1400.0, 0.7, sr),
            grind: 0.0, steel: [(612.0, 14.0), (1043.0, 16.0), (1719.0, 18.0), (2680.0, 16.0), (4210.0, 10.0)].map(|(f, q)| Svf::new(f, q, sr)), bite: Lp::default(), pink: Default::default(),
            rain: [Svf::new(2600.0, 0.5, sr), Svf::new(3100.0, 0.5, sr)], drops: [(0.0, 0.0, 0.0, 0.0); 6], level: Lp::default(), pour: Lp::default(),
            sea: [Svf::new(520.0, 0.6, sr), Svf::new(610.0, 0.6, sr)], swell: [0.1, 0.55], bugs: [(0.0, 0.0), (0.4, 0.3), (0.7, 0.8)], hum: [Svf::new(190.0, 0.8, sr), Svf::new(230.0, 0.8, sr)], cable: Svf::new(310.0, 22.0, sr), place: [0.0; 4],
            car: [Svf::new(620.0, 0.7, sr), Svf::new(980.0, 0.8, sr)], pass: Lp::default(), drone: 0.0, gap: 999.0, bend: Lp { y: 1.0 }, joint: 0.0, far: Lp::default(),
        }
    }
    fn strike(&mut self, s: &Stuff, k: f32, pitch: f32, side: f32, wait: f32, wet: f32) {
        if self.hits.len() >= 40 { self.hits.remove(0); }
        let mut m = [[0.0; 4]; 6]; for (i, (f, a, d)) in s.modes.iter().enumerate() { m[i] = [f * pitch * self.rng.range(0.96, 1.04) / self.sr, a * k * self.rng.range(0.7, 1.2), (-1.0 / (d * (0.7 + 0.5 * k) * self.sr)).exp(), self.rng.f()]; }
        let end = s.modes.iter().map(|x| x.2 * 7.0).fold(s.noise[1].max(s.thump[1]) * 7.0, f32::max); let (l, r) = pan(1.0, side);
        self.hits.push(Hit { wait, t: 0.0, end, modes: m, n: s.modes.len(), noise: [s.noise[0] * k, s.noise[1] * (0.7 + 0.6 * k), s.noise[2] * (0.6 + 0.5 * k), s.noise[3]], f: Svf::default(), thump: [s.thump[0] * k, s.thump[1], s.thump[2] * pitch, s.thump[3] * pitch], ph: 0.0, l, r, wet });
    }
    fn swoosh(&mut self, len: f32, g: f32, a: f32, b: f32, f: f32) { if self.swish.len() < 8 { self.swish.push(Whoosh { t: 0.0, len, g, a, b, f, l: Svf::default() }); } }
    pub fn scrape(&mut self, k: f32) { self.grind = self.grind.max(0.35 + 0.65 * k); }
    pub fn crash(&mut self, k: f32) {
        let side = self.rng.n() * 0.4; self.strike(&BODY, 0.10 + 0.75 * k, 1.0, side, 0.0, 0.5); self.strike(&WALL, 0.08 + 0.55 * k, 0.9, -side, 0.006, 0.4);
        if k > 0.35 { self.strike(&SHEET, 0.5 * k, 0.7, side, 0.03, 0.5); for _ in 0..(k * 16.0) as usize { let (g, p, s, w) = (self.rng.range(0.4, 1.1), self.rng.range(0.8, 1.5), self.rng.n(), 0.03 + self.rng.f().powi(2) * 0.7); self.strike(&GLASS, g, p, s, w, 0.6); } }
    }
    /// Something loose or solid, by its number in the game's list.
    pub fn knock(&mut self, item: usize, heavy: bool) {
        let side = self.rng.n() * 0.6; let p = self.rng.range(0.9, 1.12);
        match item { 0 => { self.strike(&CONE, 0.55, p, side, 0.0, 0.4); for i in 0..3 { let (g, q) = (0.35 / (i + 1) as f32, self.rng.range(1.0, 1.3)); self.strike(&CONE, g, q, side, 0.22 + 0.19 * i as f32, 0.5); } } 1 => { self.strike(&DRUM, 0.9, p, side, 0.0, 0.5); self.strike(&DRUM, 0.35, p * 1.1, side, 0.31, 0.5); } 2 | 3 => self.strike(&WALL, 0.9, p, side, 0.0, 0.5), 4 | 5 => { self.strike(&SHEET, 0.8, p, side, 0.0, 0.6); self.strike(&SHEET, 0.3, p * 0.9, side, 0.27, 0.6); } _ => { self.strike(&BODY, 0.9, p, side, 0.0, 0.5); self.strike(&WALL, 0.7, p, side, 0.01, 0.5); } }
        if heavy { self.strike(&WALL, 0.9, 0.8, side, 0.0, 0.5); }
    }
    pub fn post(&mut self) { let p = self.rng.range(0.9, 1.1); self.strike(&POST, 0.8, p, 0.3, 0.0, 0.3); }
    pub fn miss(&mut self, close: f32) { let d = if self.rng.chance(0.5) { 1.0 } else { -1.0 }; self.swoosh(0.42, 0.55 * close, -0.9 * d, 0.9 * d, 900.0); }
    pub fn splash(&mut self) { self.swoosh(0.75, 1.0, -0.4, 0.4, 1500.0); self.strike(&WALL, 0.3, 1.2, 0.0, 0.0, 0.2); }
    pub fn slip(&mut self) { self.swoosh(0.6, 0.5, 0.3, -0.3, 420.0); }
    pub fn bolt(&mut self, km: f32) { if self.thunder.len() < 6 { let seed = self.rng.f(); self.thunder.push(Roll { wait: (km / 0.343 * 0.45).min(5.0), t: 0.0, km, seed }); } }
    pub fn fireworks(&mut self) { for i in 0..9 { let (w, p, g) = (0.3 + i as f32 * 0.42 + self.rng.f() * 0.3, self.rng.n() * 0.8, self.rng.range(0.25, 0.5)); self.strike(&BOOM, g, 1.0, p, w, 0.9); for _ in 0..7 { let q = w + 0.25 + self.rng.f() * 0.7; let (k, v) = (self.rng.range(0.4, 1.0), self.rng.range(0.7, 1.4)); if self.hits.len() < 38 { self.strike(&SPARK, k, v, p, q, 0.8); } } } }

    pub fn run(&mut self, s: &State, out: &mut [[f32; 2]], send: &mut [[f32; 2]]) {
        let dt = 1.0 / self.sr; let sr = self.sr; let n = out.len() as f32 * dt;
        for (i, p) in self.place.iter_mut().enumerate() { let want = if i == s.region as usize && s.tunnel < 0.5 { 1.0 } else { 0.0 }; *p += (want - *p) * (n * 0.8).min(1.0); }
        // steel plates where the bridge deck is joined: front axle, then rear
        if s.region as usize == 3 && s.speed > 4.0 { self.joint -= s.speed * n; if self.joint <= 0.0 { self.joint = 26.0; self.strike(&JOINT, 0.45, 1.0, 0.0, 0.0, 0.3); self.strike(&JOINT, 0.40, 0.93, 0.0, 2.6 / s.speed, 0.3); } }
        // a passing vehicle's engine sounds higher as it comes and lower as it goes
        let closing = if s.near < 60.0 && (self.gap - s.near).abs() < 3.0 { ((self.gap - s.near) / n).clamp(-60.0, 60.0) } else { 0.0 }; if (self.gap - s.near).abs() > 1e-4 { self.gap = s.near; } let bend = 343.0 / (343.0 - closing * 1.6);
        let rain = s.rain * (1.0 - s.tunnel); let near = 1.0 / (1.0 + (s.near / 5.0).powi(2)) * smooth(2.0, 20.0, s.near_v); let far = 1.0 - s.quiet * 0.7;
        self.cable.set(250.0 + 5.0 * s.speed, 22.0, sr); self.grind *= (-n * 9.0).exp(); let calm = 1.0 - 0.55 * smooth(5.0, 40.0, s.speed);
        let (k1, k2, k3) = (pole(2.0, sr), pole(60.0, sr), pole(1.2, sr));
        for (o, z) in out.iter_mut().zip(send.iter_mut()) {
            let (w, w2) = (self.rng.n(), self.rng.n()); let (p, p2) = (self.pink[0].next(w), self.pink[1].next(w2)); let (mut l, mut r) = (0.0, 0.0);
            // --- places ---
            let pl = self.place;
            if pl[0] > 0.01 { for c in 0..2 { self.swell[c] += dt * [0.085, 0.067][c]; if self.swell[c] > 1.0 { self.swell[c] -= 1.0; } } let sw = |x: f32| { let a = (x / 0.35).min(1.0); let b = ((1.0 - x) / 0.65).clamp(0.0, 1.0); a * a * b * b }; let (a, b) = (sw(self.swell[0]), sw(self.swell[1])); l += self.sea[0].bp(p) * (0.05 + 0.22 * a + 0.10 * b) * pl[0] * calm + self.sea[0].high * 0.05 * a * pl[0] * calm; r += self.sea[1].bp(p2) * (0.05 + 0.10 * a + 0.22 * b) * pl[0] * calm + self.sea[1].high * 0.05 * b * pl[0] * calm; }
            if pl[1] > 0.01 && rain < 0.5 { for (i, b) in self.bugs.iter_mut().enumerate() { b.0 += dt * [0.071, 0.053, 0.044][i]; b.0 -= b.0.floor(); b.1 += dt * ([4120.0, 4480.0, 3890.0][i] - 220.0 * b.0); b.1 -= b.1.floor(); let e = smooth(0.0, 0.22, b.0) * smooth(0.75, 0.45, b.0); let tr = 0.5 + 0.5 * sint(b.0 * [250.0, 330.0, 290.0][i]); let (x, y) = pan(sint(b.1) * tr * tr * e * 0.030 * pl[1] * calm * (1.0 - 2.0 * rain), [-0.8, 0.7, 0.1][i]); l += x; r += y; } }
            if pl[2] > 0.01 { l += self.hum[0].bp(p) * 0.10 * pl[2] * calm; r += self.hum[1].bp(p2) * 0.10 * pl[2] * calm; }
            if pl[3] > 0.01 { let y = self.cable.bp(p) * 0.22 * pl[3] * smooth(8.0, 45.0, s.speed); l += y; r += y * 0.8; }
            // --- rain on the road, and drops on the roof ---
            let ra = self.level.run(rain, k1); let po = self.pour.run(0.7 * s.storm * (1.0 - s.tunnel), k3);
            if ra > 0.004 { let a = ra * (0.10 + 0.08 * po); l += (self.rain[0].bp(w) + self.rain[0].high * 0.35) * a; r += (self.rain[1].bp(w2) + self.rain[1].high * 0.35) * a;
                for d in self.drops.iter_mut() { if d.1 < 0.002 { if self.rng.f() < ra * dt * 55.0 { *d = (0.0, 1.0, self.rng.range(700.0, 2600.0), self.rng.n()); } } else { d.0 += d.2 * dt; d.1 *= 1.0 - 150.0 * dt; let (a, b) = pan(sint(d.0) * d.1 * 0.075 * ra, d.3); l += a; r += b; } } }
            // --- a vehicle going by ---
            let pa = self.pass.run(near, k2 * 0.2); if pa > 0.003 { self.drone += 84.0 * self.bend.run(bend, k2 * 0.12) * s.rate.max(0.2) * dt; self.drone -= self.drone.floor(); let e = self.drone; let y = self.car[0].bp(p) * 0.8 + self.car[1].bp(p2) * 0.35 + (sint(e) + 0.7 * sint(e * 2.0 + 0.2) + 0.45 * sint(e * 3.0 + 0.5) + 0.3 * sint(e * 5.0 + 0.1) + 0.2 * sint(e * 0.5)) * 0.16; let (a, b) = pan(y * pa, s.near_side); l += a; r += b; }
            // --- metal along the barrier ---
            let g = self.bite.run(self.grind, k2); if g > 0.002 { let x = w * (0.5 + 1.8 * (p2 * 3.0).abs()); let mut y = p * 0.35; for (i, f) in self.steel.iter_mut().enumerate() { y += f.bp(x) * [0.7, 0.8, 0.6, 0.45, 0.25][i]; } let y = tanh(y * 1.3) * g * 0.5; l += y; r += y * 0.85; z[0] += y * 0.2; z[1] += y * 0.2; }
            // --- thunder ---
            for t in self.thunder.iter_mut() { if t.wait > 0.0 { t.wait -= dt; continue; } t.t += dt; let near = (1.6 - t.km * 0.33).clamp(0.25, 1.4); let x = t.t; let roll = (-x * 0.75).exp() * (0.55 + 0.45 * sint(x * 1.7 + t.seed) * sint(x * 0.61 + t.seed * 3.0)) + (-(x - 0.7).abs() * 3.0).exp() * 0.5; let a = self.brown[0].run(w, 0.02) * 5.0; let b = self.brown[1].run(w2, 0.02) * 5.0; let c = if t.km < 1.8 { self.crack.bp(w) * (-x * 11.0).exp() * (1.8 - t.km) * 1.3 } else { 0.0 }; let q = (x * 14.0).min(1.0); l += (self.rumble[0].lp(a) * roll * near + c) * q; r += (self.rumble[1].lp(b) * roll * near + c * 0.8) * q; }
            // --- things going past the ear ---
            for h in self.swish.iter_mut() { h.t += dt; let x = h.t / h.len; if x >= 1.0 { continue; } if (h.t * sr) as u32 % 16 == 0 { h.l.set(h.f * (0.6 + 1.6 * (1.0 - (2.0 * x - 0.9).abs()).max(0.0)), 1.1, sr); } let e = (x * 3.3).min(1.0) * (1.0 - x); let (a, b) = pan(h.l.bp(p * 1.6) * e * e * 2.6 * h.g, lerp(h.a, h.b, x)); l += a; r += b; z[0] += a * 0.2; z[1] += b * 0.2; }
            // --- impacts ---
            for h in self.hits.iter_mut() {
                if h.wait > 0.0 { h.wait -= dt; continue; }
                let mut y = 0.0; for m in h.modes[..h.n].iter_mut() { m[3] += m[0]; if m[3] > 1.0 { m[3] -= 1.0; } y += sint(m[3]) * m[1]; m[1] *= m[2]; }
                let e = (-h.t / h.noise[1]).exp(); if e > 0.0005 { if (h.t * sr) as u32 % 16 == 0 { h.f.set(lerp(h.noise[3], h.noise[2], e), 0.8, sr); } y += h.f.lp(w) * h.noise[0] * e; }
                let e = (-h.t / h.thump[1]).exp(); if e > 0.0005 { h.ph += lerp(h.thump[3], h.thump[2], e * e) * dt; y += sint(h.ph) * h.thump[0] * e; }
                h.t += dt; let y = tanh(y * 1.1) * 0.55; l += y * h.l; r += y * h.r; z[0] += y * h.l * h.wet; z[1] += y * h.r * h.wet;
            }
            let far = self.far.run(far, k1); o[0] += l * far; o[1] += r * far;
        }
        self.hits.retain(|h| h.t < h.end); self.swish.retain(|h| h.t < h.len); self.thunder.retain(|t| t.t < 7.0);
    }
}
