//! Tyres sliding over asphalt. Tread blocks stick, let go and stick again some nine hundred times a second, and that is the howl.
//! Pitch, overtones, wander and the way it breaks up follow measurements of real cars turning round and pulling away on squealing
//! tyres: the rear pair near 900 to 1050 Hz, a loaded front one near 600 to 690, the tone 20 dB and more clear of the hiss.
use crate::dsp::*;

/// Where each tyre sings, where it sits, how eager it is.
const SING: [(f32, f32, f32); 4] = [(948.0, -0.45, 1.0), (1012.0, 0.45, 0.85), (634.0, -0.25, 0.75), (688.0, 0.3, 0.55)];
/// Overtones as measured, and a second way the carcass rings that is not quite a multiple.
const OVER: [f32; 6] = [1.0, 0.29, 0.18, 0.115, 0.062, 0.035];

#[derive(Clone, Copy, Default)]
struct One { ph: f32, ph2: f32, slow: Lp, fast: Lp, grip: Lp, hold: f32, want: f32, open: Lp, rough: Lp, level: Lp, f: f32, seat: f32, bite: f32, over: Lp, glide: Lp }
pub struct Tyres { one: [One; 4], rng: Rng, tick: u32, hiss: [Svf; 2], body: [Svf; 2], high: [Lp; 2], pink: [Pink; 2], turn: f32, bed: Lp, low: Lp, start: f32, was: f32 }

pub struct Slide { pub rear: f32, pub front: f32, pub speed: f32, pub slip: f32, pub heat: f32, pub locked: f32, pub gas: f32, pub dry: f32, pub rate: f32 }

impl Tyres {
    pub fn new(sr: f32) -> Self { Tyres { one: [One::default(); 4], rng: Rng(0x7123), tick: 0, hiss: [Svf::new(1500.0, 0.5, sr), Svf::new(1800.0, 0.5, sr)], body: [Svf::new(210.0, 0.8, sr), Svf::new(250.0, 0.8, sr)], high: [Lp::default(); 2], pink: Default::default(), turn: 0.0, bed: Lp::default(), low: Lp::default(), start: 0.0, was: 0.0 } }
    pub fn run(&mut self, s: &Slide, sr: f32, out: &mut [[f32; 2]]) {
        let dt = 1.0 / sr; let rear = smooth(1.2, 6.5, s.rear); let front = smooth(1.0, 4.5, s.front); let hard = smooth(9.0, 24.0, s.rear);
        // the moment the tyres let go they bite and yelp
        if rear > 0.35 && self.was < 0.12 { self.start = 1.0; } self.was = if rear < 0.12 { rear } else { self.was.max(rear) };
        let wild = 0.25 + 0.5 * hard; // spinning ones slip in and out of tune more often
        for (i, o) in self.one.iter_mut().enumerate() {
            let back = i < 2; let k = if back { rear.max(s.locked * smooth(1.0, 8.0, s.speed)) } else { (front * 0.9).max(rear * 0.45 * smooth(0.10, 0.45, s.slip.abs())) };
            // deeper with weight, heat and a locked wheel, higher with a quicker slide
            let f = SING[i].0 * lerp(0.93, 1.05, smooth(3.0, 18.0, if back { s.rear } else { s.speed * s.slip.abs() })) * lerp(1.0, 0.92, s.heat * s.gas) * lerp(1.0, 0.80, if back { s.locked } else { 0.0 }) * lerp(0.62, 1.0, s.rate) * (1.0 + 0.10 * self.start);
            o.f = f; o.want = k * SING[i].2 * (0.70 + 0.30 * smooth(0.05, 0.5, s.heat)) * s.dry;
        }
        let (k_s, k_f, k_o, k_c, k_l, k_r) = (pole(2.2, sr), pole(26.0, sr), pole(16.0, sr), pole(7.0, sr), pole(11.0, sr), pole(75.0, sr));
        let hush = lerp(1.0, 0.30, 1.0 - s.dry); let bed = rear.max(front * 0.6) * hush; let spin = (s.speed + s.rear * s.gas) * 0.5; let mid = 1900.0 + 45.0 * s.rear; for (c, h) in self.hiss.iter_mut().enumerate() { h.set(mid * (1.0 + 0.2 * c as f32), 0.45, sr); }
        for q in out.iter_mut() {
            let (mut l, mut r) = (0.0, 0.0); self.start = (self.start - dt * 4.5).max(0.0); self.turn += spin * dt; self.turn -= self.turn.floor(); self.tick += 1;
            let (w, w2) = (self.rng.n(), self.rng.n());
            for (i, o) in self.one.iter_mut().enumerate() {
                let lv = o.level.run(o.want, k_l); if lv < 0.0008 { continue; }
                // now and then a tyre loses its note for a moment and only scrubs
                o.hold -= dt; if o.hold <= 0.0 { let sing = o.grip.y < 0.5; o.grip.y = if sing { 1.0 } else { 0.0 }; o.hold = if sing { self.rng.range(0.07, 0.50) * (1.35 - 0.7 * wild) } else { self.rng.range(0.02, 0.06 + 0.20 * wild) }; if sing { o.seat = self.rng.n() * 0.055; o.bite = 1.0; } }
                let open = o.open.run(o.grip.y, if o.grip.y > 0.5 { k_o * 3.0 } else { k_o });
                let n = if i & 1 == 0 { w } else { w2 }; let n = if i < 2 { n } else { -n * 0.7 + w * 0.3 };
                // it catches its note from a little above and settles, never quite where it sang before
                o.bite *= 1.0 - 26.0 * dt; let gl = o.glide.run(o.seat, k_o); let ov = o.over.run(w2 * 26.0, k_c).clamp(-1.0, 1.0); let sl = o.slow.run(n * 90.0, k_s).clamp(-1.5, 1.5); let fa = o.fast.run(n * 24.0, k_f).clamp(-1.5, 1.5); let ro = o.rough.run(n * 7.0, k_r).clamp(-1.0, 1.0);
                let f = o.f * (1.0 + 0.034 * sl + 0.013 * fa + gl + 0.07 * o.bite - 0.05 * (1.0 - open)); o.ph += f * dt; if o.ph >= 1.0 { o.ph -= 1.0; } o.ph2 += f * 1.83 * (1.0 + 0.01 * sl) * dt; if o.ph2 >= 1.0 { o.ph2 -= 1.0; }
                let p = o.ph; let mut y = 0.0; for (h, a) in OVER.iter().enumerate() { y += sint(p * (h + 1) as f32 + 0.17 * h as f32) * a * if h == 0 { 1.0 } else { 1.0 + 1.1 * ov }; } y += sint(o.ph2) * (0.18 + 0.30 * ov.max(-0.5));
                let round = 1.0 - 0.16 * (0.5 + 0.5 * sint(self.turn + i as f32 * 0.37)); let y = tanh(y * (1.1 + 0.5 * ro) * lv) * open * round * (1.0 + 0.55 * ro); let (a, b) = pan(y * 0.165, SING[i].1); l += a; r += b;
            }
            // the scrub under it: rubber tearing, wide and flat up to four kilohertz, with some weight below
            let b = self.bed.run(bed, k_c * 1.6); if b > 0.001 { let (p, p2) = (self.pink[0].next(w), self.pink[1].next(w2)); let g = b * (0.75 + 0.45 * hard); let lo = self.low.run(0.5 + 0.5 * hard, k_c) * b;
                let x = self.high[0].run(self.hiss[0].bp(p), 0.45); let y = self.high[1].run(self.hiss[1].bp(p2), 0.45); l += x * g * 0.62 + self.body[0].bp(p) * lo * 0.55; r += y * g * 0.62 + self.body[1].bp(p2) * lo * 0.55; }
            q[0] += l; q[1] += r;
        }
    }
}
