//! Things in the way: roadworks, breakdowns, rockfalls, oil and deep water.
//!
//! Hazards come in *sets*. A set may close one side of the road, never both, and leaves time to change sides before
//! the next one, so every road stays drivable however far the run goes. Everything can be knocked over: light things
//! cost a little pace, heavy ones break the chain.
use crate::math::*;
use crate::track::*;
use crate::solid::*;
use glam::{Quat, Vec3};

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[repr(u8)]
pub enum Item { Cone = 0, Drum = 1, BarrierRed = 2, BarrierWhite = 3, Board = 4, Triangle = 5, Wreck = 6, Van = 7, Rock = 8, Oil = 9, Puddle = 10 }
impl Item {
    /// Half length along its own x, half height, half width.
    pub fn half(self) -> Vec3 {
        let (x, y, z) = match self {
            Item::Cone => (0.19, 0.375, 0.19), Item::Drum => (0.30, 0.595, 0.30), Item::BarrierRed | Item::BarrierWhite => (0.79, 0.445, 0.25), Item::Board => (0.42, 1.11, 0.85), Item::Triangle => (0.14, 0.31, 0.29),
            Item::Wreck => (2.20, 0.74, 0.89), Item::Van => (2.27, 0.93, 0.86), Item::Rock => (0.84, 0.30, 0.42), Item::Oil => (2.0, 0.0, 1.5), Item::Puddle => (3.2, 0.0, 1.7),
        };
        Vec3::new(x, y, z)
    }
    /// Weight in kg, height of the centre of mass, width at the top, round.
    fn build(self) -> (f32, f32, f32, bool) {
        match self {
            Item::Cone => (4.5, 0.27, 0.15, true), Item::Drum => (16.0, 0.42, 0.95, true), Item::BarrierRed | Item::BarrierWhite => (110.0, 0.36, 0.55, false), Item::Board => (48.0, 0.40, 0.9, false), Item::Triangle => (2.5, 0.30, 0.1, false),
            Item::Wreck => (1150.0, 0.5, 1.0, false), Item::Van => (1900.0, 0.5, 1.0, false), _ => (620.0, 0.45, 0.7, false),
        }
    }
    pub fn vehicle(self) -> bool { matches!(self, Item::Wreck | Item::Van) }
    pub fn flat(self) -> bool { matches!(self, Item::Oil | Item::Puddle) }
    pub fn light(self) -> bool { matches!(self, Item::Cone | Item::Drum | Item::Triangle) }
}

#[derive(Clone, Copy, Debug)]
pub struct Body {
    pub id: u32,
    pub item: Item,
    pub s: f32,
    pub lat: f32,
    pub p: Vec3,
    pub yaw: f32,
    /// Road gradient under it, so flat things lie on the road.
    pub pitch: f32,
    pub scale: f32,
    pub tint: u8,
    /// Knocked out of place: slides, tumbles and comes to rest under its own weight.
    pub loose: bool,
    /// Lies still again (until something else hits it).
    pub asleep: bool,
    /// The player has already been charged for this one.
    pub struck: bool,
    pub body: Rigid,
    still: f32,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[repr(u8)]
pub enum Kind { Works = 0, Breakdown = 1, Chicane = 2, Narrows = 3, Rockfall = 4, Oil = 5, Puddles = 6 }

/// One arrangement across a stretch of road. `closed`: -1 left, 1 right, 0 when both sides stay open.
#[derive(Clone, Copy, Debug)]
pub struct Set { pub kind: Kind, pub s0: f32, pub s1: f32, pub closed: f32, pub hit: bool, pub warned: bool, pub done: bool, pub gap: f32 }

/// What the car ran into during one step.
#[derive(Clone, Copy, Debug)]
pub struct Touch { pub item: Item, pub p: Vec3, pub side: f32 }

#[derive(Clone)]
pub struct Hazards {
    pub sets: Vec<Set>,
    pub bodies: Vec<Body>,
    rng: Rng,
    next: f32,
    id: u32,
    last: f32,
    /// 0 = none (Open Road), 1 = normal.
    pub density: f32,
    /// Rain has left standing water: puddles may be placed.
    pub wet: bool,
    gentle: bool,
}

/// Room the car always gets beside a closure, measured from the centre line.
pub const OPEN: f32 = 0.55;

impl Hazards {
    pub fn new(seed: u64, density: f32, gentle: bool) -> Self {
        Hazards { sets: vec![], bodies: vec![], rng: Rng::new(seed ^ 0x0B57), next: if gentle { 520.0 } else { 380.0 }, id: 0, last: 1.0, density, wet: false, gentle }
    }

    fn put(&mut self, track: &Track, item: Item, s: f32, lat: f32, turn: f32, scale: f32) {
        let q = track.at(s);
        let pitch = ((track.at(s + 1.5).p.y - track.at(s - 1.5).p.y) / 3.0).atan();
        let p = q.on(lat);
        self.id += 1;
        let yaw = q.h + turn;
        let (mass, com, top, round) = item.build();
        let half = item.half() * scale;
        let body = if item.vehicle() { Rigid::vehicle(p, yaw, Vec3::ZERO, 0.0, half, mass) } else { Rigid::thing(p, Quat::from_rotation_y(-yaw) * Quat::from_rotation_z(pitch), half, com, mass * scale.powi(3), top, round) };
        self.bodies.push(Body { id: self.id, item, s, lat, p, yaw, pitch, scale, tint: self.rng.below(6) as u8, loose: false, asleep: false, struck: false, body, still: 0.0 });
    }

    /// How far the road is settled; other things placed on it may rely on `sets` up to here.
    pub fn frontier(&self) -> f32 { if self.density <= 0.0 { f32::MAX } else { self.next } }

    pub fn populate(&mut self, track: &Track, s: f32) {
        self.sets.retain(|q| q.s1 > s - 80.0);
        self.bodies.retain(|b| b.s > s - 80.0);
        while self.density > 0.0 && self.next + 260.0 < track.head() && self.next < s + 1400.0 { self.arrange(track); }
    }

    fn arrange(&mut self, track: &Track) {
        let s = self.next;
        let v = design_speed(s) + 2.0;
        // 0 at the start, 0.5 after about 2 km, 0.9 after 7 km.
        let hard = 1.0 - (-(s - 300.0).max(0.0) / 3000.0).exp();
        let q = track.at(s);
        let wet = self.wet && !q.tunnel;
        let (pass, mid) = (q.region() == Region::Pass && !q.tunnel, track.at(s + 25.0));
        let mut bag: Vec<(Kind, f32)> = vec![(Kind::Breakdown, 1.0), (Kind::Works, 0.5 + hard)];
        if hard > 0.12 || !self.gentle { bag.push((Kind::Oil, 0.35 + 0.5 * hard)); }
        if hard > 0.30 { bag.push((Kind::Narrows, 0.7 * hard)); bag.push((Kind::Chicane, 1.1 * hard)); }
        if pass { bag.push((Kind::Rockfall, 1.3)); }
        if wet { bag.push((Kind::Puddles, 2.2)); }
        let mut pick = self.rng.f() * bag.iter().map(|b| b.1).sum::<f32>();
        let mut kind = bag[0].0;
        for (k, w) in bag { kind = k; pick -= w; if pick <= 0.0 { break; } }
        // In a bend the outside lane closes: the drift line hugs the inside. On a straight the side usually changes.
        let side = if mid.k.abs() > 0.006 { -mid.k.signum() } else if self.rng.chance(0.65) { -self.last } else { self.last };
        let hw = q.hw;
        let mut set = Set { kind, s0: s, s1: s, closed: side, hit: false, warned: false, done: false, gap: 99.0 };
        match kind {
            Kind::Works => {
                let len = lerp(16.0, 60.0, hard * self.rng.f().max(0.3));
                let taper = 24.0;
                self.put(track, Item::Board, s - 1.0, side * (hw - 1.3), 0.0, 1.0);
                let n = 8;
                for i in 0..n { let f = i as f32 / (n - 1) as f32; self.put(track, if i % 2 == 0 { Item::Drum } else { Item::Cone }, s + 2.0 + taper * f, side * lerp(hw - 0.5, OPEN + 0.35, f), 0.0, 1.0); }
                let n = (len / 1.62) as i32;
                for i in 0..n { let a = s + taper + 3.4 + i as f32 * 1.62; self.put(track, if i % 2 == 0 { Item::BarrierRed } else { Item::BarrierWhite }, a, side * (OPEN + 0.35), 0.0, 1.0); }
                if len > 24.0 { self.put(track, Item::Van, s + taper + len * 0.55, side * (hw * 0.62), if side > 0.0 { 0.0 } else { std::f32::consts::PI }, 1.0); }
                for i in 0..4 { let f = i as f32 / 3.0; self.put(track, Item::Cone, s + taper + len + 5.0 + 9.0 * f, side * lerp(OPEN + 0.4, hw - 0.6, f), 0.0, 1.0); }
                set.s1 = s + taper + len + 14.0;
            }
            Kind::Breakdown => {
                self.put(track, Item::Triangle, s, side * hw * 0.42, 0.0, 1.0);
                let tilt = self.rng.range(-0.35, 0.35);
                self.put(track, Item::Wreck, s + 30.0, side * hw * 0.50, tilt + if side > 0.0 { 0.0 } else { std::f32::consts::PI }, 1.0);
                for i in 0..3 { self.put(track, Item::Cone, s + 12.0 + i as f32 * 6.0, side * lerp(hw - 0.8, OPEN + 1.0, i as f32 / 2.0), 0.0, 1.0); }
                set.s1 = s + 33.0;
            }
            Kind::Chicane => {
                // Walls of three barriers, sides alternating; the run between them shortens but always allows a flick.
                let n = 2 + (hard * 2.6 * self.rng.f()) as i32;
                let step = v * lerp(1.95, 1.5, hard);
                let mut sd = side;
                for i in 0..n {
                    let a = s + i as f32 * step;
                    let hw = track.at(a).hw;
                    let m = ((hw - 0.7) / 1.55) as i32;
                    for j in 0..m { self.put(track, if j % 2 == 0 { Item::BarrierRed } else { Item::BarrierWhite }, a, sd * (hw - 0.85 - j as f32 * 1.55), std::f32::consts::FRAC_PI_2, 1.0); }
                    self.put(track, Item::Drum, a - 0.4, sd * (OPEN + 0.35), 0.0, 1.0);
                    self.sets.push(Set { s0: a - 2.0, s1: a + 2.0, closed: sd, ..set });
                    set.s1 = a + 2.0;
                    self.last = sd;
                    sd = -sd;
                }
                self.advance(set.s1, hard);
                return;
            }
            Kind::Narrows => {
                let len = lerp(30.0, 70.0, hard);
                let n = (len / 5.0) as i32;
                for i in 0..n {
                    let (a, f) = (s + i as f32 * 5.0, i as f32 / (n - 1) as f32);
                    let pinch = lerp(hw - 0.5, 4.3, smooth(0.0, 0.3, f) * smooth(1.0, 0.7, f));
                    for sd in [-1.0, 1.0] { self.put(track, if i % 3 == 0 { Item::Drum } else { Item::Cone }, a, sd * pinch, 0.0, 1.0); }
                }
                set.closed = 0.0;
                set.s1 = s + len;
            }
            Kind::Rockfall => {
                let n = 3 + self.rng.below(3) as i32;
                for i in 0..n {
                    let (f, k) = (i as f32 / n as f32, self.rng.range(0.5, 1.15));
                    let lat = side * lerp(OPEN + 1.1, hw - 0.9, self.rng.f());
                    let (turn, a) = (self.rng.f() * 6.0, s + f * 16.0 + self.rng.f() * 3.0);
                    self.put(track, Item::Rock, a, lat, turn, k);
                }
                set.s1 = s + 20.0;
            }
            Kind::Oil => {
                let turn = self.rng.range(-0.4, 0.4);
                let k = self.rng.range(0.85, 1.2);
                self.put(track, Item::Oil, s, side * 2.6, turn, k);
                set.closed = 0.0;
                set.s1 = s + 3.0;
            }
            Kind::Puddles => {
                let n = 1 + self.rng.below(3) as i32;
                for i in 0..n {
                    let lat = side * self.rng.range(1.6, 3.6) * if i % 2 == 0 { 1.0 } else { -1.0 };
                    let k = self.rng.range(0.8, 1.25);
                    self.put(track, Item::Puddle, s + i as f32 * 22.0, lat, 0.0, k);
                }
                set.closed = 0.0;
                set.s1 = s + (n - 1) as f32 * 22.0 + 4.0;
            }
        }
        if set.closed != 0.0 { self.last = side; }
        self.sets.push(set);
        self.advance(set.s1, hard);
    }
    fn advance(&mut self, end: f32, hard: f32) {
        let v = design_speed(end);
        self.next = end + (lerp(290.0, 95.0, hard) * self.rng.range(0.75, 1.35) / self.density).max(v * 1.9);
    }

    /// Does this stretch hold anything a vehicle on `side` cannot drive through?
    pub fn closed(&self, a: f32, b: f32, side: f32) -> bool { self.sets.iter().any(|q| q.closed * side > 0.0 && q.s1 > a && q.s0 < b) }

    /// Where along the width to be, given what is coming. None when the road is clear.
    pub fn line(&self, s: f32, v: f32, hw: f32) -> Option<f32> {
        let near = self.sets.iter().filter(|q| q.s1 + 2.0 > s && q.s0 - v * 1.7 < s).min_by(|a, b| a.s0.total_cmp(&b.s0))?;
        if near.closed != 0.0 { return Some(-near.closed * hw * 0.46); }
        match near.kind {
            Kind::Narrows => Some(0.0),
            _ => self.bodies.iter().filter(|b| b.item.flat() && b.s + 3.0 > s && b.s - v * 1.4 < s).min_by(|a, b| a.s.total_cmp(&b.s)).map(|b| -b.lat.signum() * hw * 0.42),
        }
    }

    /// Oil and water under a car, and how close it passes to everything solid.
    pub fn under(&mut self, car: &Rigid, s: f32, out: &mut Vec<Touch>) {
        let fwd = car.q * Vec3::X;
        for b in self.bodies.iter().filter(|b| (b.s - s).abs() < 9.0) {
            if b.item.flat() {
                let (sn, cs) = b.yaw.sin_cos();
                let h = b.item.half() * b.scale;
                let on = [-1.15, 0.0, 1.15].iter().any(|a| { let d = car.c + fwd * *a - b.p; ((d.x * cs + d.z * sn) / h.x).hypot((-d.x * sn + d.z * cs) / h.z) < 1.0 });
                if on { out.push(Touch { item: b.item, p: b.p, side: (b.p - car.c).dot(Vec3::new(-fwd.z, 0.0, fwd.x)).signum() }); }
            } else if !b.loose {
                let g = gap(car, &b.body);
                if let Some(q) = self.sets.iter_mut().find(|q| s > q.s0 - 6.0 && s < q.s1 + 6.0) { q.gap = q.gap.min(g); }
            }
        }
    }

    /// A vehicle against everything solid near it. Calls `hit` with the item, the point and the speed they met with.
    pub fn against(&mut self, track: &Track, car: &mut Rigid, s: f32, mut hit: impl FnMut(&mut Body, Vec3, f32)) {
        for b in self.bodies.iter_mut().filter(|b| !b.item.flat() && (b.s - s).abs() < 12.0) {
            let Some(h) = touch(car, &b.body) else { continue };
            // Nose against something heavy at walking pace: lean on it and it gives way, so the road is never plugged.
            let full = b.body.mass;
            if car.v.length_squared() < 60.0 && full > 300.0 { b.body.mass = 220.0; }
            let k = strike(car, &mut b.body, &h, if b.item.vehicle() { 0.12 } else { 0.22 }, 0.35);
            b.body.mass = full;
            // Pinned against the barrier: it pops up and over instead of being crushed into it.
            if full < 130.0 && b.lat.abs() + 1.6 > track.at(b.s).hw { b.body.v.y = b.body.v.y.max(4.6); }
            b.wake();
            hit(b, h.at, k);
        }
    }

    /// Knocked things move, run into each other and lie still again.
    pub fn step(&mut self, dt: f32, track: &Track) {
        for b in self.bodies.iter_mut().filter(|b| b.loose && !b.asleep) {
            let (s, lat) = track.project(b.body.c.x, b.body.c.z, b.s);
            (b.s, b.lat) = (s, lat);
            let q = track.at(s);
            let up = Vec3::new(-q.h.cos() * b.pitch.sin(), b.pitch.cos(), -q.h.sin() * b.pitch.sin());
            b.pitch = ((track.at(s + 1.5).p.y - track.at(s - 1.5).p.y) / 3.0).atan();
            let done = if b.item.vehicle() {
                b.body.skid(dt, 1.0);
                b.body.c.y = q.p.y + q.crown(lat) + b.body.h.y;
                b.body.v.length_squared() < 0.01 && b.body.w.length_squared() < 0.01
            } else if lat.abs() > q.hw + 0.5 {
                // Over the barrier: gone, down the slope behind it.
                b.body.tumble(dt, q.p - Vec3::Y * 12.0, up)
            } else { b.body.tumble(dt, q.p + Vec3::Y * q.crown(lat), up) };
            // Something thrown high enough clears the barrier.
            let clears = b.body.c.y > q.p.y + 1.25 && q.region() != Region::City;
            if !clears && lat.abs() < q.hw + 0.5 { b.body.walls(&q, 0.3, 0.3); }
            b.still = if done { b.still + dt } else { 0.0 };
            b.asleep = b.still > 0.25;
            b.settle();
        }
        for _ in 0..3 { for i in 0..self.bodies.len() {
            if !self.bodies[i].loose || self.bodies[i].asleep { continue; }
            for j in 0..self.bodies.len() {
                let (a, b) = (&self.bodies[i], &self.bodies[j]);
                if i == j || b.item.flat() || (b.loose && !b.asleep && j < i) || (a.s - b.s).abs() > 6.0 { continue; }
                let Some(h) = touch(&a.body, &b.body) else { continue };
                let [a, b] = self.bodies.get_disjoint_mut([i, j]).unwrap();
                if strike(&mut a.body, &mut b.body, &h, 0.2, 0.4) > 0.25 || b.loose { b.wake(); } else { b.body.v = Vec3::ZERO; b.body.w = Vec3::ZERO; }
                a.settle();
                b.settle();
            }
        } }
    }
}

impl Body {
    fn wake(&mut self) { self.loose = true; self.asleep = false; self.still = 0.0; self.settle(); }
    /// The spot its mesh is drawn from.
    fn settle(&mut self) { self.p = self.body.c - self.body.q * (Vec3::Y * self.body.base()); if self.loose { self.yaw = self.body.yaw(); } }
}
