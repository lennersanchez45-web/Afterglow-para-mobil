//! CPU particles and tyre marks, driven by simulation state and events.
use afterglow_core::car::Car;
use afterglow_core::hazard::Item;
use afterglow_core::math::*;
use afterglow_core::meta::{CarSpec, CARS};
use afterglow_core::*;
use bytemuck::{Pod, Zeroable};
use glam::{vec3, vec4, Vec3, Vec3Swizzles, Vec4};

#[repr(C)]
#[derive(Clone, Copy, Pod, Zeroable)]
pub struct Pt { pub p: Vec4, pub v: Vec4, pub c: Vec4, pub k: Vec4, pub e: Vec4, pub m: Vec4 }
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
#[repr(u8)]
pub enum Kind { Smoke = 0, Flame = 1, Spark = 2, Rain = 3, Glow = 4, Leaf = 5, Water = 6, Drop = 7 }
#[derive(Clone, Copy)]
struct Part { kind: Kind, p: Vec3, v: Vec3, size: f32, grow: f32, life: f32, age: f32, rot: f32, spin: f32, col: Vec3, a: f32, drag: f32, grav: f32, stretch: f32, seed: f32,
    /// Smoke only: which way it is drawn out, where it starts in its decay (0 billow, 1 broken, 2 strands) and how far it gets, how much its
    /// inside turns, and how strongly eddies take hold of it.
    dir: Vec3, stage: f32, span: f32, turn: f32, eddy: f32 }
const PART: Part = Part { kind: Kind::Smoke, p: Vec3::ZERO, v: Vec3::ZERO, size: 0.0, grow: 0.0, life: 1.0, age: 0.0, rot: 0.0, spin: 0.0, col: Vec3::ONE, a: 1.0, drag: 0.0, grav: 0.0, stretch: 0.0, seed: 0.0, dir: Vec3::ZERO, stage: 0.5, span: 1.4, turn: 0.8, eddy: 1.0 };
/// How one tyre is burning right now. Rubber grips and lets go many times a second, so smoke comes in surges with gaps between them.
#[derive(Clone, Copy, Default)]
struct Tyre { burn: f32, run: f32, slow: f32, quick: f32, gust: f32, side: f32, emit: [f32; 3] }

pub const MAX: usize = 3000;
#[derive(Clone)]
pub struct Fx {
    parts: Vec<Part>,
    rng: Rng,
    pub out: Vec<Pt>,
    /// Short-lived lights: (position, colour, radius)
    pub lights: Vec<(Vec3, Vec3, f32)>,
    /// Light from the exhaust, set afresh every frame.
    pub jet: Vec<(Vec3, Vec3, f32)>,
    flame: f32,
    pub fire: Fire,
    /// Tyre marks: a ring of road-hugging quads, each corner as position + across, distance + opacity + seed.
    pub marks: Vec<[[Vec4; 2]; 6]>,
    /// Quads laid or replaced since the renderer last looked.
    pub fresh: Vec<usize>,
    head: usize,
    last: [Option<Laid>; 8],
    /// How far each tyre has worked itself into a proper burn; smoke starts as wisps and only builds with this.
    tyre: [Tyre; 8],
    grid: Vec<f32>,
    bursts: f32,
    burst_t: f32,
    pub quality: f32,
    forced: bool,
}
/// Everything the shaders need to know about the burning gas behind the car.
#[derive(Clone, Default)]
pub struct Fire {
    /// Per tail pipe: mouth and flame length, then direction and brightness.
    pub pipes: [Vec4; 4],
    /// How far the passing air bends the tip; how far the gas has travelled.
    pub bend: Vec4,
    /// Nitro share, orange licks, seed, radius.
    pub look: Vec4,
    pub on: bool,
    /// Unsteady pressure: a slow and a quick wander per pipe, and gulps of extra fuel that flare up and are gone.
    slow: [f32; 2],
    quick: [f32; 2],
    gulp: [f32; 2],
    size: f32,
    gas: f32,
    was: f32,
}
pub const MARKS: usize = 5200;
#[derive(Clone, Copy)]
struct Laid { p: Vec3, side: Vec3, a: f32, s: f32 }
/// Smoke density around the car, for shading clouds by their own thickness.
const GRID: (i32, i32, f32) = (44, 12, 0.75);

/// The design a simulated car belongs to; engine voices are unique per car.
pub fn spec_of(c: &Car) -> &'static CarSpec { CARS.iter().find(|s| s.tuning.voice == c.tuning.voice).unwrap_or(&CARS[0]) }
/// Tail pipe positions; both entries match on single-exit cars.
pub fn exhausts(c: &Car, p: Vec3, yaw: f32) -> [Vec3; 2] {
    let f = vec3(yaw.cos(), 0.0, yaw.sin());
    let r = vec3(-f.z, 0.0, f.x);
    let (x, z, pair) = spec_of(c).exhaust;
    let q = glam::Quat::from_rotation_arc(Vec3::Y, c.up);
    let at = |z: f32| p + q * (r * z - f * (x + 0.03) + Vec3::Y * (spec_of(c).pipe + c.heave));
    [at(z), at(if pair { -z } else { z })]
}
impl Default for Fx {
    fn default() -> Self { Fx { parts: Vec::with_capacity(MAX), rng: Rng::new(77), out: vec![], lights: vec![], jet: vec![], flame: 0.0, fire: Fire::default(), marks: Vec::with_capacity(MARKS), fresh: vec![], head: 0, last: [None; 8], tyre: [Tyre::default(); 8], grid: vec![0.0; (GRID.0 * GRID.0 * GRID.1) as usize], bursts: 0.0, burst_t: 0.0, forced: false, quality: 1.0 } }
}
impl Fx {
    /// Stress test: every tyre at full burn, whatever the car is doing.
    pub fn stoke(&mut self) { self.forced = true; }
    fn r3(&mut self) -> Vec3 { vec3(self.rng.range(-1.0, 1.0), self.rng.range(-1.0, 1.0), self.rng.range(-1.0, 1.0)) }
    fn push(&mut self, p: Part) { if self.parts.len() < MAX { self.parts.push(p); } }
    /// Every tyre mark has to be sent to the renderer again.
    pub fn relay(&mut self) { self.fresh = (0..self.marks.len()).collect(); }
    /// For photos: leave the flames out of the picture, and with `smoke` off everything the tyres throw up as well.
    pub fn hide(&mut self, smoke: bool) {
        let gone = |k: f32| k == Kind::Flame as u8 as f32 || k == Kind::Spark as u8 as f32 || !smoke && [Kind::Smoke, Kind::Water, Kind::Drop].iter().any(|x| k == *x as u8 as f32);
        self.out.retain(|p| !gone(p.k.x));
        self.fire.on = false;
        self.jet.clear();
    }
    pub fn clear(&mut self) { self.parts.clear(); self.marks.clear(); self.fresh.clear(); self.head = 0; self.last = [None; 8]; self.tyre = [Tyre::default(); 8]; self.bursts = 0.0; }

    pub fn event(&mut self, e: &Event, g: &Game) {
        let (p, yaw) = g.pose();
        let f = vec3(yaw.cos(), 0.0, yaw.sin());
        let vel = vec3(g.car.vdir.cos(), 0.0, g.car.vdir.sin()) * g.car.speed;
        match *e {
            Event::Backfire(k) => self.flame = self.flame.max(0.06 + 0.13 * k),
            Event::Crash(h) => {
                let q = g.track.at(g.car.s);
                let c = p + q.right() * g.car.lat.signum() * 0.9 + Vec3::Y * 0.5;
                for _ in 0..(50.0 + 60.0 * h) as i32 { let r = self.r3(); let sp = self.rng.range(3.0, 13.0); { let q = Part { kind: Kind::Spark, p: c, v: vel * 0.55 + r * sp + Vec3::Y * 3.5, size: 0.014, grow: 0.0, life: self.rng.f() * 0.6 + 0.25, age: 0.0, rot: 0.0, spin: 0.0, col: vec3(9.0, 4.4, 1.4), a: 1.0, drag: 0.8, grav: 13.0, stretch: 0.022, seed: 0.0, ..PART }.fix(&mut self.rng); self.push(q) }; }
                for _ in 0..14 { let r = self.r3(); let s = self.rng.f(); { let q = Part { kind: Kind::Smoke, p: c + r * 0.4, v: vel * 0.3 + r * 2.0 + Vec3::Y, size: 0.5, grow: 2.2, life: 1.1, age: 0.0, rot: s * 6.0, spin: r.x, col: Vec3::splat(0.55), a: 0.5, drag: 2.0, grav: -0.3, stretch: 0.0, seed: s, ..PART }; self.push(q) }; }
            }
            Event::Scrape(k) => {
                let q = g.track.at(g.car.s);
                let side = g.car.lat.signum();
                // Where the body really touches: whichever corner reaches furthest out.
                let r = q.right() * side;
                let (fr, rt) = (f.dot(r), Vec3::new(-f.z, 0.0, f.x).dot(r));
                let c = p + f * 2.1 * (fr * 6.0).clamp(-1.0, 1.0) * if fr.abs() < 0.12 { self.rng.range(-0.9, 0.9) } else { 1.0 } + Vec3::new(-f.z, 0.0, f.x) * 0.95 * rt.signum() + Vec3::Y * 0.45;
                for _ in 0..2 + (k * 4.0) as i32 { let r = self.r3(); { let q = Part { kind: Kind::Spark, p: c, v: vel * 0.7 + r * 3.0 - q.right() * side * 2.5 + Vec3::Y * 1.5, size: 0.011, grow: 0.0, life: 0.18 + 0.3 * self.rng.f(), age: 0.0, rot: 0.0, spin: 0.0, col: vec3(8.0, 3.8, 1.1), a: 1.0, drag: 0.6, grav: 12.0, stretch: 0.02, seed: 0.0, ..PART }.fix(&mut self.rng); self.push(q) }; }
            }
            Event::Contact { p: c, hard } => {
                for _ in 0..4 + (hard * 60.0) as i32 { let r = self.r3(); { let q = Part { kind: Kind::Spark, p: c + r * 0.12, v: vel * 0.55 + r * (2.5 + 8.0 * hard) + Vec3::Y * 1.8, size: 0.012, grow: 0.0, life: 0.2 + 0.4 * self.rng.f(), age: 0.0, rot: 0.0, spin: 0.0, col: vec3(8.0, 3.8, 1.1), a: 1.0, drag: 0.8, grav: 12.0, stretch: 0.03, seed: 0.0, ..PART }.fix(&mut self.rng); self.push(q) }; }
            }
            Event::Clip { .. } => if let Some(q) = g.gates.iter().find(|q| q.state == 1 && q.glow < 0.05) {
                let q = q.p;
                for _ in 0..36 { let r = self.r3(); { let q = Part { kind: Kind::Spark, p: q + Vec3::Y * 1.0, v: vel * 0.25 + r * 7.0, size: 0.016, grow: 0.0, life: 0.55, age: 0.0, rot: 0.0, spin: 0.0, col: vec3(7.0, 4.4, 1.7), a: 1.0, drag: 2.2, grav: 3.0, stretch: 0.03, seed: 0.0, ..PART }.fix(&mut self.rng); self.push(q) }; }
                self.lights.push((q + Vec3::Y, vec3(17.0, 11.0, 4.6), 11.0));
            },
            Event::Splash { p: at } => self.splash(at + Vec3::Y * 0.1, vel, 1.0),
            Event::Knock { p: at, .. } => for _ in 0..5 { let (u, s) = (self.r3(), self.rng.f()); { let q = Part { kind: Kind::Smoke, p: at + Vec3::Y * 0.2 + u * 0.2, v: vel * 0.35 + u * 1.5, size: 0.18, grow: 1.2, life: 0.6, age: 0.0, rot: s * 6.28, spin: u.x * 2.0, col: Vec3::splat(0.6), a: 0.22, drag: 2.0, grav: 0.0, stretch: 0.0, seed: s, ..PART }; self.push(q) }; },
            Event::Smash { item, p: at } => match item {
                // The ballast water bursts out of it.
                Item::BarrierRed | Item::BarrierWhite => self.splash(at + Vec3::Y * 0.3, vel * 0.6, 0.22),
                Item::Rock => for _ in 0..26 { let (u, s) = (self.r3(), self.rng.f()); { let q = Part { kind: Kind::Smoke, p: at + Vec3::Y * 0.4 + u * 0.5, v: vel * 0.3 + u * 3.0 + Vec3::Y, size: 0.3, grow: 2.0, life: 1.0 + s * 0.6, age: 0.0, rot: s * 6.28, spin: u.x * 2.0, col: vec3(0.52, 0.46, 0.38), a: 0.45, drag: 2.0, grav: 0.2, stretch: 0.0, seed: s, ..PART }; self.push(q) }; },
                _ => {}
            },
            Event::Fireworks => { self.bursts = 14.0; self.burst_t = 0.0; }
            _ => {}
        }
    }

    fn water(&mut self, kind: Kind, p: Vec3, v: Vec3, size: f32, life: f32, a: f32) {
        let s = self.rng.f();
        let q = match kind {
            // Mist: fine enough to hang in the air and be carried along.
            Kind::Smoke => Part { kind, p, v, size, grow: 2.1, life, age: 0.0, rot: s * 6.28, spin: s * 1.6 - 0.8, col: vec3(0.86, 0.91, 0.97), a, drag: 1.7, grav: -0.05, stretch: 0.0, seed: s, ..PART },
            Kind::Drop => Part { kind, p, v, size, grow: 1.0, life, age: 0.0, rot: 0.0, spin: 0.0, col: Vec3::ONE, a, drag: 0.35, grav: 9.8, stretch: 0.010, seed: s, ..PART },
            _ => Part { kind, p, v, size, grow: 1.7, life, age: 0.0, rot: s * 6.28, spin: 0.0, col: Vec3::ONE, a, drag: 0.8, grav: 8.5, stretch: 0.045, seed: s, ..PART },
        };
        self.push(q);
    }

    /// Backfires and nitro. Both are the same unsteady gas; nitro burns longer, hotter and bluer.
    fn burning(&mut self, g: &Game, p: Vec3, f: Vec3, vel: Vec3, dt: f32) {
        let pop = (self.flame * 9.0).clamp(0.0, 1.0);
        self.flame = (self.flame - dt).max(0.0);
        let nitro = smooth(0.02, 0.5, g.car.burn);
        let k = pop.max(nitro);
        let (e, yaw) = (g.pose(), g.pose().1);
        debug_assert!((e.0 - p).length() < 1.0);
        let mouth = exhausts(&g.car, p, yaw);
        let two = (mouth[0] - mouth[1]).length() > 0.05;
        let q = &mut self.fire;
        q.on = k > 0.02;
        if !q.on { q.pipes = [Vec4::ZERO; 4]; q.was = 0.0; return; }
        // Lighting up: the fuel that gathered in the pipe goes off at once.
        if q.was == 0.0 { q.gulp = [1.0; 2]; q.size = self.rng.f(); q.look.z = self.rng.f(); q.gas = 0.0; }
        q.was = k;
        q.gas += dt * (5.5 + 4.0 * nitro);
        let air = (-vel).normalize_or_zero();
        q.bend = ((air + f) * 0.62 * smooth(4.0, 22.0, vel.length()) + Vec3::Y * 0.05).extend(q.gas);
        let mut warm = 0.0;
        for i in 0..2 {
            q.slow[i] += (self.rng.range(-1.0, 1.0) * 3.2 - q.slow[i]) * (dt * 5.0).min(1.0);
            q.quick[i] += (self.rng.range(-1.0, 1.0) * 1.7 - q.quick[i]) * (dt * 26.0).min(1.0);
            q.gulp[i] *= (-dt * 11.0).exp();
            if self.rng.chance(dt * 5.0 * nitro) { q.gulp[i] = self.rng.range(0.5, 1.0); }
            let (a, b, u) = (q.slow[i].clamp(-1.0, 1.0), q.quick[i].clamp(-1.0, 1.0), q.gulp[i]);
            let len = lerp((0.34 + 0.42 * q.size + 0.10 * b) * (0.45 + 0.55 * pop), (0.82 + 0.24 * a + 0.16 * b + 0.50 * u) * (0.30 + 0.70 * nitro), nitro).max(0.12);
            let glow = lerp(pop * (0.95 + 0.25 * b), nitro * (0.80 + 0.16 * a + 0.20 * b + 0.45 * u), nitro).max(0.0);
            warm = f32::max(warm, u);
            // The jet itself wavers a little; it is not bolted to the car.
            let r = vec3(-f.z, 0.0, f.x);
            let d = (-f + r * 0.05 * b + Vec3::Y * (0.03 + 0.04 * a)).normalize();
            let live = i == 0 || two;
            q.pipes[i * 2] = mouth[i].extend(if live { len } else { 0.0 });
            q.pipes[i * 2 + 1] = d.extend(if live { glow } else { 0.0 });
        }
        q.look = vec4(nitro, 0.10 + 0.16 * q.slow[0].clamp(-1.0, 1.0) + 0.55 * warm, q.look.z, 0.066 * (1.0 + 0.35 * warm));
        q.bend = (q.bend.truncate() * q.pipes[0].w).extend(q.gas);
        // The light it throws comes from the flame itself and rises and falls with it.
        let tint = vec3(9.5, 4.2, 1.1).lerp(vec3(2.6, 3.2, 6.0).lerp(vec3(7.0, 4.0, 2.4), q.look.y.clamp(0.0, 1.0)), nitro);
        for i in 0..if two { 2 } else { 1 } {
            let (a, d) = (q.pipes[i * 2], q.pipes[i * 2 + 1]);
            self.jet.push((a.truncate() + d.truncate() * a.w * 0.5 + q.bend.truncate() * 0.25, tint * d.w * (0.35 + 0.65 * a.w) * if two { 0.6 } else { 1.0 }, 8.0));
            self.out.push(Pt { e: Vec4::ZERO, m: Vec4::ZERO, p: (a.truncate() + d.truncate() * a.w * 0.5).extend(0.5), v: Vec4::ZERO, c: Vec4::ONE, k: vec4(Kind::Flame as u8 as f32, i as f32, 0.0, 0.0) });
        }
        // Burning droplets and soot torn off by the bigger gulps.
        if self.rng.chance(dt * (14.0 * pop + 26.0 * warm * nitro)) {
            let (u, e) = (self.r3(), mouth[0]);
            let s = 0.6 + 0.4 * self.rng.f();
            self.push(Part { kind: Kind::Spark, p: e, v: vel * 0.75 - f * 6.0 * s + u * 1.6, size: 0.006, grow: 0.0, life: 0.25 * s, age: 0.0, rot: 0.0, spin: 0.0, col: vec3(7.0, 3.0, 0.8), a: 1.0, drag: 1.0, grav: 5.0, stretch: 0.003, seed: 0.0, ..PART });
        }
    }

    /// Driving through standing water: a curtain rises on both sides, tears into drops and leaves a mist behind.
    fn splash(&mut self, at: Vec3, vel: Vec3, k: f32) {
        let r = vec3(-vel.z, 0.0, vel.x).normalize_or_zero();
        let f = vel.normalize_or_zero();
        let n = |x: f32| (x * k * self.quality).ceil() as i32;
        let (sheets, drops, mist) = (n(34.0), n(64.0), n(16.0));
        for i in 0..sheets + drops + mist {
            let (u, s) = (self.r3(), self.rng.f());
            let sd = if i % 2 == 0 { 1.0 } else { -1.0 };
            let p = at + r * sd * (0.75 + 0.2 * s) + f * u.x * 1.5 * k.max(0.4);
            if i < sheets {
                // The curtain leans out and is highest a little behind the wheel.
                let v = vel * self.rng.range(0.40, 0.72) + r * sd * self.rng.range(2.4, 6.2) + Vec3::Y * self.rng.range(1.8, 5.4) + u * 0.4;
                let life = 0.50 + 0.35 * s;
                self.water(Kind::Water, p, v, 0.20 + 0.26 * s, life, 1.0);
            } else if i < sheets + drops {
                let v = vel * self.rng.range(0.30, 0.90) + r * sd * self.rng.range(1.5, 9.0) + Vec3::Y * self.rng.range(1.8, 7.6) + u * 1.2;
                let life = 0.7 + 0.5 * s;
                self.water(Kind::Drop, p, v, 0.16 + 0.26 * s, life, 0.95);
            } else {
                let v = vel * 0.45 + r * sd * (1.0 + 2.6 * s) + Vec3::Y * (0.8 + 1.6 * s);
                let life = 1.0 + 0.8 * s;
                self.water(Kind::Smoke, p + Vec3::Y * 0.2, v, 0.34, life, 0.26);
            }
        }
    }

    /// A wheel in standing water throws it out sideways as a sheet for as long as it is in there: `k` is how deep it runs.
    fn wash(&mut self, at: Vec3, vel: Vec3, side: Vec3, k: f32, dt: f32) {
        let v = vel.length();
        let e = smooth(3.0, 32.0, v) * (0.45 + 0.55 * smooth(0.0, 0.35, k));
        let rate = e * self.quality * dt;
        let f = vel.normalize_or_zero();
        let out = vec3(-f.z, 0.0, f.x) * if vec3(-f.z, 0.0, f.x).dot(side) < 0.0 { -1.0 } else { 1.0 };
        let r = |g: &mut Rng, n: f32| n as i32 + g.chance(n.fract()) as i32;
        for _ in 0..r(&mut self.rng, rate * 100.0) {
            let (u, s, b, j) = (self.r3(), self.rng.f(), self.rng.f(), self.rng.f());
            // Most of it goes out flat and fast; some climbs in front of the tyre and folds over.
            let w = vel * self.rng.range(0.34, 0.62) + out * (1.2 + 6.4 * s) * (0.4 + 0.6 * e) + Vec3::Y * (0.8 + 4.2 * b * (1.0 - 0.45 * s)) * (0.35 + 0.65 * e) + u * 0.35;
            self.water(Kind::Water, at + out * 0.10 + u * 0.10 - vel * dt * j, w, 0.11 + 0.24 * b * e, 0.30 + 0.34 * b, 0.40 + 0.34 * u.y.abs());
        }
        for _ in 0..r(&mut self.rng, rate * 190.0) {
            let (u, s) = (self.r3(), self.rng.f());
            let w = vel * self.rng.range(0.26, 0.78) + out * self.rng.range(0.6, 8.2) * e + Vec3::Y * self.rng.range(0.9, 6.0) * (0.35 + 0.65 * e) + u * 1.0;
            self.water(Kind::Drop, at + u * 0.12 - vel * dt * s, w, 0.12 + 0.22 * s, 0.45 + 0.40 * s, 0.95);
        }
        for _ in 0..r(&mut self.rng, rate * 12.0) {
            let (u, s) = (self.r3(), self.rng.f());
            self.water(Kind::Smoke, at + Vec3::Y * 0.15 + u * 0.1, vel * 0.45 + out * (0.8 + 2.4 * s) + Vec3::Y * (0.6 + 1.3 * s), 0.24, 0.6 + 0.6 * s, 0.14);
        }
    }

    /// Tyres on a wet road: a film peels off the tread, breaks into drops, and the finest of it hangs as a rolling mist.
    fn spray(&mut self, at: Vec3, vel: Vec3, side: Vec3, wet: f32, dt: f32) {
        let v = vel.length();
        let k = smooth(8.0, 34.0, v);
        let rate = wet * k * self.quality * dt;
        let r = |g: &mut Rng, n: f32| n as i32 + g.chance(n.fract()) as i32;
        for _ in 0..r(&mut self.rng, rate * 14.0) {
            let (u, s) = (self.r3(), self.rng.f());
            let v = vel * self.rng.range(0.42, 0.66) + side * self.rng.range(0.4, 2.4) + Vec3::Y * self.rng.range(0.7, 2.6) + u * 0.4;
            self.water(Kind::Water, at + u * 0.08 - vel * dt * s, v, 0.09 + 0.12 * s * s, 0.22 + 0.20 * s, 0.26 + 0.20 * u.y.abs());
        }
        for _ in 0..r(&mut self.rng, rate * 34.0) {
            let (u, s) = (self.r3(), self.rng.f());
            let v = vel * self.rng.range(0.30, 0.74) + side * self.rng.range(0.0, 2.8) + Vec3::Y * self.rng.range(0.9, 4.0) + u * 0.8;
            self.water(Kind::Drop, at + u * 0.10 - vel * dt * s, v, 0.12 + 0.18 * s, 0.40 + 0.30 * s, 0.9);
        }
        for _ in 0..r(&mut self.rng, rate * 40.0) {
            let (u, s) = (self.r3(), self.rng.f());
            let v = vel * self.rng.range(0.50, 0.70) + side * u.x.abs() * 1.4 + Vec3::Y * (0.5 + 1.1 * s) + u * 0.5;
            // Fine spray is uneven too: dense where it leaves the tread, torn to strands a moment later.
            let q = Part { p: at + u * 0.14 - vel * dt * s, v, size: 0.10 + 0.20 * s * s, grow: 1.3 + 1.6 * u.y.abs(), life: 0.45 + 1.1 * s, rot: s * 6.28, spin: u.z, col: vec3(0.86, 0.91, 0.97), a: (0.12 + 0.20 * k) * (0.5 + u.z.abs()), drag: 1.7, grav: -0.05, stretch: 1.0 + 1.8 * u.x.abs(), seed: self.rng.f(), dir: (v - vel).normalize_or(Vec3::Y), stage: 0.7 + 0.6 * s, span: 1.0, turn: u.x, eddy: 0.7, ..PART };
            self.push(q);
        }
    }

    /// Smoke and rubber from all four tyres, each by its own slip, load and heat.
    fn tyres(&mut self, c: &Car, p: Vec3, yaw: f32, dt: f32, slot: usize, tint: Vec3, combo: f32, wet: f32) {
        let f = vec3(yaw.cos(), 0.0, yaw.sin());
        let r = vec3(-f.z, 0.0, f.x);
        let vel = vec3(c.vdir.cos(), 0.0, c.vdir.sin()) * c.speed;
        let ax = spec_of(c).axles;
        for k in 0..4usize {
            let (rear, sd) = (k < 2, if k % 2 == 0 { -1.0f32 } else { 1.0 });
            let contact = p + f * if rear { ax[1] } else { ax[0] } + r * sd * (if rear { ax[3] } else { ax[2] } - 0.125);
            let contact = contact - Vec3::Y * ((contact - p).dot(c.up) / c.up.y);
            // The body leans on the outside tyres: they smoke harder and paint darker.
            let load = 1.0 - 0.38 * sd * c.slip.signum() * smooth(0.05, 0.4, c.slip.abs());
            let slide = if rear { c.slide } else { c.front_slide * 0.55 };
            let i = slot * 4 + k;
            let (slide, wet) = if self.forced { (15.0, 0.0) } else { (slide, wet) };
            let work = smooth(2.5, 15.0, slide) * load * lerp(0.35, 1.0, c.heat) * lerp(0.5, 1.0, smooth(0.7, 1.0, c.surface)) * (1.0 - 0.75 * wet);
            // A tyre takes a moment to light up and a moment to cool: that is what makes smoke grow through a long drift.
            let mut y = self.tyre[i];
            y.burn += (work - y.burn) * (1.0 - (-dt * if work > y.burn { 0.95 } else { 2.2 }).exp());
            let burn = y.burn.clamp(0.0, 1.3);
            y.run = if work > 0.05 { y.run + dt } else { (y.run - dt * 3.0).max(0.0) };
            y.slow += (self.rng.range(-1.0, 1.0) * 3.0 - y.slow) * (dt * 2.6).min(1.0);
            y.quick += (self.rng.range(-1.0, 1.0) * 1.8 - y.quick) * (dt * 14.0).min(1.0);
            y.gust *= (-dt * 3.4).exp();
            // A sudden bite now and then, and always when the car is thrown across to the other side.
            let lean = c.slip.signum();
            if (lean != y.side && work > 0.1) || self.rng.chance(dt * 1.3 * burn) { y.gust = self.rng.range(0.6, 1.2); }
            y.side = lean;
            let surge = (0.72 + 0.34 * y.slow.clamp(-1.0, 1.0) + 0.22 * y.quick.clamp(-1.0, 1.0) + 0.75 * y.gust).clamp(0.12, 1.7);
            let thick = smooth(0.10, 0.95, burn);
            let on = smooth(0.02, 0.2, work);
            let long = smooth(0.8, 3.2, y.run);
            // Three things leave a burning tyre: streaks torn off the tread, billows that roll up out of them, and a thin haze that stays.
            let rate = [on * (26.0 + 30.0 * surge) * (1.0 - 0.45 * long), thick * on * 70.0 * surge, thick * (0.25 + 0.75 * long) * 12.0];
            let slip_v = (f * c.spin - vel) * -1.0;
            for sort in 0..3 {
                y.emit[sort] += rate[sort] * self.quality * dt;
                let n = y.emit[sort] as i32;
                y.emit[sort] -= n as f32;
                for j in 0..n {
                    let (u, s, w) = (self.r3(), self.rng.f(), self.rng.f());
                    let back = (j as f32 + self.rng.f()) / n as f32;
                    let at = contact - vel * dt * back;
                    let out = r * sd * (0.3 + 0.7 * w);
                    let seed = self.rng.f();
                    let q = match sort {
                        0 => {
                            // Low, quick and thin: it still has the speed of the tread.
                            let v = vel * self.rng.range(0.30, 0.66) + slip_v * self.rng.range(0.04, 0.22) + out * 1.3 + vec3(u.x * 0.6, 0.25 + 0.9 * s, u.z * 0.6);
                            Part { p: at + u * 0.05 + Vec3::Y * 0.06, v, size: 0.07 + 0.10 * s * s, grow: 0.55 + 0.9 * w, life: 0.32 + 0.55 * s, rot: seed * 6.28, spin: u.y * 0.8, col: vec3(0.84, 0.87, 0.92), a: (0.20 + 0.24 * w) * (0.7 + 0.3 * surge), drag: 1.9, grav: -0.1, stretch: 2.2 + 3.4 * w, seed, dir: (v - vel).normalize_or(-f), stage: 0.8 + 0.5 * s, span: 0.9, turn: u.x * 0.3, eddy: 0.5, ..PART }
                        }
                        1 => {
                            // Many small rolls and a few big ones. Some are whipped away at once, some are caught behind the car and climb.
                            let big = s * s * s * lerp(0.55, 1.0, long);
                            let caught = w * w;
                            let v = vel * lerp(0.26, 0.74, caught) + slip_v * 0.08 + out * (0.7 + 2.0 * thick * s) + vec3(u.x * 1.1, 0.3 + (0.6 + 1.3 * thick) * self.rng.f() + 0.9 * y.gust, u.z * 1.1);
                            Part { p: at + u * 0.12 + Vec3::Y * (0.10 + 0.22 * big), v, size: 0.12 + 0.10 * w + 0.34 * big, grow: 0.8 + 0.9 * self.rng.f() + 2.3 * big + 0.6 * thick, life: 0.55 + 0.7 * self.rng.f() + (0.5 + 2.9 * big) * thick, rot: seed * 6.28, spin: u.y * lerp(1.5, 0.4, big), col: lerp3(lerp3(vec3(0.86, 0.88, 0.92), vec3(0.93, 0.91, 0.88), long), tint, 0.02 + 0.10 * combo), a: lerp(0.26, 0.78, thick * w.max(0.35)) * lerp(0.55, 1.15, surge / 1.7) * (1.0 - 0.38 * big), drag: 1.0 + 0.5 * self.rng.f(), grav: -0.15 - 0.45 * thick, stretch: 0.15 + 0.95 * u.z.abs(), seed, dir: ((v - vel).normalize_or(-f) + u * 0.5).normalize_or(Vec3::Y), stage: 0.55 * self.rng.f(), span: 1.1 + 0.8 * self.rng.f(), turn: u.x.signum() * (0.5 + 1.5 * self.rng.f()), eddy: 0.8 + 0.6 * w, ..PART }
                        }
                        _ => {
                            let v = vel * self.rng.range(0.20, 0.50) + out * 1.6 + vec3(u.x * 1.4, 0.8 + 1.0 * s, u.z * 1.4);
                            Part { p: at + u * 0.4 + Vec3::Y * 0.5, v, size: 0.45 + 0.45 * s, grow: 1.5 + 1.2 * w, life: 2.4 + 2.8 * s, rot: seed * 6.28, spin: u.y * 0.25, col: vec3(0.90, 0.90, 0.91), a: 0.13 + 0.10 * w, drag: 0.8, grav: -0.35, stretch: 0.3 + 0.7 * w, seed, dir: vec3(u.x, 0.25 * u.y, u.z).normalize_or(Vec3::X), stage: 0.9 + 0.4 * s, span: 0.8, turn: u.x * 0.8, eddy: 0.7, ..PART }
                        }
                    };
                    self.push(q);
                }
            }
            self.tyre[i] = y;
            // --- rubber on the road ---
            let a = (smooth(2.6, 14.0, slide) * load * lerp(0.75, 1.0, c.heat) * (1.0 - 0.78 * wet)).clamp(0.0, 1.0);
            let at = contact + Vec3::Y * 0.006;
            if a < 0.05 { self.last[i] = None; continue; }
            // The stripe lies along the path of travel; a tyre dragged sideways smears a wider one.
            let d = vel.normalize_or(f);
            let skew = d.dot(r).abs();
            let side = vec3(-d.z, 0.0, d.x) * (0.108 * (1.0 - skew * skew).max(0.0).sqrt() + 0.125 * skew);
            let Some(l) = self.last[i] else { self.last[i] = Some(Laid { p: at, side, a: 0.0, s: self.rng.f() * 40.0 }); continue };
            let step = (at - l.p).length();
            if step > 4.0 { self.last[i] = None; continue; }
            if step < 0.42 { continue; }
            let now = Laid { p: at, side, a: lerp(l.a, a, 0.6), s: l.s + step };
            let seed = i as f32 * 0.137;
            let v = |q: &Laid, x: f32| [(q.p + q.side * x).extend(x), vec4(q.s, q.a, seed, 0.0)];
            let quad = [v(&l, -1.0), v(&l, 1.0), v(&now, -1.0), v(&now, -1.0), v(&l, 1.0), v(&now, 1.0)];
            if self.marks.len() < MARKS { self.fresh.push(self.marks.len()); self.marks.push(quad); } else { self.marks[self.head] = quad; self.fresh.push(self.head); self.head = (self.head + 1) % MARKS; }
            self.last[i] = Some(now);
        }
    }

    /// How much sun and sky reach every puff through the rest of the cloud: marched through a coarse density grid.
    fn shade(&mut self, centre: Vec3, light: Vec3) -> Vec<(f32, f32, f32)> {
        let (n, h, c) = GRID;
        let o = centre - vec3(n as f32 * c * 0.5, 1.2, n as f32 * c * 0.5);
        self.grid.fill(0.0);
        let cell = |p: Vec3| { let q = (p - o) / c; let (x, y, z) = (q.x.floor() as i32, q.y.floor() as i32, q.z.floor() as i32); (x >= 0 && y >= 0 && z >= 0 && x < n && y < h && z < n).then(|| ((y * n + z) * n + x) as usize) };
        for a in self.parts.iter().filter(|a| a.kind == Kind::Smoke) {
            let t = a.age / a.life;
            let m = a.a * (1.0 - t) * a.size * a.size * 1.5;
            // Spread each puff over the cells it covers, coarsely.
            let k = if a.size > c { 6 } else { 1 };
            for j in 0..k { let d = if k == 1 { Vec3::ZERO } else { [Vec3::X, -Vec3::X, Vec3::Y, -Vec3::Y, Vec3::Z, -Vec3::Z][j] * a.size * 0.5 }; if let Some(i) = cell(a.p + d) { self.grid[i] += m / k as f32 / (c * c * c); } }
        }
        let grid = &self.grid;
        let march = |p: Vec3, d: Vec3, steps: i32| { let mut s = 0.0; for i in 1..=steps { match cell(p + d * c * i as f32) { Some(i) => s += grid[i], None => break } } s * c };
        self.parts.iter().map(|a| if a.kind == Kind::Smoke {
            let s = march(a.p, light, 7);
            let u = march(a.p, Vec3::Y, 5);
            let here = cell(a.p).map_or(0.0, |i| grid[i]);
            (0.72 * (-1.5 * s).exp() + 0.28 * (-0.35 * s).exp(), 0.35 + 0.65 * (-0.9 * u).exp(), (here * 0.8).min(1.0))
        } else { (1.0, 1.0, 0.0) }).collect()
    }

    pub fn update(&mut self, g: &Game, cam: Vec3, time: f32, dt: f32, look: &crate::look::Look) { self.update_(g, cam, time, dt, look, 8.0); }
    /// `clear`: rain closer than about this is left out, or a long lens would turn it into bars.
    pub fn update_(&mut self, g: &Game, cam: Vec3, time: f32, dt: f32, look: &crate::look::Look, clear: f32) {
        let (rain, night, wet) = (look.rain, look.night, look.wet);
        self.jet.clear();
        self.lights.retain_mut(|l| { l.1 *= (-6.0 * dt).exp(); l.1.x + l.1.z > 0.3 });
        let (p, yaw) = g.pose();
        let vel = vec3(g.car.vdir.cos(), 0.0, g.car.vdir.sin()) * g.car.speed;
        let f = vec3(yaw.cos(), 0.0, yaw.sin());
        let combo = ((g.mult - 3.0) / 9.0).clamp(0.0, 1.0);
        let tint = lerp3(vec3(1.0, 0.72, 0.42), vec3(1.0, 0.35, 0.70), ((g.mult - 8.0) / 8.0).clamp(0.0, 1.0));
        self.tyres(&g.car, p, yaw, dt, 0, tint, combo, wet);
        if let Some(r) = &g.rival { if (r.car.pos - p).length() < 90.0 { self.tyres(&r.car, r.car.pos, r.car.yaw, dt, 1, Vec3::splat(0.86), 0.0, wet); } }

        // --- water off the road ---
        if wet > 0.30 && !g.track.at(g.car.s).tunnel {
            let fill = look.pools;
            let pool = |w: Vec3, hint: f32| { let (s, l) = g.track.project(w.x, w.z, hint); puddle::depth(l, s, g.track.at(s).hw, fill) };
            let mut wheels = |c: &Car, p: Vec3, yaw: f32, k: f32| {
                let f = vec3(yaw.cos(), 0.0, yaw.sin());
                let r = vec3(-f.z, 0.0, f.x);
                let v = vec3(c.vdir.cos(), 0.0, c.vdir.sin()) * c.speed;
                let ax = spec_of(c).axles;
                for sd in [-1.0, 1.0] { self.spray(p + f * ax[1] + r * sd * ax[3] + Vec3::Y * 0.12, v, r * sd, wet * k, dt); self.spray(p + f * ax[0] + r * sd * ax[2] + Vec3::Y * 0.12, v, r * sd, wet * k * 0.45, dt); }
                for (ax, half) in [(ax[1], ax[3]), (ax[0], ax[2])] { for sd in [-1.0, 1.0] { let w = p + f * ax + r * sd * half; let d = pool(w, c.s + ax); if d > 0.0 { self.wash(w + Vec3::Y * 0.05, v, r * sd, d, dt); } } }
            };
            wheels(&g.car, p, yaw, 1.0);
            if let Some(r) = &g.rival { if (r.car.pos - p).length() < 90.0 { wheels(&r.car, r.car.pos, r.car.yaw, 1.2); } }
            for t in g.traffic.iter().filter(|t| (t.p - p).length() < 110.0) {
                let f = vec3(t.yaw.cos(), 0.0, t.yaw.sin());
                let r = vec3(-f.z, 0.0, f.x);
                for sd in [-1.0, 1.0] { self.spray(t.p - f * 1.45 + r * sd * if t.kind == 2 { 1.05 } else { 0.8 } + Vec3::Y * 0.15, f * t.speed.abs(), r * sd, wet * 2.0, dt); }
                for x in [-1.35, 1.35] { for sd in [-1.0, 1.0] { let w = t.p + f * x + r * sd * 0.8; let d = pool(w, t.s); if d > 0.0 { self.wash(w + Vec3::Y * 0.05, f * t.speed.abs(), r * sd, d, dt * 0.7); } } }
            }
        }
        // --- a broken-down car steams ---
        for b in g.hazards.bodies.iter().filter(|b| b.item == Item::Wreck && (b.p - p).length() < 160.0) {
            if self.rng.chance(dt * 16.0 * self.quality) {
                let (u, s) = (self.r3(), self.rng.f());
                { let q = Part { kind: Kind::Smoke, p: b.p + vec3(b.yaw.cos(), 0.0, b.yaw.sin()) * 1.4 + Vec3::Y * 0.95 + u * 0.15, v: vec3(0.5 + u.x * 0.2, 0.9, 0.3 + u.z * 0.2), size: 0.13, grow: 0.42, life: 1.5, age: 0.0, rot: s * 6.28, spin: u.x * 2.0, col: Vec3::splat(0.80), a: 0.22, drag: 0.6, grav: -0.05, stretch: 0.0, seed: s, ..PART }; self.push(q) };
            }
        }

        self.out.clear();
        self.burning(g, p, f, vel, dt);
        // --- drifting maple leaves, kicked up behind the car ---
        let q = g.track.at(g.car.s);
        if q.region() == Region::Pass && !q.tunnel {
            for _ in 0..(if self.rng.chance(dt * 26.0) { 1 } else { 0 }) + (if g.car.drifting && self.rng.chance(dt * 30.0) { 1 } else { 0 }) {
                let u = self.r3();
                let near = self.rng.chance(0.4);
                let pos = if near { p - f * 2.0 + u * 1.2 } else { p + vel * 0.9 + vec3(u.x * 22.0, 5.0 + u.y * 4.0, u.z * 13.0) };
                let c = [vec3(0.62, 0.10, 0.03), vec3(0.72, 0.28, 0.04), vec3(0.75, 0.45, 0.08)][self.rng.below(3)];
                let s = self.rng.f();
                self.push(Part { kind: Kind::Leaf, p: pos, v: if near { vel * 0.35 + vec3(u.x, 2.6, u.z) } else { vec3(u.x, -0.8, u.z) }, size: 0.055, grow: 0.0, life: 3.4, age: 0.0, rot: s * 6.0, spin: 3.0 * u.x, col: c, a: 1.0, drag: 1.1, grav: 1.1, stretch: 0.0, seed: s, ..PART });
            }
        }
        // --- fireworks over the course: they wait for the dark, by day only their light would be seen ---
        if self.bursts > 0.0 && night > 0.35 {
            self.bursts -= dt;
            self.burst_t -= dt;
            if self.burst_t <= 0.0 {
                self.burst_t = self.rng.range(0.35, 0.9);
                let a = g.track.at(g.car.s + self.rng.range(170.0, 300.0));
                let c = a.p + a.right() * self.rng.range(-110.0, 110.0) + Vec3::Y * self.rng.range(55.0, 95.0);
                let hue = [vec3(6.0, 1.6, 2.6), vec3(6.0, 3.6, 1.0), vec3(1.4, 3.4, 6.0), vec3(3.8, 1.4, 6.0)][self.rng.below(4)];
                for _ in 0..90 { let u = self.r3().normalize_or_zero(); let sp = self.rng.range(20.0, 27.0); { let q = Part { kind: Kind::Spark, p: c, v: u * sp, size: 0.16, grow: -0.05, life: self.rng.f() * 0.8 + 1.1, age: 0.0, rot: 0.0, spin: 0.0, col: hue * 2.2, a: 1.0, drag: 1.5, grav: 5.0, stretch: 0.10, seed: 0.0, ..PART }.fix(&mut self.rng); self.push(q) }; }
                self.lights.push((c, hue * 2600.0 * night, 330.0));
            }
        }
        // --- integrate ---
        let ground = q.p.y;
        for a in &mut self.parts {
            a.age += dt;
            a.v *= (-a.drag * dt).exp();
            a.v.y -= a.grav * dt;
            if a.kind == Kind::Smoke {
                // Wind, and eddies of two sizes. The field has no sources or sinks, so smoke folds and rolls in it and never bunches up.
                let abc = |q: Vec3| vec3(q.z.sin() + 0.8 * q.y.cos(), 0.7 * (q.x.sin() + 0.8 * q.z.cos()), q.y.sin() + 0.8 * q.x.cos());
                let t = a.age / a.life;
                let big = abc(a.p * 0.85 + vec3(time * 0.7, -time * 0.9, a.seed * 1.4));
                let small = abc(a.p.yzx() * 2.3 + vec3(-time * 1.9, a.seed * 3.0, time * 1.6));
                a.v += (vec3(g.climate.wind.0 * 0.22, 0.0, g.climate.wind.1 * 0.22) + (big * 2.6 + small * 2.1 * (1.0 - 0.5 * t)) * a.eddy) * dt;
                let d = a.p - (p - f * 2.6 + Vec3::Y * 0.6);
                let pull = (-d.length_squared() * 0.16).exp() * vel.length() * 0.040 * a.eddy;
                a.v += ((vel * 0.86 - a.v) * vec3(1.0, 0.2, 1.0) + vec3(-d.y * f.x, 0.6 * d.dot(f), -d.y * f.z) * 0.9) * (pull * dt).min(0.5);
                a.grow *= (-0.42 * dt).exp();
            }
            if a.kind == Kind::Leaf { a.v.x += (time * 2.0 + a.seed * 40.0).sin() * dt * 2.5; a.v.z += (time * 2.6 + a.seed * 60.0).cos() * dt * 2.5; }
            a.p += a.v * dt;
            a.size = (a.size + a.grow * dt).max(0.002);
            a.rot += a.spin * dt;
            if a.kind == Kind::Smoke { a.p.y = a.p.y.max(ground - 0.3 + a.size * 0.35); }
            if matches!(a.kind, Kind::Spark) && a.p.y < ground + 0.02 && a.p.y > ground - 3.0 { a.p.y = ground + 0.02; a.v.y = a.v.y.abs() * 0.4; }
        }
        self.parts.retain(|a| a.age < a.life);
        let lit = self.shade(p, look.light);
        for (a, l) in self.parts.iter().zip(lit) {
            let t = a.age / a.life;
            let fade = match a.kind { Kind::Smoke => smooth(0.0, 0.05, t) * (1.0 - t).powf(1.1), Kind::Water | Kind::Drop => smooth(0.0, 0.03, t) * smooth(1.0, 0.7, t), Kind::Leaf => 1.0, _ => 1.0 - t * t };
            let smoke = a.kind == Kind::Smoke;
            // Drawn-out smoke relaxes as it slows down and spreads.
            let e = if smoke { (a.dir * a.size * a.stretch * (1.0 - t).powi(2)).extend((a.stage + a.span * t).min(1.999)) } else { Vec4::ZERO };
            let m = if smoke { a.v.extend(a.turn * t) } else { Vec4::ZERO };
            self.out.push(Pt { e, m, p: a.p.extend(a.size), v: if a.kind == Kind::Smoke { vec4(l.0, l.1, l.2, 0.0) } else { a.v.extend(a.stretch * a.v.length()) }, c: a.col.extend(a.a * fade), k: vec4(a.kind as u8 as f32, a.rot, t, a.seed) });
        }
        for q in g.gates.iter().filter(|q| q.s < g.car.s + 160.0) {
            let c = if q.state == 1 { vec3(2.0, 1.4, 0.6) * (1.0 + 0.9 * (1.0 - q.glow)) } else { vec3(1.8, 0.35, 0.95) };
            self.out.push(Pt { e: Vec4::ZERO, m: Vec4::ZERO, p: (q.p + Vec3::Y * 1.05).extend(0.62), v: Vec4::ZERO, c: c.extend(0.55), k: vec4(Kind::Glow as u8 as f32, 0.0, 0.0, 0.0) });
        }
        // --- rain wraps around the camera ---
        if rain > 0.02 {
            let n = (1500.0 * rain * self.quality) as i32;
            let mut r = Rng::new(5);
            let bx = vec3(34.0, 15.0, 26.0);
            for _ in 0..n {
                let o = vec3(r.f(), r.f(), r.f());
                let fall = vec3(g.climate.wind.0 * 1.3, -17.0 - 5.0 * o.x - 3.0 * rain, g.climate.wind.1 * 1.3);
                let w = o * bx + fall * time;
                let d = w - cam;
                let p = cam + vec3(d.x.rem_euclid(bx.x) - 7.0, d.y.rem_euclid(bx.y) - 6.0, d.z.rem_euclid(bx.z) - 13.0);
                let rel = fall - vel * 0.55;
                // Drops right at the lens would be fat blurs; let them go.
                let near = smooth(clear * 0.625, clear * 1.375, (p - cam).length());
                self.out.push(Pt { e: Vec4::ZERO, m: Vec4::ZERO, p: p.extend(0.0065), v: rel.normalize().extend(0.24 + 0.16 * rain), c: vec4(0.55, 0.62, 0.75, 0.42 * near) * vec4(lerp(1.0, 0.45, night), lerp(1.0, 0.5, night), lerp(1.0, 0.6, night), 1.0), k: vec4(Kind::Rain as u8 as f32, 0.0, 0.0, 0.0) });
            }
        }
        let key = |a: &Pt| (a.p.truncate() - cam).length_squared();
        self.out.sort_by(|a, b| key(b).total_cmp(&key(a)));
        self.out.truncate(MAX + 1500);
    }
}
impl Part {
    fn fix(mut self, r: &mut Rng) -> Self { self.life *= r.range(0.7, 1.2); self }
}
