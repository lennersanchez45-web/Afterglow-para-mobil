//! Drum sounds, built once at start-up and played back as samples.
use crate::dsp::*;

pub const KICK: usize = 0; pub const SNARE: usize = 1; pub const GHOST: usize = 2; pub const HAT: usize = 3; pub const OPEN: usize = 4; pub const RIDE: usize = 5; pub const SHAKE: usize = 6; pub const CRASH: usize = 7; pub const TOM: usize = 8; pub const RIM: usize = 9; pub const DROP: usize = 10; pub const CLAP: usize = 11;

/// Three takes of every drum, so repeated hits never sound identical.
pub struct Kit { pub s: Vec<[Vec<f32>; 3]> }
impl Kit {
    pub fn new(sr: f32) -> Self {
        let mut r = Rng(0x0D12);
        let mut make = |len: f32, f: &mut dyn FnMut(&mut Rng, f32) -> Vec<f32>| -> [Vec<f32>; 3] { [0.0, 1.0, 2.0].map(|k: f32| { let mut v = f(&mut r, k); v.truncate((len * sr) as usize); let n = v.len(); for i in 0..(200.min(n)) { v[n - 1 - i] *= i as f32 / 200.0; } v }) };
        let dt = 1.0 / sr; let n = |t: f32| (t * sr) as usize;
        let ex = |t: f32, d: f32| (-t / d).exp();
        // the cluster of square waves every analogue cymbal is made from
        let metal = |ph: &mut [f32; 6], base: f32| { let mut y = 0.0; for (p, q) in ph.iter_mut().zip([2.0, 3.0, 4.16, 5.43, 6.79, 8.21]) { *p += base * q * dt; *p -= p.floor(); y += if *p < 0.5 { 1.0 } else { -1.0 }; } y / 6.0 };
        let kick = make(0.34, &mut |r, k| { let mut ph = 0.0; let mut c = Svf::new(3400.0, 0.8, sr); (0..n(0.34)).map(|i| { let t = i as f32 * dt; ph += (49.0 + 2.0 * k + 155.0 * ex(t, 0.021) + 300.0 * ex(t, 0.0035)) * dt; let y = sint(ph) * ex(t, 0.115) * 1.25 + c.bp(r.n()) * ex(t, 0.004) * 0.7; tanh(y * 1.7) * 0.86 }).collect() });
        let snare = make(0.36, &mut |r, k| { let (mut a, mut b) = (0.0, 0.0); let mut lo = Svf::new(1900.0 + 120.0 * k, 0.7, sr); let mut hi = Svf::new(5200.0 + 300.0 * k, 0.6, sr); (0..n(0.36)).map(|i| { let t = i as f32 * dt; let bend = 1.0 + 0.55 * ex(t, 0.012); a += 203.0 * bend * dt; b += (347.0 + 4.0 * k) * bend * dt; let w = r.n(); let body = sint(a) * ex(t, 0.075) * 0.85 + sint(b) * ex(t, 0.042) * 0.45; let wires = lo.bp(w) * ex(t, 0.085) * 0.75 + hi.hp(w) * (0.55 * ex(t, 0.055) + 0.18 * ex(t, 0.16)); let crack = w * ex(t, 0.0022) * 0.8; tanh((body + wires + crack) * 1.5) * 0.80 }).collect() });
        let ghost = make(0.16, &mut |r, k| { let mut a = 0.0; let mut lo = Svf::new(1500.0 + 250.0 * k, 0.8, sr); (0..n(0.16)).map(|i| { let t = i as f32 * dt; a += 214.0 * (1.0 + 0.3 * ex(t, 0.01)) * dt; (sint(a) * ex(t, 0.035) * 0.6 + lo.bp(r.n()) * ex(t, 0.038) * 0.7) * 0.8 }).collect() });
        let hat = make(0.10, &mut |r, k| { let mut p = [0.1, 0.3, 0.5, 0.7, 0.2, 0.9]; let mut f = Svf::new(7800.0 + 500.0 * k, 0.8, sr); let mut g = Svf::new(9000.0, 0.9, sr); (0..n(0.10)).map(|i| { let t = i as f32 * dt; let x = metal(&mut p, 331.0) * 0.8 + r.n() * 0.55; (f.hp(x) * 0.8 + g.bp(x) * 0.5) * ex(t, 0.021 + 0.004 * k) }).collect() });
        let open = make(0.42, &mut |r, k| { let mut p = [0.1, 0.3, 0.5, 0.7, 0.2, 0.9]; let mut f = Svf::new(6900.0 + 300.0 * k, 0.8, sr); (0..n(0.42)).map(|i| { let t = i as f32 * dt; f.hp(metal(&mut p, 324.0) * 0.8 + r.n() * 0.5) * ex(t, 0.115) }).collect() });
        let ride = make(1.1, &mut |r, k| { let mut p = [0.1, 0.3, 0.5, 0.7, 0.2, 0.9]; let mut f = Svf::new(5200.0, 0.7, sr); let mut b = [0.0f32; 3]; (0..n(1.1)).map(|i| { let t = i as f32 * dt; let mut bell = 0.0; for (q, h) in b.iter_mut().zip([2480.0 + 30.0 * k, 3710.0, 5325.0]) { *q += h * dt; *q -= q.floor(); bell += sint(*q); } f.hp(metal(&mut p, 287.0) + r.n() * 0.35) * (0.40 * ex(t, 0.05) + 0.24 * ex(t, 0.38)) + bell * 0.055 * ex(t, 0.22) }).collect() });
        let shake = make(0.12, &mut |r, k| { let mut f = Svf::new(6400.0 + 700.0 * k, 1.2, sr); (0..n(0.12)).map(|i| { let t = i as f32 * dt; f.bp(r.n()) * smooth(0.0, 0.022, t) * ex((t - 0.02).max(0.0), 0.022) * 1.3 }).collect() });
        let crash = make(2.4, &mut |r, k| { let mut p = [0.1, 0.3, 0.5, 0.7, 0.2, 0.9]; let mut q = [0.6, 0.2, 0.8, 0.1, 0.4, 0.5]; let mut f = Svf::new(3600.0 + 400.0 * k, 0.6, sr); (0..n(2.4)).map(|i| { let t = i as f32 * dt; f.hp(metal(&mut p, 251.0) * 0.7 + metal(&mut q, 383.0) * 0.6 + r.n() * 0.9) * (0.45 * ex(t, 0.08) + 0.42 * ex(t, 0.62)) }).collect() });
        let tom = make(0.40, &mut |r, k| { let mut a = 0.0; (0..n(0.40)).map(|i| { let t = i as f32 * dt; a += [96.0, 124.0, 158.0][k as usize] * (1.0 + 0.5 * ex(t, 0.03)) * dt; tanh((sint(a) * ex(t, 0.13) + r.n() * ex(t, 0.008) * 0.3) * 1.3) * 0.8 }).collect() });
        let rim = make(0.07, &mut |r, k| { let (mut a, mut b) = (0.0, 0.0); (0..n(0.07)).map(|i| { let t = i as f32 * dt; a += 1720.0 * dt; b += (845.0 + 20.0 * k) * dt; (sint(a) * 0.4 + sint(b) * 0.6 + r.n() * 0.2 * ex(t, 0.002)) * ex(t, 0.011) }).collect() });
        let drop = make(1.9, &mut |r, _| { let mut a = 0.0; let mut f = Svf::new(300.0, 0.7, sr); (0..n(1.9)).map(|i| { let t = i as f32 * dt; a += (30.0 + 58.0 * ex(t, 0.22)) * dt; (sint(a) * ex(t, 0.55) + f.lp(r.n()) * ex(t, 0.25) * 0.8) * 0.85 }).collect() });
        let clap = make(0.25, &mut |r, k| { let mut f = Svf::new(1500.0 + 90.0 * k, 1.1, sr); (0..n(0.25)).map(|i| { let t = i as f32 * dt; let e = [0.0, 0.0105, 0.0215].iter().map(|a| if t >= *a { ex(t - a, 0.0045) } else { 0.0 }).sum::<f32>() * 0.7 + if t > 0.03 { ex(t - 0.03, 0.055) * 0.8 } else { 0.0 }; f.bp(r.n()) * e * 1.5 }).collect() });
        Kit { s: vec![kick, snare, ghost, hat, open, ride, shake, crash, tom, rim, drop, clap] }
    }
}
