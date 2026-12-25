use glam::{Vec2, Vec3};

#[derive(Clone, Copy, Debug)]
pub struct Rng(u64);
impl Rng {
    pub fn new(seed: u64) -> Self {
        let mut r = Rng(seed ^ 0x9E37_79B9_7F4A_7C15);
        r.next();
        r
    }
    pub fn from2(seed: u64, a: i32, b: i32) -> Self {
        Self::new(seed ^ (a as u32 as u64).wrapping_mul(0xD6E8_FEB8_6659_FD93) ^ (b as u32 as u64).wrapping_mul(0xA076_1D64_78BD_642F))
    }
    pub fn next(&mut self) -> u64 {
        self.0 = self.0.wrapping_add(0x9E37_79B9_7F4A_7C15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        z ^ (z >> 31)
    }
    pub fn f(&mut self) -> f32 {
        (self.next() >> 40) as f32 / (1u64 << 24) as f32
    }
    pub fn range(&mut self, a: f32, b: f32) -> f32 {
        a + (b - a) * self.f()
    }
    pub fn below(&mut self, n: usize) -> usize {
        (self.next() % n.max(1) as u64) as usize
    }
    pub fn chance(&mut self, p: f32) -> bool {
        self.f() < p
    }
}

pub fn lerp(a: f32, b: f32, t: f32) -> f32 {
    a + (b - a) * t
}
pub fn lerp3(a: Vec3, b: Vec3, t: f32) -> Vec3 {
    a + (b - a) * t
}
pub fn smooth(a: f32, b: f32, x: f32) -> f32 {
    let t = ((x - a) / (b - a)).clamp(0.0, 1.0);
    t * t * (3.0 - 2.0 * t)
}
/// Frame-rate independent approach.
pub fn damp(cur: f32, target: f32, rate: f32, dt: f32) -> f32 {
    target + (cur - target) * (-rate * dt).exp()
}
pub fn wrap_angle(a: f32) -> f32 {
    let t = std::f32::consts::TAU;
    a - t * (a / t).round()
}
pub fn dir(h: f32) -> Vec2 {
    Vec2::new(h.cos(), h.sin())
}
fn hash2(x: i32, y: i32) -> f32 {
    let mut h = (x as u32).wrapping_mul(374_761_393).wrapping_add((y as u32).wrapping_mul(668_265_263));
    h = (h ^ (h >> 13)).wrapping_mul(1_274_126_177);
    ((h ^ (h >> 16)) & 0xFFFF) as f32 / 65535.0
}
pub fn vnoise(x: f32, y: f32) -> f32 {
    let (xi, yi) = (x.floor(), y.floor());
    let (u, v) = (x - xi, y - yi);
    let (u, v) = (u * u * (3.0 - 2.0 * u), v * v * (3.0 - 2.0 * v));
    let (i, j) = (xi as i32, yi as i32);
    lerp(lerp(hash2(i, j), hash2(i + 1, j), u), lerp(hash2(i, j + 1), hash2(i + 1, j + 1), u), v)
}
/// Fractal value noise, roughly 0..1.
pub fn fbm(mut x: f32, mut y: f32, oct: u32) -> f32 {
    let (mut a, mut s, mut n) = (0.5, 0.0, 0.0);
    for _ in 0..oct {
        s += a * vnoise(x, y);
        n += a;
        a *= 0.5;
        x = x * 2.03 + 17.3;
        y = y * 2.03 + 9.1;
    }
    s / n
}
