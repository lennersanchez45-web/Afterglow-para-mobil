//! The garage as a place to be in: which car is on show, the camera walking round it, the lights over the bays and the engine being teased.
use crate::look::Camera;
use afterglow_core::garage::*;
use afterglow_core::math::*;
use afterglow_core::meta::{CarSpec, CARS};
use afterglow_core::world::World;
use afterglow_core::{Car, Game};
use glam::{vec3, Mat4, Vec3};

const N: usize = CARS.len();
/// Something standing in the hall: mesh, place, tint, second tint, glow.
type Thing = (&'static str, Mat4, [u8; 4], [u8; 4], f32);

/// Empty the stage and build the hall round it.
pub fn hall(g: &mut Game) -> World {
    g.gates.clear();
    g.traffic.clear();
    g.hazards.bodies.clear();
    g.rival = None;
    g.fade = 0.0;
    afterglow_core::garage::hall()
}

pub struct Garage {
    pub specs: [CarSpec; N],
    /// The car on show, and where the camera is on its way there, in bays.
    pub car: usize,
    at: f32,
    at_v: f32,
    /// Camera round the car: angle from its nose, height angle, distance. First where it is, then where it wants to be.
    now: [f32; 3],
    want: [f32; 3],
    /// Seconds since anybody touched it.
    idle: f32,
    /// How far the light over each bay is up.
    pub lit: [f32; N],
    /// All six stand alike: wheels turned a little, engine off.
    pub parked: Car,
    pub rpm: f32,
    gas: f32,
    foot: f32,
    blip: f32,
    furniture: Vec<Thing>,
}

/// The view a car is met with: from ahead and to one side, a little above the bonnet.
const MEET: [f32; 3] = [0.66, 0.10, 5.6];

impl Garage {
    pub fn new(g: &Game, specs: [CarSpec; N], car: usize) -> Self {
        let mut parked = Car::new(&g.track, g.car.s);
        (parked.speed, parked.delta, parked.up) = (0.0, 0.30, Vec3::Y);
        let car = car.min(N - 1);
        let mut lit = [0.0; N];
        lit[car] = 0.25;
        Garage { specs, car, at: car as f32, at_v: 0.0, now: [MEET[0] + 0.5, 0.16, 6.6], want: MEET, idle: 0.0, lit, parked, rpm: 0.12, gas: 0.0, foot: 0.0, blip: 0.0, furniture: furniture() }
    }
    /// Walk to another car. Both ends of the row are ends.
    pub fn show(&mut self, i: usize) {
        if i >= N || i == self.car { return; }
        self.car = i;
        self.idle = 0.0;
        // Never walk through a car: go round by the nose. From behind, the next car in the menu would be the one on the other side.
        let turn = (self.now[0] / std::f32::consts::TAU).round() * std::f32::consts::TAU;
        let sg = if wrap_angle(self.now[0]) < 0.0 { -1.0 } else { 1.0 };
        self.want = [turn + sg * MEET[0], MEET[1], MEET[2]];
        self.blip = 0.0;
    }
    /// Put the camera somewhere at once: angle, height angle, distance.
    pub fn stand(&mut self, v: [f32; 3]) { (self.now, self.want, self.idle, self.lit) = (v, v, -1e9, std::array::from_fn(|i| (i == self.car) as u8 as f32)); }
    /// For films: stand at bay `at` (fractions lie between two), look from `v`, and burn the lights as told.
    pub fn film(&mut self, at: f32, v: [f32; 3], lit: [f32; N]) {
        (self.at, self.at_v, self.now, self.want, self.idle, self.lit) = (at, 0.0, v, v, -1e9, lit);
        self.car = at.round().clamp(0.0, N as f32 - 1.0) as usize;
    }
    pub fn drag(&mut self, dx: f32, dy: f32) {
        self.want[0] += dx;
        self.want[1] = (self.want[1] + dy).clamp(-0.06, 0.46);
        self.idle = 0.0;
    }
    pub fn zoom(&mut self, k: f32) { self.want[2] = (self.want[2] * k).clamp(3.4, 6.8); self.idle = 0.0; }
    /// Foot on the throttle, 0..1.
    pub fn rev(&mut self, k: f32) { self.foot = k; if k > 0.0 { self.idle = self.idle.min(1.0); } }
    pub fn centre(&self) -> Vec3 { spot(self.at) }
    /// How strongly a lamp in the hall burns.
    pub fn lamp(&self, p: Vec3) -> f32 {
        let i = (spot(0.0).z - p.z) / BAY;
        self.up(i.round().clamp(0.0, N as f32 - 1.0) as usize)
    }
    fn up(&self, i: usize) -> f32 { 0.12 + 0.88 * smooth(0.0, 1.0, self.lit[i]) }
    /// Headlights of the car on show.
    pub fn beam(&self) -> f32 { 0.42 * smooth(0.35, 1.0, self.lit[self.car]) }
    pub fn things(&self) -> impl Iterator<Item = Thing> + '_ {
        let rings = (0..N).map(|i| ("g_halo", Mat4::from_translation(spot(i as f32) + Vec3::Y * RING), [255, 246, 232, 255], [255; 4], 2.6 * self.up(i)));
        self.furniture.iter().copied().chain(rings)
    }

    pub fn tick(&mut self, dt: f32) {
        self.idle += dt;
        // Left alone, the camera strolls round the car.
        self.want[0] += dt * 0.12 * smooth(2.0, 5.0, self.idle);
        let near = |a: &mut f32, b: f32, k: f32| *a = damp(*a, b, k, dt);
        for (i, k) in [(0, 4.2), (1, 4.2), (2, 3.4)] { near(&mut self.now[i], self.want[i], k); }
        // Towards the next bay on a spring, but only once the camera has come round clear of the cars, in front of them.
        let clear = smooth(1.9, 3.1, self.now[0].cos() * self.now[2]);
        let (gap, w) = (self.car as f32 - self.at, 3.6);
        self.at_v += (gap * w * w - self.at_v * 2.0 * w) * dt;
        self.at += self.at_v * dt * clear;
        if clear < 0.5 { self.at_v = damp(self.at_v, 0.0, 6.0, dt); }
        for i in 0..N {
            let on = i == self.car && gap.abs() < 0.55;
            let was = self.lit[i];
            self.lit[i] = (was + dt * if on { 1.5 } else { -1.8 }).clamp(0.0, 1.0);
            // The engine catches as the light comes on.
            if on && was < 0.45 && self.lit[i] >= 0.45 { self.blip = 0.26; }
        }
        // A free engine: quick up, slower down, bouncing off the limiter.
        self.blip = (self.blip - dt).max(0.0);
        let foot = self.foot.max(if self.blip > 0.0 { 0.75 } else { 0.0 });
        self.gas = damp(self.gas, foot, 16.0, dt);
        self.rpm += dt * (self.gas * 2.6 * (1.1 - 0.35 * self.rpm) - 0.95 * (self.rpm - 0.12).max(0.0) * (1.0 - self.gas));
        if self.rpm > 1.02 { self.rpm = 0.985; }
    }

    pub fn frame(&self, cam: &mut Camera, aspect: f32) {
        let [a, e, d] = self.now;
        let p = self.centre();
        let out = vec3(a.cos() * e.cos(), e.sin(), a.sin() * e.cos());
        let mut eye = p + Vec3::Y * 0.72 + out * d;
        eye.x = eye.x.clamp(BACK + 0.9, FRONT - 0.35);
        eye.y = eye.y.clamp(FLOOR + 0.22, FLOOR + RING - 0.35);
        // The name and the paints sit low on the left: the car stands a little up and to the right of the middle.
        let side = vec3(a.sin(), 0.0, -a.cos());
        // On an upright screen the words take the lower half instead.
        let tall = 1.0 - smooth(0.8, 1.15, aspect);
        let shift = (0.36 + 0.22 * (1.0 - smooth(1.3, 1.6, aspect))) * (1.0 - tall);
        let low = 0.16 + 1.25 * tall;
        let fov = 2.0 * (19.5f32.to_radians().tan()).max(21f32.to_radians().tan() / aspect).atan().to_degrees();
        (cam.pos, cam.look, cam.fov, cam.roll) = (eye, p + Vec3::Y * (0.66 - low) - side * shift, fov.min(86.0), 0.0);
    }

    /// The same numbers the road sends to the sound, for a car idling indoors.
    pub fn sound(&self, mut s: [f32; 26]) -> [f32; 26] {
        let on = smooth(0.4, 0.6, self.lit[self.car]);
        (s[0], s[1], s[2], s[3], s[4]) = (2.0, 0.0, self.rpm, 1.0, self.gas);
        for k in [5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 18, 19, 20, 21, 25] { s[k] = 0.0; }
        (s[15], s[17], s[22], s[23], s[24]) = (0.45, 999.0, 1.0, self.specs[self.car].tuning.voice as u8 as f32, 1.0 - 0.8 * on);
        s
    }
}

/// Benches, cabinets, racks and tyres along the back wall. Every bay has its own corner of work.
fn furniture() -> Vec<Thing> {
    use std::f32::consts::{FRAC_PI_2, PI};
    const W: [u8; 4] = [255; 4];
    let mut o: Vec<Thing> = vec![];
    let wall = |z: f32| Mat4::from_translation(vec3(BACK, FLOOR, z));
    for i in 0..=N { o.push(("g_post", wall(-HALF + 1.0 + i as f32 * BAY), W, W, 0.0)); }
    let rims: [[u8; 4]; 3] = [[230, 232, 236, 255], [178, 128, 66, 255], [52, 53, 57, 255]];
    // Standing in a rack the axle runs along the wall; lying down the rim faces up.
    let upright = Mat4::from_rotation_x(FRAC_PI_2);
    let rack = |o: &mut Vec<Thing>, z: f32| {
        o.push(("g_rack", wall(z), W, W, 0.0));
        for (k, y) in [-1.08f32, -0.80, -0.36, -0.08, 0.36, 0.64, 1.02].into_iter().enumerate() {
            o.push(("g_tyre", wall(z) * Mat4::from_translation(vec3(0.31, 0.32 + 0.318, y)) * Mat4::from_rotation_y(0.02 * (k as f32 % 3.0 - 1.0)) * upright, W, W, 0.0));
        }
        for (k, y) in [-1.02f32, -0.72, 0.30, 0.60, 0.98].into_iter().enumerate() {
            o.push((["wheel0", "wheel1", "wheel2"][k % 3], wall(z) * Mat4::from_translation(vec3(0.31, 1.16 + 0.318, y)), W, rims[(k + 1) % 3], 0.0));
        }
    };
    let pile = |o: &mut Vec<Thing>, x: f32, z: f32, n: usize| for k in 0..n {
        let p = Mat4::from_translation(vec3(BACK + x + 0.012 * (k % 2) as f32, FLOOR + 0.13 + 0.258 * k as f32, z + 0.010 * (k % 3) as f32)) * Mat4::from_rotation_y(k as f32 * 1.3);
        if k + 1 == n { o.push(("wheel2", p * Mat4::from_rotation_x(FRAC_PI_2), W, rims[n % 3], 0.0)); } else { o.push(("g_tyre", p, W, W, 0.0)); }
    };
    for i in 0..N {
        let z = spot((N - 1 - i) as f32).z;
        match i % 3 {
            0 => { o.push(("g_bench", wall(z - 0.9), W, W, 1.0)); o.push(("g_chest", wall(z + 1.55), W, W, 0.0)); pile(&mut o, 0.45, z + 2.9, 4); }
            1 => { rack(&mut o, z + 1.2); o.push(("g_jack", wall(z - 1.6) * Mat4::from_translation(vec3(0.9, 0.0, 0.0)) * Mat4::from_rotation_y(0.7), W, W, 0.0)); pile(&mut o, 0.5, z - 2.8, 3); }
            _ => { o.push(("g_chest", wall(z - 2.6), W, W, 0.0)); o.push(("g_bench", wall(z - 0.2), W, W, 1.0)); pile(&mut o, 0.45, z + 1.9, 5); pile(&mut o, 0.48, z + 2.65, 3); }
        }
    }
    for (x, z, a) in [(1.0f32, -HALF + 0.7, 0.3f32), (1.5, -HALF + 0.75, 1.0), (0.9, HALF - 0.8, 0.0)] { o.push(("cone", Mat4::from_translation(vec3(BACK + x, FLOOR, z)) * Mat4::from_rotation_y(a), W, W, 0.25)); }
    let _ = PI;
    o
}

#[cfg(test)]
mod tests {
    use super::*;
    use afterglow_core::track::Region;

    /// The next car in the menu comes in from the right and the one before it from the left, wherever the camera stood.
    #[test]
    fn walks_the_way_the_arrow_points() {
        let g = Game::attract(1, Region::Coast);
        for from in [0.66f32, -0.66, 1.6, -1.6, 2.6, 3.14, 4.0, 6.9, -9.0] {
            for (a, b) in [(2usize, 3usize), (3, 2), (0, 1), (5, 4)] {
                let mut h = Garage::new(&g, CARS, a);
                (h.now[0], h.want[0]) = (from, from);
                h.show(b);
                let (mut cam, mut last) = (Camera::default(), h.centre());
                for _ in 0..600 {
                    h.tick(1.0 / 60.0);
                    h.frame(&mut cam, 1.6);
                    let (step, view) = (h.centre() - last, cam.look - cam.pos);
                    last = h.centre();
                    let right = view.cross(Vec3::Y).normalize().dot(step);
                    if step.length() > 0.02 { assert!(right * (b as f32 - a as f32) > 0.0, "from {from}, car {a} to {b}: moved {right}"); }
                }
                assert!((h.centre() - spot(b as f32)).length() < 0.05, "from {from}: did not reach car {b}");
            }
        }
    }
}
