//! Rigid bodies: boxes with weight that push, spin, slide, tumble and settle.
//!
//! Vehicles are *planar*: they slide and turn on the road but never leave it (suspension is the car's own business).
//! Everything else moves freely in three dimensions. Contacts are solved one after another with impulses, once per
//! 120 Hz step, which is plenty for a few dozen bodies.
use crate::track::Sample;
use glam::{Quat, Vec2, Vec3};

pub const GRAVITY: f32 = 11.0;

#[derive(Clone, Copy, Debug)]
pub struct Rigid {
    /// Centre of mass.
    pub c: Vec3,
    pub q: Quat,
    pub v: Vec3,
    /// Spin, world axes. Heading turns towards +z, which is a negative turn about y.
    pub w: Vec3,
    pub mass: f32,
    /// Inverse inertia along the body's own axes.
    ii: Vec3,
    /// Half size of the box, and how far its middle sits above the centre of mass.
    pub h: Vec3,
    pub o: f32,
    /// Width of the top compared with the bottom: cones are narrow up there.
    top: f32,
    round: bool,
    pub planar: bool,
}

pub struct Hit { /// From the first body to the second.
    pub n: Vec3, pub depth: f32, pub at: Vec3 }

/// Horizontal outline of a body, whichever way up it lies.
struct Print { c: Vec2, u: Vec2, a: f32, b: f32, y0: f32, y1: f32 }

fn flat(v: Vec3) -> Vec2 { Vec2::new(v.x, v.z) }

impl Rigid {
    pub fn vehicle(p: Vec3, yaw: f32, v: Vec3, yaw_rate: f32, half: Vec3, mass: f32) -> Self {
        let i = mass * (half.x * half.x + half.z * half.z) / 3.0;
        Rigid { c: p + Vec3::Y * half.y, q: Quat::from_rotation_y(-yaw), v, w: Vec3::Y * -yaw_rate, mass, ii: Vec3::new(0.0, 1.0 / i, 0.0), h: half, o: 0.0, top: 1.0, round: false, planar: true }
    }
    /// A loose thing standing at `p`; `com` is the height of its centre of mass as a share of its full height.
    pub fn thing(p: Vec3, q: Quat, half: Vec3, com: f32, mass: f32, top: f32, round: bool) -> Self {
        let mid = 2.0 * half.y * com;
        let s = half * half;
        let i = Vec3::new(s.y + s.z, s.x + s.z, s.x + s.y) * mass / 3.0 * if round { 0.75 } else { 1.0 };
        Rigid { c: p + q * (Vec3::Y * mid), q, v: Vec3::ZERO, w: Vec3::ZERO, mass, ii: i.recip(), h: half, o: half.y - mid, top, round, planar: false }
    }
    /// Where its underside is, in its own frame: what the mesh is drawn from.
    pub fn base(&self) -> f32 { self.h.y - self.o }
    pub fn yaw(&self) -> f32 { let f = self.q * Vec3::X; f.z.atan2(f.x) }
    pub fn yaw_rate(&self) -> f32 { -self.w.y }

    fn at(&self, r: Vec3) -> Vec3 { self.v + self.w.cross(r) }
    fn give(&self, r: Vec3, n: Vec3) -> f32 {
        let l = self.q.inverse() * r.cross(n);
        1.0 / self.mass + (l * self.ii * l).element_sum()
    }
    fn kick(&mut self, r: Vec3, mut j: Vec3) {
        if self.planar { j.y = 0.0; }
        self.v += j / self.mass;
        self.w += self.q * (self.ii * (self.q.inverse() * r.cross(j)));
    }

    fn print(&self) -> Print {
        let (x, y, z) = (self.q * Vec3::X, self.q * Vec3::Y, self.q * Vec3::Z);
        let mut u = flat(x);
        if u.length_squared() < 0.12 { u = flat(z); }
        let u = u.normalize_or(Vec2::X);
        let w = u.perp();
        let span = |d: Vec3| d.dot(x).abs() * self.h.x + d.dot(y).abs() * self.h.y + d.dot(z).abs() * self.h.z;
        let m = self.c + y * self.o;
        let hy = span(Vec3::Y);
        Print { c: flat(m), u, a: span(Vec3::new(u.x, 0.0, u.y)), b: span(Vec3::new(w.x, 0.0, w.y)), y0: m.y - hy, y1: m.y + hy }
    }

    /// Points of the hull, relative to the centre of mass.
    fn hull(&self) -> impl Iterator<Item = Vec3> + '_ {
        let n = if self.round { 8 } else { 4 };
        (0..2 * n).map(move |i| {
            let up = i >= n;
            let a = (i % n) as f32 / n as f32 * std::f32::consts::TAU + std::f32::consts::FRAC_PI_4;
            let k = if self.round { 1.0 } else { std::f32::consts::SQRT_2 } * if up { self.top } else { 1.0 };
            self.q * Vec3::new(a.cos() * k * self.h.x, self.o + if up { self.h.y } else { -self.h.y }, a.sin() * k * self.h.z)
        })
    }

    /// Pushes out of an immovable plane through one point; returns the speed it arrived with.
    fn plane(&mut self, r: Vec3, n: Vec3, bounce: f32, rub: f32) -> f32 {
        let v = self.at(r);
        let vn = v.dot(n);
        if vn >= 0.0 { return 0.0; }
        let j = -(1.0 + if vn < -0.8 { bounce } else { 0.0 }) * vn / self.give(r, n);
        self.kick(r, n * j);
        let v = self.at(r);
        let t = v - n * v.dot(n);
        let l = t.length();
        if l > 1e-3 { let t = t / l; self.kick(r, t * -(l / self.give(r, t)).min(rub * j)); }
        -vn
    }

    /// Keeps the body between the barriers. Returns the hardest hit and its side.
    pub fn walls(&mut self, q: &Sample, bounce: f32, rub: f32) -> (f32, f32) {
        let right = q.right();
        let lat = (self.c - q.p).dot(right);
        let side = lat.signum();
        let limit = q.hw + 0.05;
        if lat.abs() + self.h.x + self.h.z + self.h.y < limit { return (0.0, side); }
        let (mut over, mut deep) = (0.0f32, Vec3::ZERO);
        for r in self.hull() {
            let o = (lat + r.dot(right)) * side - limit;
            // Both corners of a flush side share the blow, so it does not twist.
            if o > over + 0.02 { over = o; deep = r; } else if o > 0.0 && (o - over).abs() <= 0.02 { deep = (deep + r) * 0.5; over = over.max(o); }
        }
        if over <= 0.0 { return (0.0, side); }
        if self.planar { deep.y = 0.0; }
        self.c -= right * side * over;
        (self.plane(deep, right * -side, bounce, rub), side)
    }

    /// Falls, bounces, rolls and scrapes along the road. Returns true once it lies still.
    pub fn tumble(&mut self, dt: f32, floor: Vec3, up: Vec3) -> bool {
        self.v.y -= GRAVITY * dt;
        self.c += self.v * dt;
        let a = self.w.length();
        if a > 1e-4 { self.q = (Quat::from_axis_angle(self.w / a, a * dt) * self.q).normalize(); }
        let mut deep = 0.0f32;
        let pts: Vec<Vec3> = self.hull().filter(|r| (self.c + *r - floor).dot(up) < 0.006).collect();
        for r in &pts { deep = deep.max(-(self.c + *r - floor).dot(up)); }
        for _ in 0..4 { for r in &pts { self.plane(*r, up, 0.32, 0.62); } }
        // Resting contacts keep a hair's breadth of overlap, so they do not chatter.
        self.c += up * (deep - 0.002).max(0.0);
        if !pts.is_empty() { self.w *= (-1.6 * dt).exp(); self.v *= (-if self.mass < 30.0 { 1.4 } else { 0.25 } * dt).exp(); }
        // Rolling dies out instead of creeping on for ever.
        if !pts.is_empty() && self.v.length_squared() < 1.4 { let k = (-4.5 * dt).exp(); self.w *= k; self.v.x *= k; self.v.z *= k; }
        pts.len() >= 2 && self.v.length_squared() < 0.03 && self.w.length_squared() < 0.16
    }

    /// A vehicle nobody is driving any more: tyres scrub sideways, roll a little easier forwards.
    pub fn skid(&mut self, dt: f32, grip: f32) {
        let f = self.q * Vec3::X;
        let along = f * self.v.dot(f);
        let side = self.v - along;
        let slow = |v: Vec3, a: f32| { let l = v.length(); if l < 1e-3 { Vec3::ZERO } else { v * ((l - a * dt).max(0.0) / l) } };
        self.v = slow(along, 5.0 * grip) + slow(side, 9.0 * grip);
        self.w.y -= self.w.y.clamp(-4.2 * grip * dt, 4.2 * grip * dt);
        self.c += self.v * dt;
        self.q = (Quat::from_rotation_y(self.w.y * dt) * self.q).normalize();
    }
}

/// Distance between two outlines (negative when they overlap) with the direction that separates them best.
fn apart(p: &Print, q: &Print) -> (f32, Vec2) {
    let d = q.c - p.c;
    let mut best = (f32::MIN, Vec2::X);
    for ax in [p.u, p.u.perp(), q.u, q.u.perp()] {
        let ra = ax.dot(p.u).abs() * p.a + ax.dot(p.u.perp()).abs() * p.b;
        let rb = ax.dot(q.u).abs() * q.a + ax.dot(q.u.perp()).abs() * q.b;
        let x = d.dot(ax);
        let s = x.abs() - ra - rb;
        if s > best.0 { best = (s, if x < 0.0 { -ax } else { ax }); }
    }
    best
}

/// Clear air between two bodies seen from above.
pub fn gap(a: &Rigid, b: &Rigid) -> f32 { apart(&a.print(), &b.print()).0 }

pub fn touch(a: &Rigid, b: &Rigid) -> Option<Hit> {
    let r = a.h.x + a.h.y.min(1.0) + a.h.z + b.h.x + b.h.y.min(1.0) + b.h.z;
    if flat(a.c - b.c).length_squared() > r * r { return None; }
    let (p, q) = (a.print(), b.print());
    let dy = p.y1.min(q.y1) - p.y0.max(q.y0);
    if dy <= 0.0 { return None; }
    let (s, n) = apart(&p, &q);
    if s >= 0.0 { return None; }
    let y = 0.5 * (p.y1.min(q.y1) + p.y0.max(q.y0));
    // Corners of either outline inside the other mark where they meet.
    let (mut sum, mut k) = (Vec2::ZERO, 0.0);
    for (m, o) in [(&p, &q), (&q, &p)] {
        for (i, j) in [(1.0, 1.0), (1.0, -1.0), (-1.0, 1.0), (-1.0, -1.0)] {
            let c = m.c + m.u * m.a * i + m.u.perp() * m.b * j;
            let d = c - o.c;
            if d.dot(o.u).abs() < o.a + 0.03 && d.dot(o.u.perp()).abs() < o.b + 0.03 { sum += c; k += 1.0; }
        }
    }
    let at = if k > 0.0 { sum / k } else { (p.c + q.c) * 0.5 };
    // Light things may come down on a bonnet or roof and slide off it.
    if !(a.planar && b.planar) && dy < -s && (q.y0 - p.y0).abs() > 0.35 {
        let on_top = if q.y0 > p.y0 { !b.planar } else { !a.planar };
        if on_top { return Some(Hit { n: Vec3::Y * (q.y0 - p.y0).signum(), depth: dy, at: Vec3::new(at.x, y, at.y) }); }
    }
    Some(Hit { n: Vec3::new(n.x, 0.0, n.y), depth: -s, at: Vec3::new(at.x, y, at.y) })
}

/// Separates two touching bodies and exchanges momentum. Returns the speed they met with.
pub fn strike(a: &mut Rigid, b: &mut Rigid, h: &Hit, bounce: f32, rub: f32) -> f32 {
    let (ia, ib) = (1.0 / a.mass, 1.0 / b.mass);
    let fix = h.n * (h.depth / (ia + ib));
    if h.n.y > 0.5 { b.c += h.n * h.depth; } else if h.n.y < -0.5 { a.c -= h.n * h.depth; } else { a.c -= fix * ia; b.c += fix * ib; }
    let (mut ra, mut rb) = (h.at - a.c, h.at - b.c);
    if a.planar { ra.y = 0.0; }
    if b.planar { rb.y = 0.0; }
    // Bumpers slope: something light gets scooped up as well as pushed.
    let n = if a.planar && !b.planar && ib > 0.02 && h.n.y.abs() < 0.5 { (h.n + Vec3::Y * 0.10).normalize() } else { h.n };
    let vn = (b.at(rb) - a.at(ra)).dot(n);
    if vn >= 0.0 { return 0.0; }
    let j = -(1.0 + if vn < -1.0 { bounce } else { 0.0 }) * vn / (a.give(ra, n) + b.give(rb, n));
    a.kick(ra, n * -j);
    b.kick(rb, n * j);
    let v = b.at(rb) - a.at(ra);
    let t = v - n * v.dot(n);
    let l = t.length();
    if l > 1e-3 {
        let t = t / l;
        let f = (l / (a.give(ra, t) + b.give(rb, t))).min(rub * j);
        a.kick(ra, t * f);
        b.kick(rb, t * -f);
    }
    -vn
}

#[test]
fn momentum_is_kept_and_nothing_overlaps() {
    let half = Vec3::new(2.2, 0.62, 0.95);
    for i in 0..40 {
        let f = i as f32;
        let mut a = Rigid::vehicle(Vec3::ZERO, f * 0.31, Vec3::new(30.0, 0.0, f * 0.2), 0.4, half, 1200.0);
        let mut b = Rigid::vehicle(Vec3::new(9.0, 0.0, (f * 0.7).sin() * 1.6), f * 0.17, Vec3::new(-8.0, 0.0, 0.0), 0.0, half, 1900.0);
        let (p0, e0) = (a.v * a.mass + b.v * b.mass, a.v.length_squared() * a.mass + b.v.length_squared() * b.mass);
        let mut met = false;
        for _ in 0..240 {
            a.skid(1.0 / 120.0, 0.0);
            b.skid(1.0 / 120.0, 0.0);
            if let Some(h) = touch(&a, &b) { met |= strike(&mut a, &mut b, &h, 0.15, 0.3) > 0.0; assert!(gap(&a, &b) > -0.08, "still overlapping"); }
        }
        let (p1, e1) = (a.v * a.mass + b.v * b.mass, a.v.length_squared() * a.mass + b.v.length_squared() * b.mass);
        assert!(met && (p1 - p0).length() < 0.01 * p0.length().max(1000.0), "{p0} {p1}");
        assert!(e1 < e0, "a crash never adds energy");
    }
}

#[test]
fn things_settle_on_the_road() {
    for (half, com, m, top, round) in [(Vec3::new(0.19, 0.37, 0.19), 0.28, 4.0, 0.15, true), (Vec3::new(0.3, 0.59, 0.3), 0.45, 14.0, 1.0, true), (Vec3::new(0.79, 0.44, 0.25), 0.4, 90.0, 0.6, false)] {
        let mut b = Rigid::thing(Vec3::ZERO, Quat::IDENTITY, half, com, m, top, round);
        let mut car = Rigid::vehicle(Vec3::new(-3.0, 0.0, 0.1), 0.2, Vec3::new(28.0, 0.0, 0.0), 0.0, Vec3::new(2.2, 0.62, 0.95), 1200.0);
        let mut still = 0;
        for _ in 0..1400 {
            car.skid(1.0 / 120.0, 0.0);
            if let Some(h) = touch(&car, &b) { strike(&mut car, &mut b, &h, 0.2, 0.4); }
            still = if b.tumble(1.0 / 120.0, Vec3::ZERO, Vec3::Y) { still + 1 } else { 0 };
            if still > 20 { break; }
        }
        let low = b.hull().map(|r| b.c.y + r.y).fold(9.0, f32::min);
        println!("{m} kg came to rest {:.1} m on, lowest point {low:.3}, speed {:.2} spin {:.2}", b.c.x, b.v.length(), b.w.length());
        assert!(still > 20 && low.abs() < 0.04 && b.c.x > 2.0, "never settled");
    }
}
