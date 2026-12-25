//! A small Fourier transform and the convolver built on it: plays a signal through a measured response at almost no cost.
use std::f32::consts::{PI, TAU};
#[derive(Clone, Copy, Default, Debug)]
pub struct C(pub f32, pub f32);
impl C { #[inline] pub fn mul(self, o: C) -> C { C(self.0 * o.0 - self.1 * o.1, self.0 * o.1 + self.1 * o.0) } #[inline] pub fn conj(self) -> C { C(self.0, -self.1) } }

pub struct Fft { n: usize, w: Vec<C>, rev: Vec<u32> }
impl Fft {
    pub fn new(n: usize) -> Self { let b = n.trailing_zeros(); Fft { n, w: (0..n / 2).map(|i| { let a = -TAU * i as f32 / n as f32; C(a.cos(), a.sin()) }).collect(), rev: (0..n as u32).map(|i| i.reverse_bits() >> (32 - b)).collect() } }
    /// In place. `back` gives the inverse, already divided by the length.
    pub fn run(&self, x: &mut [C], back: bool) {
        let n = self.n; let x = &mut x[..n]; for i in 0..n { let j = self.rev[i] as usize; if i < j { x.swap(i, j); } }
        if back { for v in x.iter_mut() { v.1 = -v.1; } }
        let mut l = 2; while l <= n { let (h, s) = (l / 2, n / l); for part in x.chunks_exact_mut(l) { let (a, b) = part.split_at_mut(h); for k in 0..h { let t = b[k].mul(self.w[k * s]); let u = a[k]; a[k] = C(u.0 + t.0, u.1 + t.1); b[k] = C(u.0 - t.0, u.1 - t.1); } } l *= 2; }
        if back { let k = 1.0 / n as f32; for v in x.iter_mut() { *v = C(v.0 * k, -v.1 * k); } }
    }
}

/// The impulse that has a given loudness at every frequency and answers as early as it can, the way a pipe does. `db` is asked per hertz.
pub fn impulse(f: &Fft, sr: f32, db: impl Fn(f32) -> f32) -> Vec<f32> {
    let n = f.n; let mut x: Vec<C> = (0..n).map(|i| { let k = i.min(n - i); C(db((k as f32 * sr / n as f32).max(1.0)) * 0.115129, 0.0) }).collect();
    f.run(&mut x, true); for (i, v) in x.iter_mut().enumerate() { let k = if i == 0 || i == n / 2 { 1.0 } else if i < n / 2 { 2.0 } else { 0.0 }; *v = C(v.0 * k, 0.0); }
    f.run(&mut x, false); for v in x.iter_mut() { let e = v.0.exp(); *v = C(e * v.1.cos(), e * v.1.sin()); } f.run(&mut x, true); x.iter().map(|v| v.0).collect()
}

const B: usize = 128;
const P: usize = 16;
/// Two inputs into two outputs through four responses of `B * P` samples each.
pub struct Response { h: Vec<[C; 4]> }
impl Response {
    /// `ir` as [first input to left, to right, second input to left, to right].
    pub fn new(ir: [&[f32]; 4]) -> Self {
        let f = Fft::new(2 * B); let mut h = vec![[C::default(); 4]; P * (B + 1)];
        for (c, ir) in ir.iter().enumerate() { for p in 0..P { let mut x = [C::default(); 2 * B]; for i in 0..B { let n = p * B + i; let fade = 0.5 + 0.5 * (PI * n as f32 / (P * B) as f32).cos(); x[i].0 = ir.get(n).copied().unwrap_or(0.0) * fade; } f.run(&mut x, false); for k in 0..=B { h[p * (B + 1) + k][c] = x[k]; } } }
        Response { h }
    }
}
pub struct Convolver { f: Fft, past: Vec<[C; 2]>, at: usize, input: [C; 2 * B], out: [[f32; 2]; B], i: usize }
impl Convolver {
    pub fn new() -> Self { Convolver { f: Fft::new(2 * B), past: vec![[C::default(); 2]; P * (B + 1)], at: 0, input: [C::default(); 2 * B], out: [[0.0; 2]; B], i: 0 } }
    /// One sample in, one out, `B` samples later.
    #[inline] pub fn run(&mut self, a: f32, b: f32, r: &Response) -> [f32; 2] {
        let o = self.out[self.i]; self.input[B + self.i] = C(a, b); self.i += 1; if self.i == B { self.i = 0; self.block(r); } o
    }
    fn block(&mut self, r: &Response) {
        let mut x = self.input; self.input.copy_within(B.., 0); self.f.run(&mut x, false); self.at = (self.at + P - 1) % P;
        // both inputs travelled as one complex signal; take them apart again
        let row = &mut self.past[self.at * (B + 1)..][..B + 1]; for (k, v) in row.iter_mut().enumerate() { let (p, q) = (x[k], x[(2 * B - k) % (2 * B)].conj()); *v = [C((p.0 + q.0) * 0.5, (p.1 + q.1) * 0.5), C((p.1 - q.1) * 0.5, (q.0 - p.0) * 0.5)]; }
        let (mut l, mut rr) = ([C::default(); B + 1], [C::default(); B + 1]);
        for p in 0..P { let xs = &self.past[((self.at + p) % P) * (B + 1)..][..B + 1]; let hs = &r.h[p * (B + 1)..][..B + 1];
            for k in 0..=B { let ([a, b], h) = (xs[k], hs[k]); let (s, t) = (a.mul(h[0]), b.mul(h[2])); l[k].0 += s.0 + t.0; l[k].1 += s.1 + t.1; let (s, t) = (a.mul(h[1]), b.mul(h[3])); rr[k].0 += s.0 + t.0; rr[k].1 += s.1 + t.1; } }
        let mut y = [C::default(); 2 * B]; for k in 0..=B { y[k] = C(l[k].0 - rr[k].1, l[k].1 + rr[k].0); } for k in 1..B { let (p, q) = (l[k].conj(), rr[k].conj()); y[2 * B - k] = C(p.0 - q.1, p.1 + q.0); }
        self.f.run(&mut y, true); for i in 0..B { self.out[i] = [y[B + i].0, y[B + i].1]; }
    }
}
