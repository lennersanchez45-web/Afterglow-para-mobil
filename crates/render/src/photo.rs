//! Photo mode: time stands still, the camera is free, and the lens, the film and the light are the player's. Everything here only says
//! what the picture should be; `post.wgsl` is the glass and the darkroom.
use crate::{look::Camera, look::Look, Stage};
use afterglow_core::climate::Front;
use afterglow_core::garage as hall;
use afterglow_core::glam::{self, vec3, vec4, Vec3, Vec4};
use afterglow_core::math::*;
use afterglow_core::meta::CarSpec;
use afterglow_core::track::Region;
use afterglow_core::{Game, Input};

/// The long side of the film, in millimetres.
const FILM: f32 = 36.0;
/// Nothing in the world is known further from the car than this.
const ROAM: f32 = 45.0;
/// Game steps driven unseen before a moment, so that smoke and tyre marks are there.
const RUN_UP: usize = 480;

/// A film: every colour is mixed from red, green and blue, then shadows and highlights take on a tint.
#[derive(Clone, Copy, PartialEq)]
pub struct Film { pub mix: [[f32; 3]; 3], pub low: Vec3, pub high: Vec3, pub contrast: f32, pub fade: f32 }
impl Default for Film { fn default() -> Self { Film { mix: [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]], low: Vec3::ZERO, high: Vec3::ZERO, contrast: 0.0, fade: 0.0 } } }

/// Where the camera stands: it looks at `at` from `dist` away, along `yaw` and `pitch`.
#[derive(Clone, Copy)]
struct Stand { at: Vec3, yaw: f32, pitch: f32, dist: f32 }
impl Stand {
    fn dir(&self) -> Vec3 { let (p, y) = (self.pitch.sin_cos(), self.yaw.sin_cos()); vec3(p.1 * y.1, p.0, p.1 * y.0) }
    fn eye(&self) -> Vec3 { self.at - self.dir() * self.dist }
}
/// What the game looked like when the camera came out, to go back to.
struct Was { g: Game, fx: crate::fx::Fx, director: crate::look::Director, cam: Camera, held: Option<Camera>, time: f32, lens: f32, jolt: f32, focus: f32, slow: f32, rush: f32 }

pub struct Photo {
    /// Focal length in millimetres, f-number, shutter time in seconds, tilt in radians, and the distance in focus (none: the car).
    pub lens: f32, pub stop: f32, pub shutter: f32, pub roll: f32, pub focus: Option<f32>,
    pub ev: f32, pub contrast: f32, pub warmth: f32, pub colour: f32, pub vignette: f32, pub grain: f32, pub glow: f32, pub drops: f32,
    pub film: Film, pub strength: f32,
    /// What may be in the picture.
    pub car: bool, pub others: bool, pub smoke: bool, pub marks: bool,
    /// Lettering that stands behind the car.
    pub art: bool,
    /// Height of the sun in degrees (none: as it was) and its bearing off the end of the road.
    pub sun: Option<f32>, pub az: f32,
    weather: Option<Front>,
    want: Stand,
    now: Stand,
    /// Counts up whenever something in the scene itself changed.
    pub rev: u32,
    seen: (u32, Vec3),
    side: f32,
    was: Box<Was>,
}

impl Photo {
    /// Set something by name, for the recorder: numbers as the player sees them.
    pub fn set(&mut self, name: &str, v: f32) {
        match name {
            "lens" => self.lens = v, "stop" => self.stop = v, "shutter" => self.shutter = 1.0 / v, "roll" => self.roll = v.to_radians(), "focus" => self.focus = (v > 0.0).then_some(v),
            "ev" => self.ev = v, "contrast" => self.contrast = v, "warmth" => self.warmth = v, "colour" => self.colour = v, "vignette" => self.vignette = v, "grain" => self.grain = v, "glow" => self.glow = v, "drops" => self.drops = v,
            "car" => self.car = v > 0.0, "others" => self.others = v > 0.0, "smoke" => self.smoke = v > 0.0, "marks" => self.marks = v > 0.0, "sun" => self.sun = (v > -90.0).then_some(v), "az" => self.az = v.to_radians() + 0.10,
            "yaw" => { self.want.yaw += v.to_radians(); self.now = self.want; } "pitch" => { self.want.pitch += v.to_radians(); self.now = self.want; } "dist" => { self.want.dist = v; self.now = self.want; }
            "right" => { self.step(v, 0.0, 0.0); self.now = self.want; } "up" => { self.step(0.0, v, 0.0); self.now = self.want; } "ahead" => { self.step(0.0, 0.0, v); self.now = self.want; }
            _ => {}
        }
        self.rev += 1;
    }
    fn new(g: &Game, st: &Stage) -> Self {
        let cam = st.cam;
        let car = middle(g, st);
        let dir = (cam.look - cam.pos).normalize();
        let dist = (car - cam.pos).dot(dir);
        let (mut s, mut lens) = (Stand { at: cam.pos + dir * dist, yaw: dir.z.atan2(dir.x), pitch: dir.y.asin(), dist }, mm(cam.fov, st.shape));
        // From the bonnet there is no car to be seen, so start beside it.
        if dist < 2.4 { let y = g.pose().1; s = Stand { at: car, yaw: y + 2.55, pitch: -0.10, dist: 6.4 }; lens = 40.0; }
        let mut director = st.director; director.hold = None;
        let was = Was { g: g.clone(), fx: st.fx.clone(), director, cam, held: st.held, time: st.time, lens: st.lens, jolt: st.jolt, focus: st.focus, slow: st.slow, rush: st.rush };
        Photo { lens, stop: 4.0, shutter: 1.0 / 500.0, roll: 0.0, focus: None, ev: 0.0, contrast: 0.0, warmth: 0.0, colour: 1.0, vignette: 0.24, grain: 0.012, glow: 1.0, drops: 0.0, film: Film::default(), strength: 1.0,
            car: true, others: true, smoke: true, marks: true, art: false, sun: None, az: 0.10, weather: None, want: s, now: s, rev: 0, seen: (u32::MAX, Vec3::ZERO), side: 1.0, was: Box::new(was) }
    }

    // --- moving about ---
    /// Walk round what is in the middle of the picture; angles in radians.
    pub fn orbit(&mut self, dx: f32, dy: f32) { self.want.yaw += dx; self.want.pitch = (self.want.pitch + dy).clamp(-1.45, 0.75); }
    /// Turn the head.
    pub fn turn(&mut self, dx: f32, dy: f32) { let e = self.want.eye(); self.orbit(dx, dy); self.want.at = e + self.want.dir() * self.want.dist; }
    /// Step right, up and ahead, in metres.
    pub fn step(&mut self, right: f32, up: f32, ahead: f32) {
        let f = self.want.dir();
        let flat = vec3(f.x, 0.0, f.z).normalize_or_zero();
        self.want.at += vec3(-flat.z, 0.0, flat.x) * right + Vec3::Y * up + flat * ahead;
    }
    /// Slide the picture: right and up in parts of its height.
    pub fn slide(&mut self, x: f32, y: f32, aspect: f32) {
        let (f, k) = (self.want.dir(), 2.0 * self.want.dist * (fov(self.lens, aspect).to_radians() * 0.5).tan());
        let r = f.cross(Vec3::Y).normalize_or_zero();
        self.want.at += r * (x * k) + r.cross(f) * (y * k);
    }
    pub fn nearer(&mut self, k: f32) { self.want.dist = (self.want.dist * k).clamp(0.7, 40.0); }
    /// Go to a well-known angle at once: from the front, the side, the back, down at a wheel, from far with a long lens, from above.
    /// Asking again shows the other side.
    pub fn angle(&mut self, k: usize, g: &Game, st: (Vec3, f32), spec: &CarSpec, roomy: bool, shape: f32) {
        self.side = -self.side;
        let (car, yaw) = st;
        let (a, up, dist, lens, drop) = [(0.62, 0.05, 6.2, 44.0, 0.02), (1.52, 0.03, 7.6, 47.0, 0.0), (2.62, 0.07, 6.2, 44.0, 0.04), (0.80, 0.03, 1.9, 50.0, 0.30), (0.42, 0.045, 19.0, 135.0, 0.0), (2.2, 1.12, 9.5, 40.0, 0.2)][k.min(5)];
        let mut at = car - Vec3::Y * drop;
        if k == 3 { at += vec3(yaw.cos(), 0.0, yaw.sin()) * (spec.axles[0] - 0.15) + vec3(-yaw.sin(), 0.0, yaw.cos()) * spec.axles[2] * self.side; }
        let mut s = Stand { at, yaw: yaw + self.side * a + std::f32::consts::PI, pitch: -up, dist };
        // Between the barriers nothing is in the way, so come closer until the camera is there, and widen the lens to match.
        let inside = |s: &Stand| { let e = s.eye(); if !roomy { return e.x > hall::BACK + 0.5 && e.x < hall::FRONT - 0.4 && e.z.abs() < hall::HALF - 0.5; } let (l, lat) = g.track.project(e.x, e.z, g.car.s); lat.abs() < g.track.at(l).hw - 0.3 };
        while !inside(&s) && s.dist > if roomy { 0.72 } else { 0.45 } * dist { s.dist *= 0.96; }
        // No room on this side: look over the wall instead of into it.
        if roomy && !inside(&s) { s.pitch = s.pitch.min(-0.20); }
        self.want = s;
        self.now = self.want;
        // An upright picture is narrower than the car is long, so take in more.
        self.lens = (lens * (s.dist / dist).powf(1.35) * if k == 3 { 1.0 } else { shape.clamp(0.5, 1.0) }).max(14.0);
        self.roll = 0.0;
    }

    /// Where the camera ends up: near what it was told, but never underground, inside a car or behind the houses.
    fn frame(&mut self, g: &Game, st: &Stage, dt: f32, aspect: f32) -> Camera {
        let car = middle(g, st);
        let off = self.want.at - car;
        self.want.at = car + off.clamp_length_max(ROAM * 0.6);
        let k = 1.0 - (-15.0 * dt).exp();
        let (n, w) = (&mut self.now, &self.want);
        n.at = lerp3(n.at, w.at, k); n.yaw += (w.yaw - n.yaw) * k; n.pitch += (w.pitch - n.pitch) * k; n.dist += (w.dist - n.dist) * k;
        if (n.at - w.at).length() < 1e-3 && (n.yaw - w.yaw).abs() < 2e-4 && (n.pitch - w.pitch).abs() < 2e-4 && (n.dist - w.dist).abs() < 1e-3 { *n = *w; }
        let mut eye = n.eye();
        if st.garage.is_some() {
            eye = eye.clamp(vec3(hall::BACK + 0.5, hall::FLOOR + 0.14, -hall::HALF + 0.5), vec3(hall::FRONT - 0.4, hall::FLOOR + hall::RING - 0.3, hall::HALF - 0.5));
            for i in 0..afterglow_core::meta::CARS.len() { if if i == st.garage.as_ref().unwrap().car { self.car } else { self.others } { eye = outside(eye, hall::spot(i as f32), 0.0, vec3(2.45, 1.45, 1.05)); } }
        } else {
            let to = eye - car;
            eye = car + to.clamp_length_max(ROAM);
            let (p, yaw) = g.pose();
            if self.car { eye = outside(eye, p, yaw, vec3(2.45, 1.45, 1.05)); }
            if self.others { for t in &g.traffic { let r = t.rigid(); eye = outside(eye, r.c - Vec3::Y * r.h.y, t.yaw, vec3(r.h.x, r.h.y * 2.0, r.h.z)); } }
            let (s, lat) = g.track.project(eye.x, eye.z, g.car.s);
            let q = g.track.at(s);
            // How far past the barrier there is still something to stand on, or at least nothing in the way.
            let past = if q.tunnel { 0.55 } else { 1.5 * q.weight(Region::City) + 12.0 * (1.0 - q.weight(Region::City)) };
            let lim = q.hw + past;
            if lat.abs() > lim { eye += q.right() * (lat.signum() * lim - lat); }
            let y = afterglow_core::world::height(&g.track, eye.x, eye.z);
            eye.y = eye.y.max(y + 0.16);
            let roof = if q.tunnel { let x = (lat.abs().min(lim) / (q.hw + 0.88)).min(0.98); q.p.y + 3.0 + 4.0 * (1.0 - x * x).sqrt() } else { q.p.y + 30.0 };
            eye.y = eye.y.min(roof - 0.2);
        }
        let mut cam = st.cam;
        (cam.pos, cam.look, cam.fov, cam.roll) = (eye, n.at, fov(self.lens, aspect), self.roll);
        cam
    }

    /// The distance in focus: what the player tapped, or the side of the car that faces the camera.
    pub fn sharp(&self, g: &Game, st: &Stage) -> f32 {
        if let Some(d) = self.focus { return d.max(0.4); }
        let (p, yaw) = place(g, st);
        let f = (st.cam.look - st.cam.pos).normalize();
        let (s, c) = yaw.sin_cos();
        let e = st.cam.pos - p;
        let own = vec3(e.x * c + e.z * s, e.y, e.z * c - e.x * s).clamp(vec3(-2.0, 0.2, -0.80), vec3(2.0, 0.9, 0.80));
        let q = p + vec3(own.x * c - own.z * s, own.y, own.x * s + own.z * c);
        ((q - st.cam.pos).dot(f) + 0.12).max(0.4)
    }

    /// Everything `post.wgsl` wants to know, in the order of `Look` from `f` on.
    pub fn sheet(&self, g: &Game, st: &Stage, spec: &CarSpec, origin: Vec3, out: (u32, u32), shot: u32) -> [Vec4; 16] {
        let aspect = out.0 as f32 / out.1 as f32;
        let tall = if aspect >= 1.0 { FILM / aspect } else { FILM };
        let at = self.sharp(g, st);
        // Thin lens: how wide a point at some distance is spread on the film, from half the width in pixels.
        let f = self.lens;
        let spread = f * f / self.stop * at / (1000.0 * at - f).max(1.0) / tall * 0.5 * out.1 as f32;
        let (p, yaw) = place(g, st);
        let c = st.garage.as_ref().map_or(&g.car, |h| &h.parked);
        let indoors = st.garage.is_some();
        let open = if indoors { 0.0 } else { self.shutter };
        let v = vec3(g.car.vdir.cos(), 0.0, g.car.vdir.sin()) * g.car.speed;
        let base = glam::Mat4::from_translation(p) * glam::Mat4::from_quat(glam::Quat::from_rotation_arc(Vec3::Y, c.up)) * glam::Mat4::from_rotation_y(-yaw);
        let [a, b, t, u] = spec.axles;
        let mut o = [Vec4::ZERO; 16];
        let m = &self.film;
        o[0] = vec4(at, spread, smooth(2.0, 5.6, self.stop), open);
        o[1] = vec4(self.contrast, self.strength, 0.075 * out.1 as f32, 1.0);
        for i in 0..3 { o[2 + i] = vec4(m.mix[i][0], m.mix[i][1], m.mix[i][2], m.low[i]); }
        o[5] = m.high.extend(m.contrast);
        o[6] = v.extend(m.fade);
        o[7] = vec4(self.art as u8 as f32, (p - st.cam.pos).dot((st.cam.look - st.cam.pos).normalize()) + 2.6, shot as f32, (self.car && !indoors) as u8 as f32);
        for (i, (x, z, front)) in [(a, -t, true), (a, t, true), (b, -u, false), (b, u, false)].into_iter().enumerate() {
            let hub = base * glam::Mat4::from_translation(vec3(x, 0.325, z)) * glam::Mat4::from_rotation_y(if front { -c.wheel_angle() } else { 0.0 });
            // Locked by the handbrake a wheel stands still; spinning on the throttle it runs ahead of the road.
            let turning = if front { g.car.speed / 0.325 } else if g.car.locked { 0.0 } else { g.car.speed / 0.325 * (1.0 + 0.5 * g.car.slide.min(1.0)) };
            o[8 + i] = (hub.w_axis.truncate() - origin).extend((turning * open).min(2.4));
            o[12 + i] = hub.transform_vector3(Vec3::Z * z.signum()).extend(0.0);
        }
        o
    }
    /// White balance as a gain on light.
    pub fn balance(&self) -> Vec3 { let k = self.warmth; vec3(1.0 + 0.22 * k, 1.0 + 0.015 * k, 1.0 - 0.26 * k) }
}

/// Vertical field of view for a focal length: the film lies the way the picture does.
pub fn fov(mm: f32, aspect: f32) -> f32 { (2.0 * (FILM * 0.5 / mm / aspect.max(1.0)).atan()).to_degrees() }
fn mm(fov: f32, aspect: f32) -> f32 { (FILM * 0.5 / aspect.max(1.0) / (fov.to_radians() * 0.5).tan()).clamp(14.0, 200.0) }
fn place(g: &Game, st: &Stage) -> (Vec3, f32) { st.garage.as_ref().map_or_else(|| g.pose(), |h| (h.centre(), 0.0)) }
fn middle(g: &Game, st: &Stage) -> Vec3 { place(g, st).0 + Vec3::Y * 0.62 }
/// Push `p` out of a box standing at `c`, through its nearest wall.
fn outside(p: Vec3, c: Vec3, yaw: f32, h: Vec3) -> Vec3 {
    let (s, k) = yaw.sin_cos();
    let d = p - c;
    let mut o = vec3(d.x * k + d.z * s, d.y, d.z * k - d.x * s);
    let gap = vec3(h.x + 0.2 - o.x.abs(), h.y + 0.2 - o.y, h.z + 0.2 - o.z.abs());
    if gap.min_element() <= 0.0 || o.y < -0.5 { return p; }
    if gap.y < gap.x.min(gap.z) { o.y += gap.y; } else if gap.x < gap.z { o.x += gap.x * o.x.signum(); } else { o.z += gap.z * o.z.signum(); }
    c + vec3(o.x * k - o.z * s, o.y, o.x * s + o.z * k)
}

impl Stage {
    /// Stop the world and take the camera off its mount.
    pub fn aim(&mut self, g: &Game) { if self.photo.is_none() { self.photo = Some(Photo::new(g, self)); } }
    /// Put everything back as it was.
    pub fn lower(&mut self, g: &mut Game) {
        let Some(p) = self.photo.take() else { return };
        let w = *p.was;
        *g = w.g;
        (self.fx, self.director, self.cam, self.held, self.time) = (w.fx, w.director, w.cam, w.held, w.time);
        (self.lens, self.jolt, self.focus, self.slow, self.rush) = (w.lens, w.jolt, w.focus, w.slow, w.rush);
        self.fx.relay();
    }
    /// Another sky: none is the weather there was.
    pub fn sky(&mut self, g: &mut Game, front: Option<Front>) {
        let Some(p) = &mut self.photo else { return };
        if self.garage.is_some() || p.weather == front { return; }
        p.weather = front;
        p.rev += 1;
        g.climate = p.was.g.climate.clone();
        if let Some(f) = front { g.climate.set(f, 1e9); g.climate.settle(); }
        self.director.jump();
    }
    /// Show the run `back` steps earlier. `base` is the game at step `from`, and `input` what was pressed at any step; `end` is the latest.
    pub fn earlier(&mut self, g: &mut Game, base: &Game, from: usize, end: usize, back: usize, input: impl Fn(usize) -> Input) {
        let Some(mut p) = self.photo.take() else { return };
        let to = end.saturating_sub(back).max(from);
        let moved = g.pose().0;
        if back == 0 { *g = p.was.g.clone(); self.fx = p.was.fx.clone(); self.fx.relay(); self.time = p.was.time; } else {
            *g = base.clone();
            let mut step = from;
            while step + RUN_UP < to { g.tick(input(step)); step += 1; }
            g.events.clear();
            self.fx.clear();
            self.time = p.was.time - (end - step) as f32 / 120.0;
            let (held, slow) = (self.held.take(), self.slow);
            while step < to {
                // Marks only need every other frame; the smoke that is still in the air wants them all.
                let dt = if to - step > 240 { 1.0 / 30.0 } else { 1.0 / 60.0 };
                g.update_with(dt, |_| { step += 1; input(step - 1) });
                for e in std::mem::take(&mut g.events) { self.fx.event(&e, g); }
                self.time += dt;
                self.look = self.director.update(g, &self.air, dt);
                self.fx.update(g, self.cam.pos, self.time, dt, &self.look);
            }
            (self.held, self.slow) = (held, slow);
        }
        if let Some(f) = p.weather { g.climate.set(f, 1e9); g.climate.settle(); }
        self.director.jump();
        // The camera goes along with the car.
        let d = g.pose().0 - moved;
        p.want.at += d; p.now.at += d;
        p.rev += 1;
        self.photo = Some(p);
    }
    /// One frame with the world standing still. Returns nothing new to hear.
    pub(crate) fn pose(&mut self, g: &Game, dt: f32, aspect: f32) {
        const STILL: f32 = 1e-5;
        let mut p = self.photo.take().unwrap();
        if self.garage.is_some() { self.look = self.director.indoors(&self.air); } else {
            self.world.update(&g.track, g.car.s, 3);
            (self.director.hold, self.director.az) = (p.sun, p.az);
            self.look = self.director.update(g, &self.air, STILL);
            self.look = Look { flash: 0.0, ..self.look };
        }
        self.cam = p.frame(g, self, dt, aspect);
        self.lens = if self.director.tunnel > 0.5 { 0.0 } else { self.look.rain * p.drops };
        (self.jolt, self.rush, self.focus) = (0.0, 0.0, 0.0);
        if p.seen != (p.rev, self.cam.pos) {
            p.seen = (p.rev, self.cam.pos);
            // Drops between the lens and the car would be smeared into flat patches by the shutter.
            let clear = (g.pose().0 - self.cam.pos).length() * (p.lens / 32.0).clamp(0.8, 1.4);
            self.fx.update_(g, self.cam.pos, self.time, STILL, &self.look, clear.clamp(6.0, 28.0));
            if !p.smoke || !p.car { self.fx.hide(p.smoke); }
        }
        self.photo = Some(p);
    }
}
