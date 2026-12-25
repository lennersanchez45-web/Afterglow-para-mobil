//! Physically based atmosphere: Rayleigh + Mie + ozone with multiple scattering (after Hillaire 2020).
//! Two small tables are solved once on the CPU; the GPU uses them for the sky, the CPU for sun colour, ambient and haze.
use glam::{vec3, Vec3};

pub const RG: f32 = 6360.0;
pub const RT: f32 = 6460.0;
pub const T_SIZE: (usize, usize) = (256, 64);
pub const M_SIZE: usize = 32;
const RAY: Vec3 = vec3(5.802e-3, 13.558e-3, 33.1e-3);
const MIE_S: f32 = 5.2e-3;
const MIE_E: f32 = 5.8e-3;
const OZO: Vec3 = vec3(0.650e-3, 1.881e-3, 0.085e-3);
const PI: f32 = std::f32::consts::PI;

pub struct Atmo { t: Vec<Vec3>, m: Vec<Vec3> }

fn density(h: f32) -> (f32, f32, f32) { ((-h / 8.0).exp(), (-h / 1.2).exp(), (1.0 - (h - 25.0).abs() / 15.0).max(0.0)) }
fn exp3(v: Vec3) -> Vec3 { vec3(v.x.exp(), v.y.exp(), v.z.exp()) }
/// Distance along a ray to a sphere centred on the planet; None when it misses.
fn hit(r: f32, mu: f32, rad: f32) -> Option<f32> {
    let d = r * r * (mu * mu - 1.0) + rad * rad;
    if d < 0.0 { return None; }
    let s = d.sqrt();
    let (a, b) = (-r * mu - s, -r * mu + s);
    if a > 0.0 { Some(a) } else if b > 0.0 { Some(b) } else { None }
}
fn bilinear(t: &[Vec3], w: usize, h: usize, u: f32, v: f32) -> Vec3 {
    let (x, y) = ((u.clamp(0.0, 1.0) * w as f32 - 0.5).max(0.0), (v.clamp(0.0, 1.0) * h as f32 - 0.5).max(0.0));
    let (x0, y0) = ((x as usize).min(w - 1), (y as usize).min(h - 1));
    let (x1, y1) = ((x0 + 1).min(w - 1), (y0 + 1).min(h - 1));
    let (fx, fy) = (x - x0 as f32, y - y0 as f32);
    (t[y0 * w + x0] * (1.0 - fx) + t[y0 * w + x1] * fx) * (1.0 - fy) + (t[y1 * w + x0] * (1.0 - fx) + t[y1 * w + x1] * fx) * fy
}

impl Default for Atmo { fn default() -> Self { Self::new() } }
impl Atmo {
    pub fn new() -> Self {
        let (w, h) = T_SIZE;
        let mut a = Atmo { t: vec![Vec3::ZERO; w * h], m: vec![Vec3::ZERO; M_SIZE * M_SIZE] };
        // Transmittance to space. u = cosine of the zenith angle (-0.25..1, squared towards the horizon), v = sqrt(height).
        for j in 0..h { for i in 0..w {
            let (u, v) = ((i as f32 + 0.5) / w as f32, (j as f32 + 0.5) / h as f32);
            let r = RG + (v * v * 100.0).max(0.001);
            let mu = Self::u_mu(u);
            let n = 48;
            let Some(len) = hit(r, mu, RT) else { a.t[j * w + i] = Vec3::ONE; continue };
            let mut od = Vec3::ZERO;
            for k in 0..n {
                let t = len * (k as f32 + 0.5) / n as f32;
                let (dr, dm, dz) = density(((r * r + t * t + 2.0 * r * t * mu).sqrt() - RG).max(0.0));
                od += (RAY * dr + Vec3::splat(MIE_E * dm) + OZO * dz) * len / n as f32;
            }
            a.t[j * w + i] = exp3(-od);
        } }
        // Multiple scattering: isotropic higher orders as a geometric series. u = sun cosine, v = height.
        let mut m = a.m.clone();
        for j in 0..M_SIZE { for i in 0..M_SIZE {
            let mus = (i as f32 + 0.5) / M_SIZE as f32 * 1.5 - 0.5;
            let r = RG + ((j as f32 + 0.5) / M_SIZE as f32 * 100.0).max(0.01);
            let sun = vec3((1.0 - mus * mus).max(0.0).sqrt(), mus, 0.0);
            let (mut l2, mut f) = (Vec3::ZERO, Vec3::ZERO);
            const N: usize = 64;
            for q in 0..N {
                let y = 1.0 - 2.0 * (q as f32 + 0.5) / N as f32;
                let p = q as f32 * 2.399_963;
                let d = vec3((1.0 - y * y).sqrt() * p.cos(), y, (1.0 - y * y).sqrt() * p.sin());
                let ground = hit(r, d.y, RG);
                let len = ground.unwrap_or_else(|| hit(r, d.y, RT).unwrap_or(0.0));
                let (mut tr, st) = (Vec3::ONE, 20);
                for k in 0..st {
                    let t = len * (k as f32 + 0.5) / st as f32;
                    let x = vec3(d.x * t, r + d.y * t, d.z * t);
                    let rr = x.length();
                    let (dr, dm, dz) = density(rr - RG);
                    let (sr, sm) = (RAY * dr, MIE_S * dm);
                    let ext = sr + Vec3::splat(MIE_E * dm) + OZO * dz;
                    let dt = exp3(-ext * len / st as f32);
                    let s = sr + Vec3::splat(sm);
                    let int = |c: Vec3| c * (Vec3::ONE - dt) / ext.max(Vec3::splat(1e-7));
                    l2 += tr * int(s * a.trans(rr, x.dot(sun) / rr)) / (4.0 * PI) / N as f32;
                    f += tr * int(s) / N as f32;
                    tr *= dt;
                }
                if ground.is_some() { let x = vec3(d.x * len, r + d.y * len, d.z * len).normalize(); l2 += tr * a.trans(RG + 0.001, x.dot(sun)) * x.dot(sun).max(0.0) * 0.25 / PI / N as f32; }
            }
            m[j * M_SIZE + i] = l2 / (Vec3::ONE - f);
        } }
        a.m = m;
        a
    }
    fn u_mu(u: f32) -> f32 { if u < 0.35 { let t = 1.0 - u / 0.35; -0.25 * t * t } else { let t = (u - 0.35) / 0.65; t * t } }
    fn mu_u(mu: f32) -> f32 { if mu < 0.0 { 0.35 * (1.0 - (-mu / 0.25).min(1.0).sqrt()) } else { 0.35 + 0.65 * mu.sqrt() } }
    /// Fraction of sunlight reaching radius `r` (km) from a sun at cosine `mu`; zero inside the planet's shadow.
    pub fn trans(&self, r: f32, mu: f32) -> Vec3 {
        let horizon = -(1.0 - (RG / r.max(RG)).powi(2)).max(0.0).sqrt();
        let vis = ((mu - horizon) / 0.0093 + 0.5).clamp(0.0, 1.0);
        bilinear(&self.t, T_SIZE.0, T_SIZE.1, Self::mu_u(mu), ((r - RG).max(0.0) / 100.0).sqrt()) * vis
    }
    fn multi(&self, r: f32, mu: f32) -> Vec3 { bilinear(&self.m, M_SIZE, M_SIZE, (mu + 0.5) / 1.5, (r - RG) / 100.0) }
    /// Sky radiance for unit sunlight. Mirrors `atmosphere()` in atmo.wgsl.
    pub fn sky(&self, d: Vec3, sun: Vec3) -> Vec3 {
        let r = RG + 0.2;
        let len = hit(r, d.y, RG).unwrap_or_else(|| hit(r, d.y, RT).unwrap_or(0.0));
        let mu = d.dot(sun);
        let pr = 3.0 / (16.0 * PI) * (1.0 + mu * mu);
        let g = 0.80f32;
        let pm = 3.0 / (8.0 * PI) * (1.0 - g * g) * (1.0 + mu * mu) / ((2.0 + g * g) * (1.0 + g * g - 2.0 * g * mu).powf(1.5));
        let (mut tr, mut l, n, mut t0) = (Vec3::ONE, Vec3::ZERO, 24, 0.0);
        for k in 0..n {
            let t1 = len * ((k + 1) as f32 / n as f32).powi(2);
            let (dt, t) = (t1 - t0, (t0 + t1) * 0.5);
            t0 = t1;
            let x = vec3(d.x * t, r + d.y * t, d.z * t);
            let rr = x.length();
            let (dr, dm, dz) = density((rr - RG).max(0.0));
            let (sr, sm) = (RAY * dr, Vec3::splat(MIE_S * dm));
            let ext = sr + Vec3::splat(MIE_E * dm) + OZO * dz;
            let st = exp3(-ext * dt);
            let ms = x.dot(sun) / rr;
            let s = (sr * pr + sm * pm) * self.trans(rr, ms) + (sr + sm) * self.multi(rr, ms);
            l += tr * s * (Vec3::ONE - st) / ext.max(Vec3::splat(1e-7));
            tr *= st;
        }
        l
    }
    /// Both tables as rgba16float texels.
    pub fn texels(&self) -> (Vec<[u16; 4]>, Vec<[u16; 4]>) {
        let c = |v: &Vec<Vec3>| v.iter().map(|x| [half(x.x), half(x.y), half(x.z), half(1.0)]).collect();
        (c(&self.t), c(&self.m))
    }
}
fn half(x: f32) -> u16 {
    if x < 6.0e-8 { return 0; }
    if x < 6.1e-5 { return (x * 16_777_216.0).round() as u16; }
    let b = x.min(65504.0).to_bits() + 0x1000;
    (((b >> 23) - 112) << 10) as u16 | ((b >> 13) & 0x3ff) as u16
}

#[test]
fn sky_is_plausible() {
    let a = Atmo::new();
    let at = |e: f32| vec3(e.to_radians().cos(), e.to_radians().sin(), 0.0);
    let noon = a.sky(Vec3::Y, at(60.0));
    assert!(noon.z > noon.x * 2.0, "blue overhead by day {noon}");
    let set = a.trans(RG + 0.05, 1.0f32.to_radians().sin());
    assert!(set.x > set.z * 8.0, "red at sunset {set}");
    for e in [15.0, 5.0, 0.0, -4.0] { println!("sun {e}: disc {} zenith {} west {} east {}", a.trans(RG + 0.05, at(e).y), a.sky(Vec3::Y, at(e)), a.sky(at(3.0), at(e)), a.sky(vec3(-1.0, 0.05, 0.0).normalize(), at(e))); }
}
