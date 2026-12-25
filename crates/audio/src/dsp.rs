//! Building blocks: noise, oscillators, filters, delays, reverb and the limiter.
use std::f32::consts::{PI, TAU};

pub fn lerp(a: f32, b: f32, k: f32) -> f32 { a + (b - a) * k }
pub fn smooth(a: f32, b: f32, x: f32) -> f32 { let t = ((x - a) / (b - a)).clamp(0.0, 1.0); t * t * (3.0 - 2.0 * t) }
pub fn db(x: f32) -> f32 { 10f32.powf(x / 20.0) }
pub fn hz(note: f32) -> f32 { 440.0 * 2f32.powf((note - 69.0) / 12.0) }
/// Soft saturation: straight for quiet signals, never beyond ±1.
#[inline] pub fn tanh(x: f32) -> f32 { let x = x.clamp(-4.97, 4.97); let q = x * x; (x * (135135.0 + q * (17325.0 + q * (378.0 + q))) / (135135.0 + q * (62370.0 + q * (3150.0 + q * 28.0)))).clamp(-1.0, 1.0) }
/// Fast sine of a phase counted in turns.
#[inline] pub fn sint(p: f32) -> f32 { let x = p - (p + 0.5).floor(); let y = 8.0 * x - 16.0 * x * x.abs(); y * (0.775 + 0.225 * y.abs()) }

#[derive(Clone)]
pub struct Rng(pub u32);
impl Rng {
    #[inline] pub fn next(&mut self) -> u32 { let mut x = self.0; x ^= x << 13; x ^= x >> 17; x ^= x << 5; self.0 = x; x }
    /// 0..1
    #[inline] pub fn f(&mut self) -> f32 { (self.next() >> 8) as f32 / 16777216.0 }
    /// -1..1
    #[inline] pub fn n(&mut self) -> f32 { self.f() * 2.0 - 1.0 }
    pub fn below(&mut self, n: usize) -> usize { ((self.f() * n as f32) as usize).min(n - 1) }
    pub fn chance(&mut self, p: f32) -> bool { self.f() < p }
    pub fn range(&mut self, a: f32, b: f32) -> f32 { lerp(a, b, self.f()) }
}

/// Pink noise: equal energy per octave, like most noise in nature.
#[derive(Clone, Default)]
pub struct Pink { b: [f32; 3] }
impl Pink { #[inline] pub fn next(&mut self, w: f32) -> f32 { let b = &mut self.b; b[0] = 0.99765 * b[0] + w * 0.0990460; b[1] = 0.96300 * b[1] + w * 0.2965164; b[2] = 0.57000 * b[2] + w * 1.0526913; (b[0] + b[1] + b[2] + w * 0.1848) * 0.22 } }

/// One-pole low-pass; also used to ease parameters.
#[derive(Clone, Copy, Default)]
pub struct Lp { pub y: f32 }
impl Lp { #[inline] pub fn run(&mut self, x: f32, k: f32) -> f32 { self.y += (x - self.y) * k; self.y } }
/// Coefficient for `Lp` at a cut-off frequency.
pub fn pole(f: f32, sr: f32) -> f32 { 1.0 - (-TAU * f / sr).exp() }

#[derive(Clone, Copy, Default)]
pub struct Dc { x: f32, y: f32 }
impl Dc { #[inline] pub fn run(&mut self, x: f32) -> f32 { self.y = x - self.x + 0.9985 * self.y; self.x = x; self.y } }

/// State-variable filter that stays stable while its cut-off moves.
#[derive(Clone, Copy, Default)]
pub struct Svf { a: f32, b: f32, g: f32, k: f32, a1: f32, a2: f32, a3: f32, pub low: f32, pub band: f32, pub high: f32 }
impl Svf {
    pub fn new(f: f32, q: f32, sr: f32) -> Self { let mut s = Svf::default(); s.set(f, q, sr); s }
    pub fn set(&mut self, f: f32, q: f32, sr: f32) { self.g = (PI * (f / sr).clamp(0.0002, 0.47)).tan(); self.k = 1.0 / q; self.a1 = 1.0 / (1.0 + self.g * (self.g + self.k)); self.a2 = self.g * self.a1; self.a3 = self.g * self.a2; }
    #[inline] pub fn run(&mut self, x: f32) { let v3 = x - self.b; let v1 = self.a1 * self.a + self.a2 * v3; let v2 = self.b + self.a2 * self.a + self.a3 * v3; self.a = 2.0 * v1 - self.a; self.b = 2.0 * v2 - self.b; self.low = v2; self.band = v1; self.high = x - self.k * v1 - v2; }
    #[inline] pub fn lp(&mut self, x: f32) -> f32 { self.run(x); self.low }
    #[inline] pub fn hp(&mut self, x: f32) -> f32 { self.run(x); self.high }
    /// Band-pass with unity gain at the centre.
    #[inline] pub fn bp(&mut self, x: f32) -> f32 { self.run(x); self.band * self.k }
}

/// Sawtooth without the harsh digital edge (polyBLEP).
#[inline] pub fn saw(p: &mut f32, d: f32) -> f32 { *p += d; if *p >= 1.0 { *p -= 1.0; } let t = *p; let mut v = 2.0 * t - 1.0; if t < d { let x = t / d; v -= x + x - x * x - 1.0; } else if t > 1.0 - d { let x = (t - 1.0) / d; v -= x * x + x + x + 1.0; } v }

#[derive(Clone)]
pub struct Delay { b: Vec<f32>, i: usize }
impl Delay {
    pub fn new(n: usize) -> Self { Delay { b: vec![0.0; n.next_power_of_two().max(4)], i: 0 } }
    #[inline] pub fn push(&mut self, x: f32) { self.i = (self.i + 1) & (self.b.len() - 1); self.b[self.i] = x; }
    #[inline] pub fn at(&self, n: usize) -> f32 { self.b[self.i.wrapping_sub(n) & (self.b.len() - 1)] }
    #[inline] pub fn frac(&self, d: f32) -> f32 { let n = d as usize; let f = d - n as f32; let (a, b) = (self.at(n), self.at(n + 1)); a + (b - a) * f }
}

/// Reverb: eight delay lines feeding each other through a Hadamard matrix, slowly moving so the tail never rings.
pub struct Room { pre: Delay, d: Vec<Delay>, len: [f32; 8], lp: [Lp; 8], hp: [Lp; 2], ph: f32, ap: [[Delay; 2]; 2], al: [usize; 2], g: [f32; 8], k: f32, q: f32, wait: usize, sr: f32 }
impl Room {
    /// `size` 1 is a large hall, `decay` the seconds until silence, `damp` the frequency the walls start to swallow.
    pub fn new(sr: f32, size: f32, decay: f32, damp: f32, wait: f32) -> Self {
        let len = [0.0297f32, 0.0371, 0.0411, 0.0437, 0.0531, 0.0613, 0.0677, 0.0739].map(|x| x * size * sr);
        let al = [(0.0051 * sr) as usize, (0.0127 * sr) as usize];
        let mut r = Room { pre: Delay::new((wait * sr) as usize + 8), d: len.iter().map(|l| Delay::new(*l as usize + 64)).collect(), len, lp: [Lp::default(); 8], hp: [Lp::default(); 2], ph: 0.0, ap: [0, 1].map(|c| [Delay::new(al[0] + c * 23 + 8), Delay::new(al[1] + c * 37 + 8)]), al, g: [0.0; 8], k: pole(damp, sr), q: pole(160.0, sr), wait: (wait * sr) as usize, sr };
        r.tail(decay);
        r
    }
    pub fn tail(&mut self, decay: f32) { let sr = self.sr; self.g = self.len.map(|l| 0.001f32.powf(l / sr / decay) * 0.35355); }
    #[inline] pub fn run(&mut self, l: f32, r: f32) -> (f32, f32) {
        self.ph += 0.23 / self.sr; if self.ph > 1.0 { self.ph -= 1.0; }
        self.pre.push((l + r) * 0.5 + 1e-14); let m = self.pre.at(self.wait); let sd = (l - r) * 0.5; let mut io = [m + sd, m - sd];
        for c in 0..2 { for k in 0..2 { let n = self.al[k] + c * [23, 37][k]; let z = self.ap[c][k].at(n - 1); let y = io[c] + z * 0.62; self.ap[c][k].push(y); io[c] = z - y * 0.62; } }
        let mut v = [0.0; 8];
        for i in 0..8 { let m = sint(self.ph * (1.0 + (i % 3) as f32) + i as f32 * 0.13) * 5.0; v[i] = self.lp[i].run(self.d[i].frac(self.len[i] - 8.0 + m), self.k); }
        let (ol, or) = (v[0] + v[2] - v[4] + v[6], v[1] - v[3] + v[5] + v[7]);
        for i in 0..8 { v[i] *= self.g[i]; }
        let mut h = 1; while h < 8 { let mut i = 0; while i < 8 { for j in i..i + h { let (a, b) = (v[j], v[j + h]); v[j] = a + b; v[j + h] = a - b; } i += h * 2; } h *= 2; }
        for i in 0..8 { self.d[i].push(v[i] + io[i & 1] * 0.5); }
        (ol - self.hp[0].run(ol, self.q), or - self.hp[1].run(or, self.q))
    }
}

/// Look-ahead limiter: turns down just before a peak instead of clipping it.
pub struct Limiter { d: [Delay; 2], n: usize, g: f32, peak: Vec<f32>, i: usize, rel: f32, hold: f32, pub cut: f32 }
impl Limiter {
    pub fn new(sr: f32) -> Self { let n = (0.0032 * sr) as usize; Limiter { d: [Delay::new(n + 4), Delay::new(n + 4)], n, g: 1.0, peak: vec![1.0; 8], i: 0, rel: 1.0 - (-1.0 / (0.16 * sr)).exp(), hold: 1.0, cut: 1.0 } }
    #[inline] pub fn run(&mut self, l: f32, r: f32, top: f32) -> (f32, f32) {
        self.d[0].push(l); self.d[1].push(r); let p = l.abs().max(r.abs()); let want = if p > top { top / p } else { 1.0 };
        // smallest gain wanted over the look-ahead, kept in eight buckets
        let b = self.n / 8 + 1; self.i += 1; if self.i % b == 0 { let k = (self.i / b) % 8; self.peak[k] = 1.0; } let k = (self.i / b) % 8; self.peak[k] = self.peak[k].min(want);
        self.hold = self.peak.iter().fold(1.0f32, |a, b| a.min(*b)); self.g += (self.hold - self.g) * if self.hold < self.g { 6.5 / self.n as f32 } else { self.rel };
        self.cut = self.g; let q = |x: f32| (x * self.g).clamp(-top, top); (q(self.d[0].at(self.n)), q(self.d[1].at(self.n)))
    }
}

/// Position in the stereo picture, -1 left .. 1 right, at even loudness.
#[inline] pub fn pan(x: f32, p: f32) -> (f32, f32) { let a = (p.clamp(-1.0, 1.0) + 1.0) * PI * 0.25; (x * a.cos() * 1.414, x * a.sin() * 1.414) }
