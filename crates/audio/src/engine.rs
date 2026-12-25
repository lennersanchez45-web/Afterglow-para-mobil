//! The engine. Every ignition of every cylinder is made on its own, a little different each time, in the pattern measured from a real
//! engine of its kind, and sent through the measured answer of its exhaust: one for an open throttle, one for a shut one.
use crate::dsp::*;
use crate::fft::*;
use crate::voices::{Voice, VOICES};

const TAB: usize = 2048;
struct Made { on: Vec<f32>, off: Vec<f32>, pipe: Response, fires: f32 }

/// One turn of the four-stroke cycle as a wave: the pulses fall where the cylinders fire, each harmonic is as strong as measured.
fn cycle(f: &Fft, v: &Voice, e: &[u8; 80]) -> Vec<f32> {
    let n = v.fires; let mut x = vec![C::default(); TAB];
    // where the pulses sit decides the phases: a steep rise as the valve opens, then the pressure runs out
    let bank = if n == 6 { [1.0, 0.62, 1.04, 0.58, 0.97, 0.66] } else { [1.0, 0.78, 1.08, 0.86, 0.0, 0.0] };
    for c in 0..n { let at = c * TAB / n; let w = TAB as f32 / n as f32; for i in 0..TAB { let t = i as f32 / w; x[(at + i) % TAB].0 += bank[c] * (1.0 - (-t * 22.0).exp()) * (-t * 4.5).exp(); } }
    f.run(&mut x, false);
    let mut y = vec![C::default(); TAB]; let mut p = 0.0;
    for h in 1..=150usize { let db = if h <= 80 { e[h - 1] as f32 * -0.5 } else { let b = 80 - n + 1 + (h - 81) % n; e[b - 1] as f32 * -0.5 - 12.0 * (h as f32 / 80.0).log2() }; let a = db_(db); let m = (x[h].0 * x[h].0 + x[h].1 * x[h].1).sqrt().max(1e-9); y[h] = C(x[h].0 / m * a, x[h].1 / m * a); y[TAB - h] = y[h].conj(); p += a * a; }
    f.run(&mut y, true); let k = TAB as f32 / (2.0 * p).sqrt(); let mut o: Vec<f32> = y.iter().map(|v| v.0 * k).collect(); o.push(o[0]); o
}
fn db_(x: f32) -> f32 { db(x) }

impl Made {
    fn new(v: &Voice, sr: f32, small: &Fft, big: &Fft, seed: u32) -> Self {
        let at = |f: f32| { let p = ((f / 30.0).log2() * 12.0).clamp(0.0, 108.99); let i = p as usize; let t = p - i as f32; -0.5 * lerp(v.pipe[i] as f32, v.pipe[i + 1] as f32, t) - 18.0 * (30.0 / f).log2().max(0.0) };
        // the two ears hear slightly different pipes, and the road under the car throws a little back
        let mut rng = Rng(seed); let mut side = || -> Vec<f32> { (0..24).map(|_| rng.n() * 2.2).collect() }; let (rl, rr) = (side(), side());
        let ear = |r: &[f32], f: f32| { let p = ((f / 60.0).log2().max(0.0) * 3.0).min(22.9); let i = p as usize; lerp(r[i], r[i + 1], p - i as f32) * smooth(120.0, 600.0, f) };
        let make = |r: &[f32], shut: f32, bounce: f32| { let h = impulse(big, sr, |f| at(f) + ear(r, f) - shut * (1.5 * (f / 420.0).log2().max(0.0) + 2.0 * (f / 2400.0).log2().max(0.0))); let d = (bounce * sr) as usize; let mut o = h.clone(); o.truncate(2048); let mut lp = 0.0; for i in d..2048 { lp += (h[i - d] - lp) * 0.35; o[i] += lp * 0.34; } o };
        let ir = [make(&rl, 0.0, 0.0031), make(&rr, 0.0, 0.0043), make(&rl, 1.0, 0.0031), make(&rr, 1.0, 0.0043)];
        // the same loudness for every car at the same share of its revs, weighed the way ears do
        let (mut e, w) = (0.0, |f: f32| { let q = f * f; let a = 148693636.0 * q * q / ((q + 424.36) * ((q + 11599.29) * (q + 544496.4)).sqrt() * (q + 148693636.0)); a.powf(0.4) });
        let rev = if v.fires == 6 { 95.0 } else { 100.0 }; for h in 1..=80 { let f = h as f32 * rev * 0.5; e += (db(v.on[h - 1] as f32 * -0.5) * db(at(f)) * w(f)).powi(2); } let p: f32 = v.on.iter().map(|x| db(*x as f32 * -0.5).powi(2)).sum(); let k = 0.17 / (e / p).sqrt();
        let ir = ir.map(|h| h.iter().map(|x| x * k).collect::<Vec<f32>>());
        Made { on: cycle(small, v, &v.on), off: cycle(small, v, &v.off), pipe: Response::new([&ir[0], &ir[1], &ir[2], &ir[3]]), fires: v.fires as f32 }
    }
}

/// What the driver and the gearbox ask of the engine in one sample.
pub struct Demand { pub hz: f32, pub load: f32, pub rev: f32, pub lump: f32, pub crackle: f32, pub bang: f32, pub cut: bool }
pub struct Engine { all: Vec<Made>, conv: Convolver, rng: Rng, turn: f32, last: i32, a: [f32; 2], j: [f32; 2], pop: f32, pops: f32, hush: Lp, grit: [Lp; 2], rumble: [Svf; 2], pub hit: bool }
impl Engine {
    pub fn new(sr: f32) -> Self { let (s, b) = (Fft::new(TAB), Fft::new(8192)); Engine { all: VOICES.iter().enumerate().map(|(i, v)| Made::new(v, sr, &s, &b, 77 + 31 * i as u32)).collect(), conv: Convolver::new(), rng: Rng(0x51CA), turn: 0.0, last: 0, a: [1.0; 2], j: [0.0; 2], pop: 0.0, pops: 0.0, hush: Lp { y: 1.0 }, grit: [Lp::default(); 2], rumble: [Svf::new(92.0, 1.1, sr), Svf::new(165.0, 0.9, sr)], hit: false } }
    /// Left and right at the ear, and the bare pulse for whoever else listens to it.
    #[inline] pub fn run(&mut self, v: usize, q: &Demand, dt: f32) -> ([f32; 2], f32) {
        let m = &self.all[v]; self.turn += q.hz * dt; if self.turn >= 1.0 { self.turn -= 1.0; }
        let x = self.turn * m.fires; let i = x as i32; let t = x - i as f32; self.hit = i != self.last;
        if self.hit { // the next cylinder: no two charges burn alike, least of all at idle or on a closed throttle
            self.last = i; let idle = 1.0 - smooth(0.14, 0.32, q.rev); let r = 0.055 + 0.13 * (1.0 - q.load) + q.lump * (0.25 + 2.2 * idle);
            self.a[0] = self.a[1]; let mut a = 1.0 + self.rng.n() * r * 1.5; if self.rng.chance(idle * q.lump * 0.35) { a *= 0.35; } self.a[1] = a.max(0.1); self.j[0] = self.j[1]; self.j[1] = self.rng.n() * (0.0016 + 0.004 * idle * q.lump + 0.0012 * (1.0 - q.load));
            if self.rng.chance(q.crackle * (0.4 + 0.6 * q.rev)) { self.pop = self.rng.range(0.25, 1.0); if self.rng.chance(0.10) { self.pop = 1.9; } }
        }
        let e = t * t * (3.0 - 2.0 * t); let a = lerp(self.a[0], self.a[1], e); let p = self.turn + lerp(self.j[0], self.j[1], e); let p = (p - p.floor()) * TAB as f32; let k = (p as usize).min(TAB - 1); let f = p - k as f32;
        let (on, off) = (lerp(m.on[k], m.on[k + 1], f), lerp(m.off[k], m.off[k + 1], f));
        // the rush of gas between the pulses
        let w = self.rng.n(); let env = 0.25 + 1.3 * (1.0 - t) * (1.0 - t); let g = self.grit[0].run(w, 0.16); let g = self.grit[1].run(g, 0.5) * 2.1 + w * 0.05;
        let live = self.hush.run(if q.cut { 0.05 } else { 1.0 }, 0.012); self.pops += (self.pop - self.pops) * 0.10; self.pop *= 1.0 - 210.0 * dt; let bang = w * self.pops * 2.4 + self.pops * 0.9 * (1.0 - 2.0 * self.pops.min(1.0)) + w * q.bang * 4.5;
        let gain = 0.26 + 0.84 * q.rev.min(1.05).powi(2); let l = q.load; let a_on = l * live * gain; let a_off = (1.0 - l) * (0.26 + 0.12 * q.rev) * lerp(1.0, live, 0.5) * gain;
        let deep = (self.rumble[0].bp(g) * 2.6 + self.rumble[1].bp(g) * 1.5) * env; let on = (on * a + g * env * 0.34 + deep) * a_on; let off = (off * a + g * env * 0.42 + deep * 1.2) * a_off;
        (self.conv.run(on + bang * 0.55, off + bang * 0.45, &m.pipe), on + off)
    }
}
