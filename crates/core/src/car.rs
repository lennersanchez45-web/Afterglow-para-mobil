//! Drift car: single-track model with saturating tyres, load transfer, wheelspin and tyre heat.
//!
//! Real drifting is an unstable equilibrium: drive torque saturates the rear tyres while the fronts countersteer.
//! `Car::step` integrates those forces. A virtual driver turns the player's intent (how deep, which way) into the
//! rapid steering and throttle corrections a real driver makes; `assist` sets how much path-keeping it adds.
//! Tyre grip is scaled up (`GS`) so corners fit a phone-sized reaction time at motorway speed.
use crate::math::*;
use crate::solid::Rigid;
use crate::track::Track;
use glam::Vec3;

const M: f32 = 1180.0;
const IZ: f32 = 1500.0;
/// Axle distances from the centre of mass, and its height.
const A: f32 = 1.27;
const B: f32 = 1.27;
const HCG: f32 = 0.46;
const GS: f32 = 1.95;
const G: f32 = 9.81 * GS;
const SUB: usize = 4;
pub const WHEEL_R: f32 = 0.318;

#[derive(Clone, Copy, Default, Debug)]
pub struct Input {
    /// -1 left .. 1 right
    pub steer: f32,
    /// The brake kick: a stab throws the weight on the nose, the light tail steps out the way the wheel points.
    /// Kept on it becomes the handbrake: the rear wheels stop dead, lose their hold sideways and drag the car down
    /// while the fronts still roll and steer. Let go and the engine spins them up again.
    pub kick: bool,
    /// Foot brake, 0 .. 1.
    pub brake: f32,
    /// Throttle, 0 .. 1. Nothing moves the car but this; off it, the engine and the air slow it down.
    pub gas: f32,
    /// Nitro: burns for as long as it is held and there is any left.
    pub nitro: bool,
}
#[derive(Clone, Copy, Debug)]
pub struct Tuning {
    /// Lateral acceleration the driver will use without sliding, m/s^2.
    pub grip: f32,
    /// Lateral acceleration asked for at the shallowest and deepest slip angle.
    pub drift_lo: f32,
    pub drift_hi: f32,
    pub slip_min: f32,
    pub slip_max: f32,
    /// 0 = raw, 1 = the road does the steering.
    pub assist: f32,
    /// How quickly the nose answers: steering speed and bite. 1 = Alba.
    pub turn: f32,
    /// Yaw inertia: high feels planted and slow to swap sides, low feels nervous.
    pub inertia: f32,
    /// Seconds of counter-steer needed to throw it the other way.
    pub flick: f32,
    /// How sharply a brake kick breaks the tail loose, and how soon holding it goes too far.
    pub bite: f32,
    /// Drive: pull out of corners, wheelspin and top pace.
    pub power: f32,
    /// Suspension: body movement, and how fast it settles.
    pub roll: f32,
    pub stiff: f32,
    /// Weight in hits: heavy cars keep more speed.
    pub mass: f32,
    /// Gear length; short gearing shifts and pops more often.
    pub gearing: f32,
    /// Truck-style cruising, 0..1: steady fast driving keeps most of the sun (instead of only sliding feeding it) and pays a few points per metre. 0 is the pure drift game.
    pub cruise: f32,
    /// Engine character for the sound synthesiser.
    pub voice: Voice,
}
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Voice { Four, HighRev, Six, SixTurbo, Rotary, Eight }
impl Default for Tuning {
    fn default() -> Self {
        Tuning { grip: 20.0, drift_lo: 4.0, drift_hi: 31.0, slip_min: 0.28, slip_max: 0.92, assist: 0.45, turn: 1.0, inertia: 1.0, flick: 0.24, bite: 1.0, power: 1.0, roll: 1.0, stiff: 1.0, mass: 1.0, gearing: 1.0, cruise: 0.0, voice: Voice::Four }
    }
}
#[derive(Clone, Copy, Debug, Default)]
pub struct Contact {
    /// Speed into the barrier in m/s; 0 when not touching.
    pub impact: f32,
    pub side: f32,
}

#[derive(Clone, Debug)]
pub struct Car {
    pub pos: Vec3,
    pub yaw: f32,
    /// Direction of travel, and speed along it.
    pub vdir: f32,
    pub speed: f32,
    vx: f32,
    vy: f32,
    pub yaw_rate: f32,
    pub s: f32,
    pub lat: f32,
    /// Signed slip angle: positive = nose points right of travel.
    pub slip: f32,
    pub drift_dir: f32,
    pub drifting: bool,
    pub drift_time: f32,
    pub steer: f32,
    /// Front wheel angle.
    pub delta: f32,
    stab: f32,
    /// Seconds the brake has been kept down in one kick.
    pub held: f32,
    /// Rear wheels stopped by the handbrake.
    pub locked: bool,
    /// How much of the weight has been thrown on the nose: 0 level .. 1 the tail is light.
    pub nose: f32,
    /// Strength of this kick, and of the next: the springs need a moment to settle, so hammering the pedal does little.
    power: f32,
    fresh: f32,
    /// The angle the slide is heading for and how fast that is changing. Signed like `slip`, so swinging across is one motion.
    pub aim: f32,
    pub aim_v: f32,
    /// The angle that follows the bend the car is in. Wider than this it keeps opening, narrower it closes.
    pub sweet: f32,
    swing: f32,
    hooked: f32,
    crossed: bool,
    power_over: f32,
    /// How fast the path itself is turning, rad/s.
    bend: f32,
    /// Seconds since the slide began or changed sides.
    since: f32,
    /// Gone too far: the car is turning right round and nobody can stop it.
    pub spun: bool,
    /// Set for the one step in which that happens.
    pub spun_out: bool,
    armed: bool,
    /// What the nitro adds to the top speed right now, m/s.
    pub boost: f32,
    pub charge: f32,
    /// Nitro in the bottle, 0 .. 1. Only sliding fills it.
    pub nitro: f32,
    /// How hard it is burning, 0 .. 1.
    pub burn: f32,
    /// Set for one step when it lights, and when the bottle has just filled up.
    pub lit: bool,
    pub filled: bool,
    firing: bool,
    pub roll: f32,
    roll_v: f32,
    pub pitch: f32,
    pitch_v: f32,
    pub heave: f32,
    /// The slope of the road under the car, as its upward direction.
    pub up: Vec3,
    heave_v: f32,
    pub wheel: f32,
    pub rear_wheel: f32,
    /// Rear tyre surface speed, m/s.
    pub spin: f32,
    /// Rear tyre sliding speed (longitudinal and lateral), m/s: drives smoke, marks and squeal.
    pub slide: f32,
    pub front_slide: f32,
    /// 0 cold .. 1 smoking hot
    pub heat: f32,
    pub rpm: f32,
    pub gear: u32,
    pub shift: f32,
    pub throttle: f32,
    /// Seconds the brake lights stay lit.
    pub braking: f32,
    pub ax: f32,
    pub ay: f32,
    pub tuning: Tuning,
    was_drift: bool,
    /// Set for one step when the car swings to the other side / leaves a drift / spits flame / was flicked in.
    pub switched: bool,
    pub released: f32,
    pub backfire: f32,
    pub feint: bool,
    lean: f32,
    lean_age: f32,
    /// Road grip: 1 dry, lower in rain.
    pub surface: f32,
}

/// Beyond this angle the tail has overtaken the nose and the car goes round.
pub const SPIN: f32 = 1.20;

/// Normalised magic-formula curve: peaks at 1 near `peak` slip, settling to about `tail`.
fn tyre(slip: f32, peak: f32, tail: f32) -> f32 {
    let x = slip / peak;
    if x < 1.0 { x * (1.5 - 0.5 * x * x) } else { tail + (1.0 - tail) / (1.0 + 0.55 * (x - 1.0)) }
}

impl Car {
    pub fn new(track: &Track, s: f32) -> Self {
        let q = track.at(s);
        Car {
            pos: q.on(0.0), yaw: q.h, vdir: q.h, speed: 0.0, vx: 0.0, vy: 0.0, yaw_rate: 0.0, s, lat: 0.0, slip: 0.0, drift_dir: 0.0, drifting: false, drift_time: 0.0, steer: 0.0, delta: 0.0, stab: 0.0, held: 0.0, locked: false, nose: 0.0, power: 1.0, fresh: 1.0, aim: 0.0, aim_v: 0.0, sweet: 0.4, swing: 0.0, hooked: 0.0, crossed: false, power_over: 0.0, bend: 0.0, since: 9.0, spun: false, spun_out: false, armed: true,
            boost: 0.0, charge: 0.0, nitro: 0.0, burn: 0.0, lit: false, filled: false, firing: false, roll: 0.0, roll_v: 0.0, pitch: 0.0, pitch_v: 0.0, heave: 0.0, heave_v: 0.0, up: Vec3::Y, wheel: 0.0, rear_wheel: 0.0, spin: 24.0, slide: 0.0, front_slide: 0.0, heat: 0.15, rpm: 0.5, gear: 3, shift: 0.0, throttle: 1.0, braking: 0.0, ax: 0.0, ay: 0.0,
            tuning: Tuning::default(), was_drift: false, switched: false, released: 0.0, backfire: 0.0, feint: false, lean: 0.0, lean_age: 9.0, surface: 1.0,
        }
    }

    pub fn step(&mut self, dt: f32, inp: Input, track: &Track, target_speed: f32) -> Contact {
        let t = self.tuning;
        // --- nitro: a full bottle lasts just over three seconds, in one go or in stabs ---
        let fire = inp.nitro && !self.spun && inp.brake < 0.1 && self.nitro > if self.firing { 0.0 } else { 0.03 };
        self.lit = fire && !self.firing;
        self.firing = fire;
        if fire { self.nitro = (self.nitro - dt / 3.2).max(0.0); }
        // It hits at once and dies away a little slower.
        self.burn = damp(self.burn, if fire { 1.0 } else { 0.0 }, if fire { 11.0 } else { 4.5 }, dt);
        if !fire && self.burn < 0.01 { self.burn = 0.0; }
        self.boost = 14.0 * self.burn;
        let (gas, brake) = (if fire { 1.0 } else { inp.gas.clamp(0.0, 1.0) }, inp.brake.clamp(0.0, 1.0));
        // Hands take time. In a slide the wheel is wound on slowly, so a tap is a few degrees of correction and only a
        // held key gets to full lock; let go and it unwinds. Gripping, it answers at once.
        let want = inp.steer.clamp(-1.0, 1.0);
        let hands = match (self.drifting && !self.spun, want * self.steer < 0.0, want.abs() < 0.05) {
            (true, true, _) => 11.0, (true, _, true) => 6.0, (true, ..) => 3.4,
            (false, true, _) => 16.0, (false, _, true) => 9.0, (false, ..) => 8.5,
        };
        self.steer += (want - self.steer).clamp(-hands * dt, hands * dt);
        (self.switched, self.released, self.backfire, self.feint, self.spun_out) = (false, 0.0, 0.0, false, false);
        self.filled = false;
        let v = self.speed.max(4.0);
        let road = track.at(self.s + v * 0.10);
        let ahead = track.at(self.s + v * 0.55);

        // --- intent: enter, hold, switch and leave a drift ---
        // Remember which way the car was last loaded; flicking away first makes the entry sharper (feint).
        self.lean_age += dt;
        if self.ay.abs() > 4.5 && !self.drifting { self.lean = self.ay.signum(); self.lean_age = 0.0; }
        // However short the tap, the pads bite long enough to move the weight.
        let pressed = inp.kick && !self.was_drift;
        self.was_drift = inp.kick;
        if pressed && self.stab <= 0.0 { (self.stab, self.held, self.power, self.fresh) = (0.15, 0.0, self.fresh, 0.0); }
        if !inp.kick { self.armed = true; }
        self.stab = (self.stab - dt).max(0.0);
        self.fresh = (self.fresh + dt / 1.1).min(1.0);
        let kick = (inp.kick || self.stab > 0.0) && !self.spun;
        self.held = if kick { self.held + dt } else { 0.0 };
        self.locked = kick && inp.kick && self.held > 0.16;
        // Pulled on for good, even a hurried one bites in the end.
        if self.locked { self.power = (self.power + dt * 2.0).min(1.0); }
        self.nose = damp(self.nose, if self.locked { self.power * 0.8 } else if kick { self.power } else { 0.0 }, if kick { 15.0 } else { 8.0 }, dt);
        self.since += dt;
        // Flat out with the wheel hard over in the lower gears, the engine alone breaks the tail loose.
        let hard = (gas > 0.8 || fire) && brake < 0.1 && self.steer.abs() > 0.85 && self.speed > 7.0 && self.speed < 15.0 + 10.0 * t.power + 22.0 * self.burn;
        self.power_over = if hard && !self.drifting { self.power_over + dt * t.power } else { 0.0 };
        // The weight is forward and the tail is light: any steering now, even a moment after the pedal, sends it round.
        if !self.drifting && !self.spun && (self.nose > 0.4 || self.power_over > 0.40) && self.armed && self.speed > 7.0 {
            // With no steering, kick towards the coming bend: forgiving on touch screens.
            let d = if inp.steer.abs() > 0.2 { inp.steer.signum() } else if ahead.k.abs() > 0.004 { ahead.k.signum() } else { 0.0 };
            if d != 0.0 {
                self.drifting = true;
                self.drift_dir = d;
                (self.drift_time, self.since, self.swing, self.hooked, self.crossed) = (0.0, 0.0, 0.0, 0.0, false);
                (self.aim, self.aim_v, self.sweet) = (self.slip, 0.0, 0.4);
                self.feint = self.lean == -d && self.lean_age < 0.55;
                self.backfire = 0.7;
            }
        }
        if self.drifting && !self.spun {
            self.drift_time += dt;
            self.swing = (self.swing - dt).max(0.0);
            // A slide is a balance, not a place to rest: there is one angle that follows the bend, and the car falls away from
            // it to either side. The wheel is what holds it there.
            let side = if self.aim.abs() > 0.02 { self.aim.signum() } else { self.drift_dir };
            let x = self.aim.abs();
            let need = (road.k + ahead.k) * 0.5 * side * v * v;
            let share = ((need - t.drift_lo) / (t.drift_hi - t.drift_lo)).clamp(0.0, 1.0);
            self.sweet = damp(self.sweet, (0.12 + (t.slip_max - 0.12) * share).clamp(0.32, 0.66), 4.0, dt);
            let quick = t.turn.sqrt() / t.inertia.sqrt() * if self.surface < 0.9 { 0.92 } else { 1.0 };
            let falls = lerp(1.45, 0.95, (t.assist / 0.5).min(1.0)) * smooth(0.20, 0.65, self.since) * if self.surface < 0.9 { 1.15 } else { 1.0 };
            let u = self.steer * side;
            // Into the slide opens it, against it closes it. Leave it too late and there is less wheel left to save it with.
            let mut r = if u > 0.0 { quick } else { quick.sqrt() } * if u > 0.0 { u * if self.swing > 0.0 { 2.2 } else { lerp(1.05, 0.40, smooth(0.25, 0.65, x)) } } else { u * if self.locked { 1.15 } else { 1.55 + 1.0 * u.abs() } * (1.0 - 0.18 * smooth(0.85, SPIN, x)) };
            let off = (x - self.sweet).clamp(-0.24, 0.5);
            // There is no resting on the ridge either: from the very top it still tips one way or the other.
            r += falls * if off < 0.0 && self.swing > 0.0 { 0.0 } else { off + 0.04 * (off / 0.05).clamp(-1.0, 1.0) };
            // The throttle is the other half of the balance: power pushes the tail out, lifting lets it tuck back in.
            r += lerp(-0.62, 0.30, gas) * smooth(0.15, 0.55, self.since) - 0.55 * brake
                // The shove comes faster than the rears can take it.
                + 0.26 * self.burn;
            // Weight on the nose: the fronts bite, the tail floats out. Most of it comes from the stab itself.
            // It only ever opens a slide; it cannot stand in for the counter-steer.
            let way = if u < -0.3 { 0.0 } else { 1.0 };
            r += way * t.bite * self.nose * self.power * lerp(if self.lean == -side && self.lean_age < 0.8 { 2.2 } else { 1.85 }, 0.95, smooth(0.16, 0.36, self.held));
            self.aim_v = damp(self.aim_v, r * side, 10.0, dt);
            let was = self.aim;
            self.aim += self.aim_v * dt;
            // A knock or a slippery patch moves the car itself: the balance starts again from where it is.
            self.aim += (self.slip - self.aim) * (1.0 - (-1.5 * dt).exp());
            if was * self.aim < 0.0 && x > 0.0 && self.since > 0.2 {
                // The weight swings across and carries the tail with it.
                (self.swing, self.crossed, self.hooked) = (0.16 + 1.4 * (0.36 - t.flick), true, 0.0);
            }
            if self.aim.abs() > 0.02 { self.drift_dir = self.aim.signum(); }
            if self.crossed && self.slip * self.drift_dir > 0.22 { (self.crossed, self.switched, self.backfire, self.since) = (false, true, 0.5, 0.3); }
            // Straight enough for the tyres to hook up again, unless the wheel is still throwing it across.
            let thrown = self.steer.abs() > 0.35 && self.steer * self.aim_v > 0.0;
            self.hooked = if self.since > if kick { 0.6 } else { 0.35 } && self.slip.abs() < 0.14 && !thrown { self.hooked + dt } else { 0.0 };
            if self.hooked > 0.07 || self.speed < 5.0 {
                self.drifting = false;
                self.released = self.charge;
                self.charge = 0.0;
            }
            if self.slip.abs() > SPIN && self.slip * self.aim_v > -0.2 {
                self.drift_dir = self.slip.signum();
                (self.spun, self.spun_out, self.armed, self.charge) = (true, true, false, 0.0);
            }
        }
        let hold = self.drifting && !self.spun;
        let over = smooth(0.18, 1.15, self.held * t.bite);

        // --- the line the driver is aiming for ---
        let amt = ((self.slip.abs() - 0.12) / (t.slip_max - 0.12)).clamp(0.0, 1.0);
        let slide = self.slip.signum() * lerp(t.drift_lo, t.drift_hi, amt.powf(0.9)) * smooth(0.05, 0.22, self.slip.abs());
        // Gripping, the wheel asks for cornering force up to what the tyres have; at a crawl it is simply how far they turn.
        // Sliding, it still leans on the line a little.
        let grip = self.steer * lerp(t.grip * self.surface.sqrt(), 3.0, smooth(0.1, 0.4, self.slip.abs()));
        let mut k = slide / (v * v) + (grip / (v * v)).clamp(-0.16, 0.16);
        let herr = wrap_angle(road.h - self.vdir);
        let ideal = road.k + herr * 0.055 - self.lat * 0.0013 * if hold { 1.0 } else { 0.0 };
        // Hard on the brakes the whole car runs wide of that line.
        if kick { k *= 1.0 - 0.30 * over; }
        let same = if hold && ideal * self.drift_dir < 0.0 { 0.35 } else { 1.0 };
        // Gripping, the road only helps hands that are off the wheel.
        k += (ideal - k) * t.assist * same * if hold { 1.0 } else { 0.55 * (1.0 - smooth(0.05, 0.5, self.steer.abs())) };
        let edge = smooth(road.hw * 0.60, road.hw - 0.9, self.lat.abs()) * self.lat.signum();
        k -= edge * (wrap_angle(self.vdir - road.h) * edge.signum()).max(0.0) * 0.06;

        // --- speed plan ---
        self.charge = if hold { (self.charge + dt * amt * 0.34).min(1.0) } else { (self.charge - dt * 0.8).max(0.0) };
        // Deep, fast slides fill the bottle quickest: about eight seconds of good drifting from empty to full.
        if hold && !fire {
            let was = self.nitro;
            self.nitro = (self.nitro + dt * smooth(0.18, 0.75, self.slip.abs()) * 0.19 * (self.speed / 33.0).min(1.3)).min(1.0);
            self.filled = was < 1.0 && self.nitro >= 1.0;
        }
        let iz = IZ * t.inertia;
        let goal = target_speed * (1.0 - 0.05 * amt - 0.13 * amt * amt) * (0.75 + 0.25 * t.power) + self.boost;
        let lifting = self.shift > 0.12 || self.spun || kick;
        let on = brake > 0.05 || kick;
        self.braking = if on { 0.22 } else { (self.braking - dt).max(0.0) };
        let thr = if lifting { 0.0 } else { gas * (1.0 - brake) };
        if self.throttle > 0.8 && thr == 0.0 && self.rpm > 0.72 { self.backfire = self.backfire.max(0.45 + 0.5 * self.rpm); }
        self.throttle = damp(self.throttle, thr, 14.0, dt);

        // --- tyre forces ---
        let h = dt / SUB as f32;
        let (mut lat_acc, mut long_acc) = (0.0, 0.0);
        if self.spun {
            // Free rotation: friction eats the speed while the car goes round once and lands facing the road again.
            let a = self.slip * self.drift_dir;
            let left = if a > 0.0 { std::f32::consts::TAU - a } else { -a };
            self.yaw_rate = damp(self.yaw_rate, self.drift_dir * (22.0 * left).sqrt().min(5.4 / t.inertia.sqrt()), 9.0, dt);
            let v = (self.speed - 8.0 * self.surface * dt).max(8.0);
            let vdir = self.vdir + (road.k * v + herr * 1.4 - self.lat * 0.02) * dt;
            self.yaw += self.yaw_rate * dt;
            let slip = wrap_angle(self.yaw - vdir);
            (self.vx, self.vy) = (v * slip.cos(), -v * slip.sin());
            self.spin = damp(self.spin, 0.0, 14.0, dt);
            self.delta = damp(self.delta, 0.0, 6.0, dt);
            self.slide = v.hypot(B * self.yaw_rate);
            self.front_slide = self.slide * 0.8;
            long_acc = -8.0;
            if left < 0.10 { (self.spun, self.drifting, self.since) = (false, false, 0.0); self.yaw_rate *= 0.2; self.vx = v; self.vy = 0.0; self.spin = v; }
        }
        let crawl = !self.spun && !self.drifting && self.speed < 6.5;
        if crawl {
            // Too slow for tyres to slide: the car goes where its front wheels point.
            let push = gas * (1.0 - brake) * 8.0 * t.power;
            let drag = (1.0 - gas) * 1.6 + brake * 13.0 + if kick { 9.0 } else { 0.0 };
            let was = self.speed;
            self.speed = (self.speed + (push - drag) * dt).max(0.0);
            let turn = (self.steer * 0.16 + (ideal - self.steer * 0.16) * if self.steer.abs() < 0.05 { 0.5 } else { 0.0 }) * self.speed;
            self.yaw_rate = damp(self.yaw_rate, turn, 14.0, dt);
            let slip = damp(self.slip, 0.0, 6.0, dt);
            self.yaw += self.yaw_rate * dt;
            // Nosed into a barrier with the throttle open, the tail walks round until the road is ahead again.
            let q = track.at(self.s);
            let off = wrap_angle(self.yaw - q.h);
            if gas > 0.1 && self.speed < 5.0 && off.abs() > 0.10 && (off.abs() > 1.2 || off * self.lat > 0.0 && self.lat.abs() > q.hw - 3.4) { self.yaw -= off.signum() * gas * 1.6 * dt; }
            (self.vx, self.vy) = (self.speed * slip.cos(), -self.speed * slip.sin());
            // Off the line the rears light up.
            self.spin = damp(self.spin, if kick || brake > 0.5 { 0.0 } else { self.speed + gas * 7.0 * t.power }, 12.0, dt);
            self.delta = damp(self.delta, self.steer * 0.55, 12.0, dt);
            self.slide = (self.spin - self.speed).abs() * 0.8;
            self.front_slide = 0.0;
            long_acc = (self.speed - was) / dt.max(1e-4);
            lat_acc = turn * self.speed;
            (self.ax, self.ay) = (damp(self.ax, long_acc, 12.0, dt), damp(self.ay, lat_acc, 12.0, dt));
            self.bend = turn;
        }
        for _ in 0..if self.spun || crawl { 0 } else { SUB } {
            let vx = self.vx.max(3.0);
            // Longitudinal load transfer: braking loads the nose, power squats the tail.
            let xfer = (M * self.ax * HCG / (A + B)).clamp(-0.32 * M * G, 0.32 * M * G);
            let (fzf, fzr) = (0.5 * M * G - xfer, 0.5 * M * G + xfer);

            // Front: the wheels trail towards the direction of travel (caster), which is the countersteer. The driver adds bite.
            let flow = (self.vy + A * self.yaw_rate).atan2(vx);
            let bite = if hold {
                (self.aim - self.slip) * 1.1 + self.steer * 0.13 - (self.yaw_rate - k * v - self.aim_v) * 0.05
            } else if self.slip.abs() > 0.2 {
                -self.slip * 0.95 * t.turn - (self.yaw_rate - k * v) * 0.105 * t.inertia
            } else {
                (k * v - self.yaw_rate) * 0.32 * t.turn + k * v * v / G * 0.13 - self.slip * 0.15
            };
            let goal_delta = (flow + bite.clamp(-0.26 * t.turn, 0.26 * t.turn)).clamp(-0.92, 0.92);
            self.delta += (goal_delta - self.delta).clamp(-9.5 * t.turn * h, 9.5 * t.turn * h);
            let af = (self.delta - flow).tan();
            let ff = self.surface * 1.06 * fzf * tyre(af.abs(), 0.15, 0.90) * af.signum();

            // Rear: drive and side force share one friction circle.
            let vr = self.vy - B * self.yaw_rate;
            let spin_goal = if self.locked { 0.0 } else if kick { vx * 0.80 } else if brake > 0.05 { vx * (1.0 - 0.09 * brake) } else if hold { vx * lerp(0.97, 1.0, gas) + gas * (4.0 + 12.0 * amt * t.power + (goal - self.speed).clamp(0.0, 4.0)) } else { vx * lerp(0.99, 1.01, gas) + gas * (goal - self.speed).clamp(0.0, 16.0) * 0.14 * t.power + 5.0 * self.burn };
            let sx = (self.spin - vx) / vx;
            let sy = -vr / vx;
            let sl = sx.hypot(sy).max(1e-4);
            let hot = 1.0 - 0.07 * self.heat;
            let f = self.surface * hot * 1.0 * fzr * tyre(sl, 0.13, 0.84);
            let (frx, fry) = (f * sx / sl, f * sy / sl);
            let rate = if self.locked { 40.0 } else if kick { 22.0 } else { 11.0 };
            self.spin += ((spin_goal - self.spin) * rate).clamp(-260.0, 140.0 * self.throttle.max(0.3)) * h;

            if self.locked && self.spin < 0.6 { self.spin = 0.0; }
            let (sd, cd) = self.delta.sin_cos();
            // The fronts do most of the braking.
            let stop = self.surface * 0.36 * fzf * self.nose * if kick && !self.locked { 1.0 } else { 0.0 };
            let ax = (frx - ff * sd - stop) / M;
            let ay = (ff * cd + fry) / M;
            self.ax = damp(self.ax, ax, 22.0, h);
            self.ay = damp(self.ay, ay, 22.0, h);
            self.yaw_rate += (A * ff * cd - B * fry) / iz * h - self.yaw_rate * 0.35 * h;

            if hold {
                // Throttle and brake balance are the driver's other two hands: they make the car follow the slide without jolts.
                let slip = -self.vy.atan2(self.vx.max(0.5));
                let want = self.bend + self.aim_v + (self.aim - slip) * 7.0;
                self.yaw_rate += (want - self.yaw_rate) * (1.0 - (-30.0 * h).exp());
            }

            // Driver assistance: nudge the path towards the intended curvature and pace.
            let vel = self.vx.hypot(self.vy).max(3.0);
            let (tx, ty) = (self.vx / vel, self.vy / vel);
            let centripetal = -ax * ty + ay * tx;
            let along = ax * tx + ay * ty;
            let n = (k * vel * vel - centripetal).clamp(-21.0, 21.0);
            // Engine, engine braking and air, foot brake. A deep angle drags; without power it drags a lot.
            let push = gas * (1.0 - brake) * if lifting { 0.0 } else { ((goal - vel) * 1.9).clamp(0.0, 9.0 * t.power * t.power + 13.0 * self.burn) };
            let drag = (vel - goal).clamp(0.0, 4.0) + (1.0 - gas) * (1.5 + 0.045 * vel + 4.5 * amt) + brake * 16.5 * self.surface;
            // On the brakes the tyres alone decide how fast the speed goes.
            let l = if kick { -along * 0.12 } else { push - drag - along };
            let (axx, ayy) = (ax + tx * l - ty * n, ay + ty * l + tx * n);
            self.vx += (axx + self.yaw_rate * self.vy) * h;
            self.vy += (ayy - self.yaw_rate * self.vx) * h;
            self.yaw += self.yaw_rate * h;
            self.vx = self.vx.max(0.0);

            self.slide = (self.spin - vx).hypot(vr);
            self.front_slide = (self.vy + A * self.yaw_rate - vx * self.delta.tan()).abs() * cd;
            self.bend = damp(self.bend, (centripetal + n) / vel, 30.0, h);
            lat_acc += (centripetal + n) / SUB as f32;
            long_acc += (along + l) / SUB as f32;
        }
        self.speed = self.vx.hypot(self.vy);
        self.slip = if self.speed > 0.5 { -self.vy.atan2(self.vx) } else { self.slip * 0.95 };
        let (sy, cy) = self.yaw.sin_cos();
        self.pos.x += (self.vx * cy - self.vy * sy) * dt;
        self.pos.z += (self.vx * sy + self.vy * cy) * dt;
        self.vdir = self.yaw - self.slip;
        let (s, l) = track.project(self.pos.x, self.pos.z, self.s + self.speed * dt);
        self.s = s;
        self.lat = l;
        let q = track.at(s);

        // --- barriers: whichever corner of the body gets there first takes the blow ---
        let mut c = Contact::default();
        let into = (wrap_angle(self.vdir - q.h).sin() * l.signum() * self.speed).max(0.0);
        let mut body = self.rigid();
        let (hit, side) = body.walls(&q, 0.16, 0.16);
        if hit > 0.0 || body.c.x != self.pos.x || body.c.z != self.pos.z {
            c = Contact { impact: into.max(hit * 0.6).max(0.05), side };
            self.take(&body);
            self.lat = (self.pos - q.p).dot(q.right());
        }
        self.pos.y = q.p.y + q.crown(self.lat);
        self.up = track.up(self.s, self.lat);

        // --- tyre heat: sliding power in, airflow out ---
        let power = (self.slide / 16.0).min(1.4);
        self.heat = (self.heat + (power * power * 0.62 * self.surface - 0.16 * self.heat - 0.03) * dt).clamp(0.05, 1.0);

        // --- sprung body: rolls out of the turn, squats and dives, with a little overshoot ---
        let spring = |x: &mut f32, xv: &mut f32, target: f32, w: f32, z: f32| {
            *xv += (w * w * (target - *x) - 2.0 * z * w * *xv) * dt;
            *x += *xv * dt;
        };
        let (sn, cs) = self.slip.sin_cos();
        let body_lat = lat_acc * cs - long_acc * sn;
        let body_long = long_acc * cs + lat_acc * sn;
        spring(&mut self.roll, &mut self.roll_v, (body_lat * 0.0036 * t.roll).clamp(-0.09 * t.roll, 0.09 * t.roll), 11.0 * t.stiff, 0.42);
        spring(&mut self.pitch, &mut self.pitch_v, (body_long * 0.0024 * t.roll + 0.016 * self.burn).clamp(-0.07, 0.075), 12.0 * t.stiff, 0.45);
        let bumps = (vnoise(s * 0.45, 1.0) - 0.5) * 0.030 + (vnoise(s * 1.7, 9.0) - 0.5) * 0.010;
        spring(&mut self.heave, &mut self.heave_v, bumps * (self.speed / 35.0).min(1.3), 16.0, 0.35);

        // --- wheels, gearbox ---
        let tau = std::f32::consts::TAU;
        // The fronts roll along the way they point, however sideways the car is.
        let (sd, cd) = self.delta.sin_cos();
        self.wheel = (self.wheel + (self.vx * cd + (self.vy + A * self.yaw_rate) * sd) / WHEEL_R * dt).rem_euclid(tau);
        self.rear_wheel = (self.rear_wheel + self.spin / WHEEL_R * dt) % tau;
        let ratio = [0.0, 12.0, 19.0, 27.0, 36.0, 47.0, 62.0];
        self.shift = (self.shift - dt).max(0.0);
        let ratio = ratio.map(|x| x * t.gearing);
        let r = self.spin / ratio[self.gear as usize];
        if r > 0.98 && self.gear < 6 && self.shift <= 0.0 { self.gear += 1; self.shift = 0.30; self.backfire = 0.9; }
        if r < 0.60 && self.gear > 1 && self.shift <= 0.0 && !kick && !self.spun { self.gear -= 1; self.shift = 0.22; }
        let clutch = if self.spun { 0.25 } else if kick { 0.80 } else { (self.spin / ratio[self.gear as usize]).clamp(0.18, 1.04) };
        // spinning tyres let the engine run ahead of the road, further the wider the slide
        let clutch = if self.drifting && !kick && self.shift <= 0.0 { (clutch + (0.20 * smooth(9.0, 24.0, self.slide) + 0.02 * (self.drift_time * 23.0).sin()) * self.throttle).min(1.03) } else { clutch };
        self.rpm = damp(self.rpm, clutch, if self.shift > 0.0 { 11.0 } else { 18.0 }, dt);
        c
    }

    /// The run is over: the driver straightens up, brakes to a stop and sits there with the engine ticking over.
    pub fn park(&mut self, dt: f32, track: &Track) {
        let was = self.speed;
        (self.spun, self.spun_out, self.drifting, self.locked, self.switched, self.feint) = (false, false, false, false, false, false);
        (self.burn, self.firing, self.lit, self.filled) = (0.0, false, false, false);
        (self.released, self.backfire, self.boost, self.held, self.stab, self.aim, self.aim_v) = (0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0);
        // Eases off the pedal at the very end, as anyone would.
        self.speed = (self.speed - lerp(2.6, 9.5, smooth(0.0, 9.0, self.speed)) * dt).max(0.0);
        let q = track.at(self.s + self.speed * 0.3);
        let go = (self.speed / 12.0).min(1.0);
        let turn = (wrap_angle(q.h - self.vdir) * 2.2 - self.lat * 0.012).clamp(-0.6, 0.6) * go;
        self.vdir += turn * dt;
        // A car that stops sideways stays sideways: it only straightens while it is rolling.
        let old = self.slip;
        self.slip *= 1.0 - (1.0 - (-3.2 * dt).exp()) * go;
        self.yaw_rate = turn + (self.slip - old) / dt.max(1e-4);
        self.yaw = self.vdir + self.slip;
        let (sn, cs) = self.slip.sin_cos();
        (self.vx, self.vy) = (self.speed * cs, -self.speed * sn);
        self.pos.x += self.vdir.cos() * self.speed * dt;
        self.pos.z += self.vdir.sin() * self.speed * dt;
        (self.s, self.lat) = track.project(self.pos.x, self.pos.z, self.s + self.speed * dt);
        let q = track.at(self.s);
        let mut body = self.rigid();
        body.walls(&q, 0.16, 0.16);
        (self.pos.x, self.pos.z) = (body.c.x, body.c.z);
        self.pos.y = q.p.y + q.crown(self.lat);
        self.up = track.up(self.s, self.lat);
        self.steer = damp(self.steer, 0.0, 6.0, dt);
        self.delta = damp(self.delta, -self.slip.clamp(-0.6, 0.6) * go, 6.0, dt);
        self.spin = self.vx.max(0.0);
        self.slide = self.vy.abs();
        self.front_slide = self.slide * 0.4;
        self.wheel = (self.wheel + self.vx / WHEEL_R * dt).rem_euclid(std::f32::consts::TAU);
        self.rear_wheel = (self.rear_wheel + self.spin / WHEEL_R * dt).rem_euclid(std::f32::consts::TAU);
        self.throttle = damp(self.throttle, 0.0, 10.0, dt);
        self.rpm = damp(self.rpm, 0.14, 2.5, dt);
        self.nose = damp(self.nose, 0.0, 6.0, dt);
        self.charge = 0.0;
        self.heat = (self.heat - 0.16 * self.heat * dt).max(0.05);
        self.braking = if self.speed > 0.05 { 0.5 } else { (self.braking - dt).max(0.0) };
        if self.speed < 0.05 { self.gear = 1; }
        let ax = (self.speed - was) / dt.max(1e-4);
        (self.ax, self.ay) = (damp(self.ax, ax, 12.0, dt), damp(self.ay, 0.0, 8.0, dt));
        // The nose dips under the brakes and rocks back as the car comes to rest.
        for (x, v, want, w) in [(&mut self.pitch, &mut self.pitch_v, ax * 0.0024 * self.tuning.roll, 12.0 * self.tuning.stiff), (&mut self.roll, &mut self.roll_v, 0.0, 11.0 * self.tuning.stiff), (&mut self.heave, &mut self.heave_v, 0.0, 16.0)] {
            *v += (w * w * (want - *x) - 0.8 * w * *v) * dt;
            *x += *v * dt;
        }
    }

    pub fn rel_yaw(&self, h: f32) -> f32 {
        wrap_angle(self.yaw - h)
    }
    pub fn forward(&self) -> Vec3 {
        Vec3::new(self.yaw.cos(), 0.0, self.yaw.sin())
    }
    pub fn wheel_angle(&self) -> f32 {
        self.delta
    }
    /// Scale velocity after a collision with another vehicle.
    /// The car as a solid box. It counts a little heavier than it is, so a hit costs pace without stopping the show.
    pub fn rigid(&self) -> Rigid {
        let (sn, cs) = self.yaw.sin_cos();
        Rigid::vehicle(self.pos, self.yaw, Vec3::new(self.vx * cs - self.vy * sn, 0.0, self.vx * sn + self.vy * cs), self.yaw_rate, Vec3::new(2.18, 0.62, 0.95), M * 1.35 * self.tuning.mass)
    }
    /// Takes over what a collision did to that box; the body rocks on its springs from the blow.
    pub fn take(&mut self, r: &Rigid) {
        let (sn, cs) = self.yaw.sin_cos();
        let (vx, vy) = (r.v.x * cs + r.v.z * sn, -r.v.x * sn + r.v.z * cs);
        let (dx, dy) = (vx - self.vx, vy - self.vy);
        self.pos = Vec3::new(r.c.x, self.pos.y, r.c.z);
        self.roll_v = (self.roll_v - dy * 0.11).clamp(-1.6, 1.6);
        self.pitch_v = (self.pitch_v - dx * 0.05).clamp(-1.0, 1.0);
        self.heave_v += (dx.abs() + dy.abs()).min(8.0) * 0.03;
        (self.vx, self.vy) = (if self.spun { vx } else { vx.max(0.0) }, vy);
        // Nobody could catch a full spin: keep it to what the driver can still save.
        let w = if self.spun { 6.0 } else { 3.4 };
        self.yaw_rate = r.yaw_rate().clamp(-w, w);
        self.speed = self.vx.hypot(self.vy);
        if self.speed > 2.0 { self.slip = -self.vy.atan2(self.vx); }
        self.vdir = self.yaw - self.slip;
        // A blow moves the balance with the car.
        self.aim = lerp(self.aim, self.slip, 0.6);
    }
    pub fn bump(&mut self, keep: f32, yaw_kick: f32) {
        self.vx *= keep;
        self.vy *= keep;
        self.speed *= keep;
        self.yaw_rate += yaw_kick;
    }
    /// Smoke output 0..~1.5: hot tyres sliding fast on a dry road make the most.
    pub fn smoke(&self) -> f32 {
        smooth(3.0, 15.0, self.slide) * (0.25 + 1.1 * self.heat) * lerp(0.55, 1.0, smooth(0.7, 1.0, self.surface))
    }
}

#[cfg(test)]
mod tests {
    use crate::{game, meta::CARS, Game, Mode, Region};
    /// However fast it climbs or falls, the car stands on the road: neither above it nor in it.
    #[test]
    fn tyres_stay_on_the_road() {
        for seed in 1..=4 {
            let mut g = Game::with(Mode::Journey(Region::Pass), seed, CARS[5].tuning, false);
            while g.time < 25.0 {
                let i = game::autopilot(&g.car, &g.track, 1.6, None);
                g.tick(i);
                let q = g.track.at(g.car.s);
                let gap = g.car.pos.y - (q.p.y + q.crown(g.car.lat));
                assert!(gap.abs() < 0.01, "seed {seed}, {:.1} s: {gap:.3} m off the road at {:.0} m/s", g.time, g.car.speed);
            }
        }
    }
}
