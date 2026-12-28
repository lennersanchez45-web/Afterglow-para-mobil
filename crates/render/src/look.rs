//! Light script: sun height, weather and mood -> sky, sun, haze and exposure. Colours are solved by `atmo`, not painted.
use crate::atmo::{self, Atmo};
use afterglow_core::game::*;
use afterglow_core::math::*;
use afterglow_core::track::*;
use glam::{vec3, Mat4, Quat, Vec2, Vec3};

const fn v(x: f32, y: f32, z: f32) -> Vec3 { Vec3::new(x, y, z) }
/// Sunlight above the atmosphere, in scene units. Everything else in the sky follows from it.
pub const SUN: f32 = 24.0;

#[derive(Clone, Copy, Default)]
pub struct Look {
    pub sun: Vec3, pub light: Vec3, pub light_col: Vec3, pub is_sun: f32, pub disc: f32, pub zen: Vec3, pub mid: Vec3, pub hor: Vec3, pub glow: Vec3, pub lit: Vec3, pub dark: Vec3, pub stars: f32, pub cover: f32,
    pub night: f32, pub wet: f32, pub rain: f32, pub mist: f32, pub fog: Vec3, pub tint: Vec3, pub sat: f32, pub lift: Vec3, pub bias: f32,
    pub atm: Vec3, pub night_lo: Vec3, pub night_hi: Vec3, pub haze_km: f32, pub cirrus: f32, pub cloud_dir: Vec3, pub rays: f32,
    /// Golden hour 0..1, and how brightly sunlit air shows against the shade.
    pub gold: f32, pub beam: f32,
    /// Standing water, extra gusts, lightning strength, and where the bolt stands (bearing, shape; shape 0 = none).
    pub pools: f32, pub gust: f32, pub flash: f32, pub bolt: (f32, f32),
}

/// Smoothed presentation state that turns simulation values into a `Look`.
#[derive(Clone, Copy)]
pub struct Director { pub elev: f32, wet: f32, pools: f32, rain: f32, storm: f32, cloud: f32, mist: f32, urban: f32, pub flash: f32, pub tunnel: f32, bolt: (f32, f32, f32), strike: f32, first: bool,
    /// For photos: the sun held at this height, and its bearing.
    pub hold: Option<f32>, pub az: f32 }
impl Default for Director {
    fn default() -> Self { Director { elev: 8.0, wet: 0.0, pools: 0.0, rain: 0.0, storm: 0.0, cloud: 0.0, mist: 0.0, urban: 0.0, flash: 0.0, tunnel: 0.0, bolt: (0.0, 0.0, 0.0), strike: 9.0, first: true, hold: None, az: 0.10 } }
}
impl Director {
    /// Go to the new state at once instead of easing over to it.
    pub fn jump(&mut self) { self.first = true; }
    pub fn strike(&mut self, b: &afterglow_core::climate::Bolt) { self.bolt = (b.bearing, b.seed, 1.0 / (0.6 + 0.35 * b.km)); self.strike = 0.0; }
    pub fn update(&mut self, g: &Game, air: &Atmo, dt: f32) -> Look {
        let q = g.track.at(g.car.s);
        let ahead = g.track.at(g.car.s + 40.0);
        let (mut lo, mut hi) = (0.0, 0.0);
        for r in Region::ALL { let w = ahead.weight(r); let (a, b) = r.sun_range(); lo += a * w; hi += b * w; }
        let c = &g.climate;
        let t = |x: &mut f32, to: f32, rate: f32| *x = if self.first { to } else { damp(*x, to, rate, dt) };
        t(&mut self.elev, lerp(lerp(lo, hi, g.glow.powf(0.85)), 4.4, smooth(0.0, 1.0, g.gold)), 0.9);
        if let Some(e) = self.hold { self.elev = e; }
        (self.rain, self.storm, self.cloud) = (c.rain, c.storm, c.cloud);
        // City streets are washed every night: they never dry out completely.
        let damp_street = 0.62 * ahead.weight(Region::City) + 0.25 * ahead.weight(Region::Bridge);
        t(&mut self.wet, c.wet.max(damp_street), 1.2);
        t(&mut self.pools, c.pools.max(0.80 * ahead.weight(Region::City)), 1.2);
        // Fog lies in banks: thick in some stretches, thin in others.
        t(&mut self.mist, c.mist * (0.45 + 1.0 * smooth(0.36, 0.66, fbm(g.car.s * 0.0042 + (g.track.seed % 89) as f32, 5.5, 2))), 0.8);
        self.strike += dt;
        t(&mut self.urban, ahead.weight(Region::City) + 0.6 * ahead.weight(Region::Bridge), 0.5);
        t(&mut self.tunnel, if q.tunnel { 1.0 } else { 0.0 }, 5.0);
        self.flash = damp(self.flash, 0.0, 5.0, dt);
        // A strike is several strokes down the same channel, fractions of a second apart.
        let stroke = |t0: f32, a: f32, k: f32| if self.strike > t0 { a * (-(self.strike - t0) * k).exp() } else { 0.0 };
        let lightning = self.bolt.2 * (stroke(0.0, 1.0, 16.0) + stroke(0.11, 0.75, 13.0) + stroke(0.24, 0.55, 7.0));
        self.first = false;
        let mut l = self.look(g.mood, air);
        l.flash = self.flash + if lightning > 0.004 { lightning } else { 0.0 } * (1.0 - self.tunnel);
        l.bolt = (self.bolt.0, if self.strike < 0.55 { self.bolt.1 } else { 0.0 });
        l
    }

    /// The light in the garage: a clear evening, always the same quarter of an hour before the sun goes down.
    pub fn indoors(&mut self, air: &Atmo) -> Look {
        *self = Director { elev: 1.7, cloud: 0.06, first: false, ..Director::default() };
        let l = self.look(Mood::Amber, air);
        Look { mist: 0.0006, light_col: l.light_col * 0.6, bias: l.bias - 0.40, gold: l.gold * 0.5, ..l }
    }

    pub fn look(&self, mood: Mood, air: &Atmo) -> Look {
        let e = self.elev.clamp(-9.0, 24.0);
        // Moods bend the light a little and change the cloudscape; they never replace the physics.
        let (tint, sun_t, sat, cover, cirrus) = match mood {
            Mood::Amber => (Vec3::ONE, Vec3::ONE, 1.0, 0.44, 0.8),
            Mood::Rose => (v(1.05, 0.96, 1.04), v(1.0, 0.96, 1.02), 1.0, 0.56, 1.0),
            Mood::Ember => (v(1.06, 0.98, 0.90), v(1.02, 0.96, 0.89), 1.0, 0.36, 1.1),
            Mood::Pearl => (v(0.98, 1.0, 1.02), v(0.97, 1.0, 1.05), 0.92, 0.70, 0.5),
            Mood::Violet => (v(1.03, 0.95, 1.08), v(1.0, 0.96, 1.04), 1.0, 0.50, 1.0),
        };
        let cover = (cover + 0.52 * self.cloud).clamp(0.2, 1.0);
        let night = 1.0 - smooth(-4.5, 2.0, e);
        // City glow stains the low sky once the sun is gone.
        let sodium = v(0.17, 0.085, 0.10) * self.urban * night;
        let az = self.az;
        let (sy, cy) = (e.to_radians().sin(), e.to_radians().cos());
        let sun = vec3(cy * az.cos(), sy, cy * az.sin());
        let clear = 1.0 - 0.72 * self.cloud - 0.16 * self.storm;
        // The last quarter of an hour: the sun a few degrees up, nothing in front of it.
        let gold = smooth(-2.6, 0.8, e) * (1.0 - smooth(5.5, 11.5, e)) * (1.0 - self.cloud).powf(1.5);
        let sun_t = sun_t * SUN;
        let atm = tint * lerp(1.0, 0.75, self.cloud) * (1.0 - 0.45 * self.storm);
        let (night_lo, night_hi) = (v(0.030, 0.034, 0.066) * night + sodium, v(0.0060, 0.0105, 0.030) * night + sodium * 0.10);
        let sky = |d: Vec3| { let c = air.sky(d, sun) * atm * SUN + night_lo * (-d.y * 5.0).exp() + night_hi * (1.0 - 0.55 * (-d.y * 3.0).exp()); let g = c.dot(v(0.3, 0.55, 0.15)); lerp3(c, lerp3(Vec3::splat(g), v(0.80, 0.98, 1.22) * g, self.storm), 0.50 * self.cloud + 0.38 * self.storm) };
        let ring = |el: f32| { let (s, c) = el.to_radians().sin_cos(); (0..5).map(|i| { let a = az + (i as f32 + 0.5) * 0.628; sky(vec3(c * a.cos(), s, c * a.sin())) }).fold(Vec3::ZERO, |a, b| a + b) / 5.0 };
        let (zen, mid, hor) = (sky(vec3(0.0, 0.94, 0.34)), ring(28.0), ring(4.0));
        // Low sun: keep the warmth but stop short of pure red, as a camera's white balance would.
        let ease = |c: Vec3| { let l = c.dot(v(0.35, 0.5, 0.15)); lerp3(c, v(1.62, 0.80, 0.42) * l, 0.62 * smooth(5.0, -1.0, e)) };
        let direct = ease(air.trans(atmo::RG + 0.05, sy) * sun_t);
        let moon_i = smooth(-1.6, -5.0, e);
        // The last sliver of sun keeps the road readable while the sky takes over.
        let (light, col, is_sun) = if e > -1.4 { (vec3(cy * az.cos(), sy.max(0.035), cy * az.sin()).normalize(), direct.max(v(1.7, 0.56, 0.17) * smooth(-1.4, 0.6, e)) * clear * (1.0 - 0.2 * self.mist), 1.0) } else { (vec3(0.42, 0.62, 0.66).normalize(), v(0.26, 0.36, 0.66) * moon_i * (1.0 - 0.6 * self.cloud), 0.0) };
        // Clouds stand two kilometres up and catch the sun for minutes after it has left the road.
        let high = ease(air.trans(atmo::RG + 2.4, sy) * sun_t) * lerp(0.72, 1.0, smooth(-2.0, 4.0, e));
        let moon = v(0.10, 0.14, 0.26) * moon_i;
        let cloud_dir = if e > -3.0 { sun } else { light };
        let amb = zen * 0.45 + mid * 0.40 + hor * 0.30;
        let disc_c = direct / direct.max_element().max(1e-3);
        Look {
            sun, light, light_col: col, is_sun, disc: 160.0 * smooth(-1.6, 0.2, e) * clear, zen, mid, hor, glow: disc_c, lit: high * lerp(1.0, 0.5, self.cloud) + moon, dark: amb * lerp(0.95, 0.60, self.cloud) * (1.0 - 0.25 * self.storm) + sodium * 0.7,
            stars: 1.6 * smooth(-0.5, -6.0, e) * (1.0 - self.cloud) * (1.0 - 0.6 * self.urban), cover, night, wet: self.wet, rain: self.rain * (1.0 - self.tunnel), mist: 0.00055 + 0.0042 * self.mist + 0.0011 * self.rain + 0.0009 * self.storm + 0.0008 * gold, fog: hor * 0.9 + mid * 0.1,
            tint: Vec3::ONE, sat: sat * (1.0 - 0.14 * self.storm) * lerp(1.0, 1.06, self.urban * night) * (1.0 + 0.16 * gold), lift: v(0.0015, 0.0015, 0.0025) + v(0.0, 0.0008, 0.0035) * gold, bias: 0.24 + 0.10 * night + 0.30 * gold,
            atm, night_lo, night_hi, haze_km: 0.028 + 0.06 * self.mist, cirrus: cirrus * (1.0 - 0.8 * self.cloud), cloud_dir, rays: smooth(-2.0, 1.0, e) * clear, gold, beam: 1.25 + 3.6 * (1.0 - smooth(9.0, 20.0, e)) * (1.0 - 0.6 * self.mist) * clear, pools: self.pools, gust: 0.35 * self.rain + 1.5 * self.storm, flash: 0.0, bolt: (0.0, 0.0),
        }
    }
}

#[derive(Clone, Copy)]
pub struct Camera { pub pos: Vec3, pub look: Vec3, pub fov: f32, pub roll: f32, zoom: f32, yaw: f32, side: f32, shake: f32, dist: f32, first: bool, pub orbit: Option<f32>, /// Orbit framing: distance, height, field of view, aim height, aim sideways, background softness.
    pub photo: [f32; 6],
    /// A camera on a stand: eye and target as distance along the road, to the right and up from the car, then the lens angle.
    pub stand: Option<[f32; 7]>,
    /// Where the player likes to sit: 0 behind the car, 1 close and low, 2 far and high, 3 on the bonnet.
    pub view: u8, seat: [f32; 4], turn: f32, pub free: f32, pub free_y: f32 }
/// How far back and how high each view is, what height it aims at, and how much wider its lens is.
const SEATS: [[f32; 4]; 4] = [[0.0, 1.78, 0.95, 0.0], [-1.1, 1.30, 0.98, 5.0], [3.1, 3.35, 0.85, -5.0], [0.0, 1.78, 0.95, 0.0]];
/// The eye on the bonnet of each car (by engine voice), from the middle of the car: forwards and up. Just ahead of the windscreen.
const BONNET: [Vec2; 6] = [Vec2::new(0.62, 1.15), Vec2::new(0.55, 1.14), Vec2::new(0.62, 1.13), Vec2::new(0.95, 1.18), Vec2::new(0.45, 1.10), Vec2::new(0.92, 1.18)];
/// Where the body of a car is, leaning and diving on its springs. Its own +x points forwards.
pub fn body(c: &afterglow_core::Car, p: Vec3, yaw: f32) -> Mat4 {
    Mat4::from_translation(p + Vec3::Y * c.heave) * Mat4::from_quat(Quat::from_rotation_arc(Vec3::Y, c.up)) * Mat4::from_rotation_y(-yaw) * Mat4::from_translation(Vec3::Y * 0.42) * Mat4::from_rotation_x(c.roll) * Mat4::from_rotation_z(c.pitch) * Mat4::from_translation(Vec3::Y * -0.42)
}
impl Default for Camera {
    fn default() -> Self { Camera { pos: Vec3::ZERO, look: Vec3::X, fov: 55.0, roll: 0.0, zoom: 55.0, yaw: 0.0, side: 0.0, shake: 0.0, dist: 5.6, first: true, orbit: None, photo: [5.4, 1.25, 42.0, 0.55, 0.0, 1.0], stand: None, view: 0, seat: SEATS[0], turn: 0.0, free: 0.0, free_y: 0.0 } }
}
impl Camera {
    pub fn kick(&mut self, a: f32) { self.shake = (self.shake + a).min(1.2); }
    pub fn cut(&mut self) { self.first = true; }
    pub fn update(&mut self, g: &Game, time: f32, dt: f32, aspect: f32) {
        let (p, yaw) = g.pose();
        let c = &g.car;
        let ahead = g.track.at(c.s + 16.0 + c.speed * 0.42);
        // Follow the direction of travel, leaning a little into the slide so the flank of the car shows.
        // While the car goes right round the camera just keeps following the road.
        let slip = if c.spun { 0.0 } else { c.slip };
        let want = c.vdir + slip * 0.16 + wrap_angle(ahead.h - c.vdir) * 0.28;
        if self.first { self.yaw = want; self.side = 0.0; }
        self.yaw += wrap_angle(want - self.yaw) * (1.0 - (-5.2 * dt).exp());
        self.side = damp(self.side, -slip * 1.25, 3.2, dt);
        let sp = (c.speed / 45.0).clamp(0.0, 1.3);
        self.dist = damp(self.dist, 5.35 + 0.95 * sp + c.boost * 0.10 - 0.5 * (c.held * 1.6).min(1.0), 3.0, dt);
        let wide = (aspect / 1.6).clamp(0.45, 1.0);
        let fov = (48.0 + 19.0 * sp * sp + c.boost * 1.0) + (1.0 - wide) * 26.0;
        self.zoom = if self.first { fov } else { damp(self.zoom, fov, 3.5, dt) };
        self.fov = self.zoom;
        // Changing seats is one smooth move, except onto the bonnet and back.
        let seat = SEATS[self.view as usize % 4];
        for i in 0..4 { self.seat[i] = if self.first { seat[i] } else { damp(self.seat[i], seat[i], 7.0, dt) }; }
        let [back, high, aim_y, lens] = self.seat;
        let f = dir(self.yaw);
        let r = Vec3::new(-f.y, 0.0, f.x);
        let fa = self.yaw + self.free; let ff = dir(fa); let mut eye = p - Vec3::new(ff.x, 0.0, ff.y) * (self.dist + back) + r * self.side + Vec3::Y * (high + self.free_y);
        if let Some(o) = self.orbit {
            let a = c.yaw + o;
            let [d, h, fv, ..] = self.photo;
            eye = p + Vec3::new(a.cos() * d, h + 0.28 * h * (o * 0.7).sin(), a.sin() * d);
            self.fov = fv + (1.0 - wide) * 26.0;
        }
        // Stay between the barriers, and never sink into the road.
        let (s, l) = g.track.project(eye.x, eye.z, c.s - self.dist - back);
        let q = g.track.at(s);
        let lim = q.hw - 0.35;
        if l.abs() > lim { eye += q.right() * (l.signum() * lim - l); }
        eye.y = eye.y.max(q.p.y + if self.orbit.is_some() { 0.22 } else { 0.6 });
        self.shake = damp(self.shake, 0.0, 5.5, dt);
        let k = self.shake * self.shake * 0.62 + 0.007 * sp.powi(3) + if c.drifting { 0.004 + 0.0003 * c.slide } else { 0.0 } + 0.002 * c.boost;
        let n = |s: f32| (vnoise(time * 17.0, s) - 0.5) * 2.0;
        eye += r * n(1.0) * k + Vec3::Y * n(5.0) * k;
        let aim = p + Vec3::new(f.x, 0.0, f.y) * 7.0 + Vec3::Y * aim_y + r * self.side * 0.12;
        let aim = if self.free.abs() > 0.02 { p + Vec3::Y * aim_y } else { lerp3(aim, ahead.p + Vec3::Y * 1.2, 0.18) };
        // A jolt turns the head as well as moving it.
        let aim = aim + (r * n(13.0) + Vec3::Y * n(21.0)) * k * 2.2;
        self.look = if let Some(o) = self.orbit { let a = c.yaw + o; p + Vec3::Y * self.photo[3] + Vec3::new(-a.sin(), 0.0, a.cos()) * self.photo[4] } else { aim };
        self.pos = if self.first { eye } else { Vec3::new(eye.x, damp(self.pos.y, eye.y, 14.0, dt), eye.z) };
        self.roll = damp(self.roll, slip * 0.055 + n(9.0) * k * 0.9, 7.0, dt);
        if self.orbit.is_none() { self.fov += lens; }
        if self.view == 3 && self.orbit.is_none() {
            // Bolted to the bonnet, but the head turns towards where the car is going: in a slide that is out of the side window.
            let want = if c.spun { 0.0 } else { wrap_angle(c.vdir - yaw).clamp(-1.3, 1.3) * 0.66 + wrap_angle(ahead.h - c.vdir) * 0.12 };
            self.turn = if self.first { want } else { damp(self.turn, want, 7.5, dt) };
            let b = body(c, p, yaw);
            let up = lerp3(b.transform_vector3(Vec3::Y), Vec3::Y, 0.5).normalize();
            let eye = b.transform_point3(BONNET[c.tuning.voice as usize % 6].extend(0.0)) + (r * n(1.0) + Vec3::Y * n(5.0)) * k * 0.25;
            let h = dir(yaw + self.turn);
            let f = Vec3::new(h.x, 0.0, h.y);
            let f = (f - up * f.dot(up)).normalize();
            self.pos = eye;
            self.look = eye + f * 10.0 - Vec3::Y * 0.45 + (r * n(13.0) + Vec3::Y * n(21.0)) * k * 0.8;
            self.fov += 5.0;
            self.roll = up.dot(f.cross(Vec3::Y)).clamp(-0.2, 0.2) * 0.8 + n(9.0) * k * 0.4;
        }
        self.first = false;
        if let Some(v) = self.stand { let at = |a: f32, l: f32, y: f32| g.track.at(c.s + a).at(l, y); (self.pos, self.look, self.fov, self.roll) = (at(v[0], v[1], v[2]), at(v[3], v[4], v[5]), v[6], 0.0); }
    }
}
