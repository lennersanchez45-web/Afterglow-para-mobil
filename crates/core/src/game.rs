//! Run rules: the sun is the health bar, drifting feeds it, chains are banked or lost.
use crate::climate::Front;
use crate::solid::*;
use crate::car::*;
use crate::hazard::{Hazards, Item, Touch};
use crate::math::*;
use crate::track::*;
use glam::Vec3;

pub const STEP: f32 = 1.0 / 120.0;
pub const STAGE_LENGTH: f32 = 2600.0;
/// Seconds after a hit in which further ones count as part of the same mistake.
const MERCY: f32 = 7.0;
/// Below this light level the sun is under the horizon and scores double.
pub const AFTERGLOW: f32 = 0.26;

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Mode {
    Journey(Region),
    Stage(Region),
    Daily(u32),
}
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[repr(u8)]
pub enum Phase {
    /// Self-driving showcase behind the menus.
    Attract = 0,
    Run = 1,
    /// Light is gone: the car rolls to a stop.
    Fading = 2,
    Over = 3,
}
/// Colour script for the sky, picked per run.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[repr(u8)]
pub enum Mood { Amber = 0, Rose = 1, Ember = 2, Pearl = 3, Violet = 4 }
impl Mood {
    pub const ALL: [Mood; 5] = [Mood::Amber, Mood::Rose, Mood::Ember, Mood::Pearl, Mood::Violet];
}
/// One rule change per run, so no two runs ask quite the same thing of the player.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[repr(u8)]
pub enum Twist { None = 0, HotStreak = 1, GoldenHour = 2, RushHour = 3, Slick = 4, LongShadows = 5, OpenRoad = 6 }
impl Twist {
    pub const ALL: [Twist; 7] = [Twist::None, Twist::HotStreak, Twist::GoldenHour, Twist::RushHour, Twist::Slick, Twist::LongShadows, Twist::OpenRoad];
    pub fn name(self) -> &'static str { ["", "Hot Streak", "Golden Hour", "Rush Hour", "Slick", "Long Shadows", "Open Road"][self as usize] }
    pub fn text(self) -> &'static str {
        ["", "Combos build twice as fast", "The sun sinks more slowly", "Heavy traffic, near misses pay triple", "Rain all the way, drifts pay 30% more", "The sun starts low, everything pays 50% more", "No traffic, higher speed"][self as usize]
    }
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Event {
    Start,
    /// The weather is turning.
    Front(Front),
    Lightning(crate::climate::Bolt),
    DriftStart,
    /// Handbrake held too long: the car goes right round.
    Spin,
    DriftEnd { seconds: f32 },
    /// The nitro lights, with this much left.
    Boost(f32),
    NitroFull,
    Clip { combo: u32 },
    Switch { combo: u32 },
    NearMiss { combo: u32 },
    Mult(f32),
    Scrape(f32),
    Crash(f32),
    ChainLost(f32),
    Bank { points: f32, mult: f32 },
    Region(Region),
    Afterglow(bool),
    /// The sun comes down to the road ahead for a while, or has gone back to where the meter puts it.
    Golden(bool),
    CleanCorner { streak: u32 },
    LightOut,
    Backfire(f32),
    Feint,
    RivalAhead,
    RivalGone { beaten: bool },
    Tandem { seconds: u32 },
    Convoy,
    Fireworks,
    Finish { medal: u8 },
    /// Something closes the road ahead on `side` (0: both sides pinch); fired about three seconds out.
    Warning { side: f32 },
    /// Knocked a light object flying.
    /// Two vehicles touched at `p`.
    Contact { p: Vec3, hard: f32 },
    Knock { item: Item, p: Vec3 },
    /// Hit something heavy.
    Smash { item: Item, p: Vec3 },
    /// Drove onto oil / through deep water.
    Slip,
    Splash { p: Vec3 },
    /// A front wheel ran into a puddle: how hard, 0 to 1. Only seen and heard, the car does not mind.
    Pool(f32),
    /// Held it together after losing grip.
    Save,
    /// Past a closure without touching anything.
    Threaded { close: bool, combo: u32 },
}

#[derive(Clone, Copy, Debug)]
pub struct Gate { pub p: Vec3, pub s: f32, pub side: f32, pub state: u8, pub glow: f32, /// The post bends flat under a car and springs back: how far it leans, and how fast that changes.
    pub lean: Vec3, sway: Vec3 }
#[derive(Clone, Copy, Debug)]
pub struct Traffic { pub kind: u8, pub s: f32, pub lane: f32, pub speed: f32, pub p: Vec3, pub yaw: f32, pub done: bool, pub tint: u8, pub gap: f32, /// Pace it would like to keep; `speed` eases towards what the road allows.
    pub pace: f32, pub v: Vec3, pub yaw_rate: f32, /// Hit: slides on its own until the driver has it back, or for good.
    pub loose: f32, /// Heading left over from a hit, straightened out while driving on.
    pub turn: f32 }
impl Traffic {
    pub fn rigid(&self) -> Rigid {
        let (h, m) = [(if self.tint % 2 == 0 { Vec3::new(2.10, 0.76, 0.89) } else { Vec3::new(2.36, 0.70, 0.88) }, 1150.0), (Vec3::new(2.27, 0.93, 0.86), 1650.0), (Vec3::new(3.86, 1.67, 1.18), 7500.0)][self.kind as usize];
        Rigid::vehicle(self.p, self.yaw, self.v, self.yaw_rate, h, m)
    }
    fn take(&mut self, r: &Rigid) {
        (self.p, self.yaw, self.v, self.yaw_rate) = (Vec3::new(r.c.x, self.p.y, r.c.z), r.yaw(), r.v, r.yaw_rate());
    }
}

#[derive(Clone, Copy, Debug, Default)]
pub struct Stats {
    pub distance: f32,
    pub drift_metres: f32,
    pub best_chain: f32,
    pub best_mult: f32,
    pub clips: u32,
    pub switches: u32,
    pub near: u32,
    pub crashes: u32,
    pub best_streak: u32,
    pub afterglow_time: f32,
    pub regions: u32,
    pub tandem: f32,
    pub rivals: u32,
    pub threaded: u32,
    pub knocked: u32,
    pub saves: u32,
    /// Light lost to dusk, to hits and to spins, and seconds spent crawling.
    pub lost: [f32; 3],
    pub slow: f32,
    pub top_speed: f32,
}

/// Another driver on the same physics. Slide alongside for tandem points, or get past.
#[derive(Clone)]
pub struct Rival { pub car: Car, pub left: f32, pub tandem: f32, pub tint: u8 }

#[derive(Clone)]
pub struct Game {
    pub mood: Mood,
    pub twist: Twist,
    pub rival: Option<Rival>,
    next_surprise: f32,
    last_surprise: u8,
    pub mode: Mode,
    pub phase: Phase,
    pub track: Track,
    pub car: Car,
    pub time: f32,
    pub score: f32,
    pub pending: f32,
    pub mult: f32,
    pub chain_left: f32,
    pub combo: u32,
    pub streak: u32,
    pub light: f32,
    mercy: f32,
    /// Smoothed light for presentation (sun, music).
    pub glow: f32,
    pub region: Region,
    pub stats: Stats,
    pub gates: Vec<Gate>,
    pub traffic: Vec<Traffic>,
    pub hazards: Hazards,
    pub climate: crate::climate::Climate,
    touches: Vec<Touch>,
    /// Seconds of lost grip left, how bad, and whether a save is still on.
    slick: (f32, f32, bool),
    /// Water under the front wheels, last step.
    pools: [f32; 2],
    /// Fireworks earned by day are kept until it is dark.
    rockets: bool,
    pub events: Vec<Event>,
    pub medal: u8,
    pub target_speed: f32,
    /// Slow-motion factor for the presentation layer, 1 = normal.
    pub fade: f32,
    acc: f32,
    rng: Rng,
    next_corner: u32,
    corner: Option<(Corner, bool, bool)>,
    grace: f32,
    mult_t: f32,
    next_traffic: f32,
    prev: (Vec3, f32),
    in_glow: bool,
    /// Golden hour as seen, 0..1, the seconds it still lasts, and the earliest moment for the next one.
    pub gold: f32,
    gold_t: f32,
    next_gold: f32,
}

pub fn medal_scores(r: Region) -> [f32; 3] {
    match r {
        Region::Coast => [90_000.0, 240_000.0, 480_000.0],
        Region::Pass => [110_000.0, 280_000.0, 560_000.0],
        Region::City => [100_000.0, 260_000.0, 520_000.0],
        Region::Bridge => [80_000.0, 220_000.0, 450_000.0],
    }
}

impl Game {
    pub fn new(mode: Mode, seed: u64, tuning: Tuning) -> Self {
        Self::with(mode, seed, tuning, true)
    }
    /// `tour`: first-ever run, with a fixed area order and no twist.
    pub fn with(mode: Mode, seed: u64, tuning: Tuning, tour: bool) -> Self {
        let (start, only, seed) = match mode {
            Mode::Journey(r) => (r, false, seed),
            Mode::Stage(r) => (r, true, 7919 * (r as u64 + 1)),
            Mode::Daily(d) => (Region::Coast, false, 0xDA11 ^ (d as u64) << 8),
        };
        let mut pick = Rng::new(seed ^ 0x7157);
        let plain = matches!(mode, Mode::Stage(_)) || (tour && matches!(mode, Mode::Journey(_)));
        let twist = if plain { Twist::None } else { Twist::ALL[pick.below(7)] };
        let mood = if plain { Mood::Amber } else { Mood::ALL[pick.below(5)] };
        let track = Track::with(seed, start, only, plain, twist == Twist::Slick);
        let climate = crate::climate::Climate::new(seed, track.zone(0.0).weather, twist == Twist::Slick);
        let mut car = Car::new(&track, 0.0);
        car.tuning = tuning;
        let p = (car.pos, car.yaw);
        let next_surprise = pick.range(700.0, 1100.0);
        let density = match twist { Twist::OpenRoad => 0.45, Twist::RushHour => 0.7, _ => 1.0 };
        let hazards = Hazards::new(seed, density, tour);
        let mut g = Game {
            mood, twist, rival: None, next_surprise, last_surprise: 9, mode, phase: Phase::Run, track, car, time: 0.0, score: 0.0, pending: 0.0, mult: 1.0, chain_left: 0.0, combo: 0, streak: 0, light: 0.9, mercy: 0.0, glow: 0.9, region: start,
            stats: Stats { regions: 1, best_mult: 1.0, ..Default::default() }, gates: vec![], traffic: vec![], hazards, climate, touches: vec![], slick: (0.0, 1.0, false), pools: [0.0; 2], rockets: false, events: vec![Event::Start], medal: 0, target_speed: 31.0, fade: 0.0,
            acc: 0.0, rng: Rng::new(seed ^ 0xF00D), next_corner: 0, corner: None, grace: 0.0, mult_t: 0.0, next_traffic: 900.0, prev: p, in_glow: false, gold: 0.0, gold_t: 0.0, next_gold: 16.0,
        };
        if twist == Twist::LongShadows { g.light = 0.6; g.glow = 0.6; }
        g.populate();
        g
    }
    pub fn attract(seed: u64, region: Region) -> Self {
        let mut g = Self::new(Mode::Journey(region), seed, Tuning::default());
        g.phase = Phase::Attract;
        g
    }

    fn drop_chain(&mut self) {
        // Half the chain is salvaged: painful, but one mistake never wipes out a whole run.
        if self.pending > 1.0 {
            let half = self.pending * self.mult * 0.5;
            self.score += half;
            self.events.push(Event::ChainLost(half));
        }
        self.pending = 0.0;
        self.mult = 1.0;
        self.combo = 0;
        self.streak = 0;
        self.chain_left = 0.0;
        self.slick.2 = false;
        if let Some(c) = &mut self.corner { c.2 = false; }
    }
    /// Advance by a variable frame time using fixed steps.
    pub fn update(&mut self, dt: f32, input: Input) { self.update_with(dt, |_| input) }
    /// Exactly one step.
    pub fn tick(&mut self, input: Input) { self.prev = (self.car.pos, self.car.yaw); self.step(STEP, input); }
    /// The same, asking for fresh input before every step.
    pub fn update_with(&mut self, dt: f32, mut input: impl FnMut(&Game) -> Input) {
        self.acc += dt.min(0.1);
        while self.acc >= STEP {
            self.acc -= STEP;
            self.prev = (self.car.pos, self.car.yaw);
            let i = if self.phase == Phase::Attract { self.bot() } else { input(self) };
            self.step(STEP, i);
        }
    }
    /// Car pose interpolated between fixed steps, for smooth display at any refresh rate.
    pub fn pose(&self) -> (Vec3, f32) {
        let a = self.acc / STEP;
        (lerp3(self.prev.0, self.car.pos, a), self.prev.1 + wrap_angle(self.car.yaw - self.prev.1) * a)
    }

    /// Seconds to start the next drift before the chain is banked: generous at first, tight once the multiplier is high.
    pub fn window(&self) -> f32 { lerp(2.2, 1.3, ((self.mult - 1.0) / 14.0).clamp(0.0, 1.0)) }
    fn chain(&mut self, up: f32) {
        let up = if self.twist == Twist::HotStreak { up * 2.0 } else { up };
        self.combo += 1;
        self.gain(0.006);
        self.set_mult(self.mult + up);
        self.chain_left = self.window();
    }
    fn set_mult(&mut self, m: f32) {
        let m = m.min(20.0);
        if m.floor() > self.mult.floor() { self.events.push(Event::Mult(m)); }
        self.mult = m;
        self.stats.best_mult = self.stats.best_mult.max(m);
    }
    fn gain(&mut self, l: f32) {
        self.light = (self.light + l).min(1.0);
    }
    fn bank(&mut self) {
        if self.pending > 1.0 {
            let bonus = 1.0 + 0.1 * self.streak.min(15) as f32;
            let pts = self.pending * self.mult * bonus;
            self.score += pts;
            self.stats.best_chain = self.stats.best_chain.max(pts);
            self.events.push(Event::Bank { points: pts, mult: self.mult });
        }
        self.pending = 0.0;
        self.mult = 1.0;
        self.combo = 0;
        self.mult_t = 0.0;
    }
    /// How demanding the run has become, 0 to 1, by distance.
    fn ramp(&self) -> f32 { 1.0 - (-self.car.s.max(0.0) / 5000.0).exp() }
    /// Light lost to a mistake (1 = a hit, 2 = a spin). A mistake alone never ends a run that still had some light in hand.
    fn hurt(&mut self, by: f32, why: usize) {
        if self.phase != Phase::Run { return; }
        let left = (self.light - by).max(if self.light > 0.12 { 0.05 } else { 0.0 }).min(self.light);
        self.stats.lost[why] += self.light - left;
        self.light = left;
    }
    /// What ended the run, and the one thing that would have kept it going.
    pub fn verdict(&self) -> (&'static str, String) {
        let s = &self.stats;
        let share = |i: usize| (100.0 * s.lost[i] / s.lost.iter().sum::<f32>().max(1e-3)).round();
        if share(1) >= 30.0 { ("Demasiados golpes", format!("Se llevaron el {:.0}% de tu luz. Derrapar la recupera.", share(1))) }
        else if share(2) >= 20.0 { ("Demasiados trompos", format!("Se llevaron el {:.0}% de tu luz. Contravolantea antes para aguantar el derrape.", share(2))) }
        else if s.slow > 0.3 * self.time { ("Demasiado lento para derrapar", "Mantén el acelerador: solo derrapar mantiene el sol arriba.".into()) }
        else if s.drift_metres < 0.2 * s.distance { ("Sin derrapar lo suficiente", "Solo derrapar mantiene el sol arriba.".into()) }
        else { ("El sol se apagó", String::new()) }
    }
    fn crash(&mut self, hard: f32) {
        self.stats.crashes += 1;
        // One bad moment is one mistake: hits that follow close behind cost far less, and dusk waits while the car gets going again.
        self.hurt((0.035 + 0.06 * hard) * if self.mercy > 0.0 { lerp(0.35, 1.0, self.ramp()) } else { 1.0 }, 1);
        self.mercy = MERCY;
        self.events.push(Event::Crash(hard));
        self.drop_chain();
        self.grace = 0.7;
    }

    fn step(&mut self, dt: f32, input: Input) {
        self.time += dt;
        if self.phase == Phase::Over { return self.wind_down(dt); }
        let fading = self.phase == Phase::Fading;
        self.target_speed = if fading { 0.0 } else { design_speed(self.car.s) + if self.twist == Twist::OpenRoad { 4.0 } else { 2.0 } };
        let (here, zone, front) = (self.track.at(self.car.s), *self.track.zone(self.car.s), self.climate.front);
        if let Some(b) = self.climate.step(dt, here.region(), zone.weather, here.h) { self.events.push(Event::Lightning(b)); }
        if self.climate.front != front { self.events.push(Event::Front(self.climate.front)); }
        self.hazards.wet = self.climate.pools > 0.25;
        if self.rockets && !here.tunnel && self.gold <= 0.0 { let (lo, hi) = here.region().sun_range(); if lo + (hi - lo) * self.glow.powf(0.85) < -1.0 { self.rockets = false; self.events.push(Event::Fireworks); } }
        for i in 0..2 {
            let d = if here.tunnel { 0.0 } else { crate::puddle::depth(self.car.lat + [-0.75, 0.75][i], self.car.s + 1.3, here.hw, self.fill(&here)) };
            if d > 0.03 && self.pools[i] <= 0.0 && self.car.speed > 6.0 { self.events.push(Event::Pool((self.car.speed / 45.0).min(1.0))); }
            self.pools[i] = d;
        }
        let grip = self.climate.grip(here.tunnel);
        if self.slick.0 > 0.0 {
            self.slick.0 -= dt;
            self.car.surface = damp(self.car.surface, grip * self.slick.1, 14.0, dt);
        } else {
            self.car.surface = damp(self.car.surface, grip, if self.car.surface < 0.8 { 4.0 } else { 0.8 }, dt);
            if std::mem::take(&mut self.slick.2) && self.phase == Phase::Run {
                self.stats.saves += 1;
                self.pending += 450.0;
                self.gain(0.02);
                self.chain(0.5);
                self.events.push(Event::Save);
            }
        }
        let was = self.car.drifting;
        let drift_t = self.car.drift_time;
        let hit = if fading { self.car.park(dt, &self.track); Default::default() } else { self.car.step(dt, input, &self.track, self.target_speed) };
        self.track.advance(self.car.s);
        self.populate();
        self.move_traffic(dt);
        self.hazards.step(dt, &self.track);
        self.move_rival(dt);
        self.collide();
        self.bend_posts(dt);
        if !fading { self.obstacles(); }
        if self.car.backfire > 0.0 { self.events.push(Event::Backfire(self.car.backfire)); }
        if self.car.spun_out && !fading { self.events.push(Event::Spin); self.drop_chain(); self.grace = 1.2; self.hurt(0.025, 2); }
        if self.car.feint { self.events.push(Event::Feint); self.pending += 200.0; self.set_mult(self.mult + 0.25); }
        self.stats.distance = self.stats.distance.max(self.car.s);
        self.stats.top_speed = self.stats.top_speed.max(self.car.speed);
        self.grace = (self.grace - dt).max(0.0);
        self.mercy = (self.mercy - dt).max(0.0);
        self.glow = damp(self.glow, self.light, 1.6, dt);
        for g in &mut self.gates { g.glow = damp(g.glow, if g.state == 1 { 1.0 } else { 0.0 }, 3.0, dt); }

        if fading {
            self.fade += dt / 3.2;
            self.light = 0.0;
            if self.fade >= 1.0 { self.phase = Phase::Over; }
            return;
        }

        if self.car.lit { self.events.push(Event::Boost(self.car.nitro)); }
        if self.car.filled { self.events.push(Event::NitroFull); }
        // --- drifting feeds score and light ---
        let v = self.car.speed;
        let slip = self.car.slip.abs();
        let double = if self.light < AFTERGLOW { 2.0 } else { 1.0 } * match self.twist { Twist::Slick => 1.3, Twist::LongShadows => 1.5, _ => 1.0 } * if self.gold_t > 0.0 { 1.5 } else { 1.0 };
        if self.car.drifting && !was { self.events.push(Event::DriftStart); }
        if was && !self.car.drifting {
            self.events.push(Event::DriftEnd { seconds: drift_t });
        }
        let sliding = self.car.drifting && !self.car.spun && slip > 0.2 && self.grace <= 0.0;
        if sliding {
            let q = ((slip - 0.2) / 0.6).clamp(0.0, 1.2);
            self.pending += v * (0.35 + q) * 6.5 * double * dt;
            // Sliding is what keeps the sun up, and a long combo keeps it up better.
            self.gain((0.045 + 0.052 * q) * (1.0 + 0.014 * (self.mult - 1.0)) * dt);
            self.stats.drift_metres += v * dt;
            self.chain_left = self.window();
            self.mult_t += dt;
            if self.mult_t > 1.1 { self.mult_t -= 1.1; self.set_mult(self.mult + if self.twist == Twist::HotStreak { 0.5 } else { 0.25 }); }
        } else if self.chain_left > 0.0 {
            self.chain_left -= dt;
            if self.chain_left <= 0.0 { self.bank(); }
        }
        if self.car.switched && slip > 0.15 {
            self.stats.switches += 1;
            self.pending += 260.0 * double;
            self.gain(0.012);
            self.chain(0.5);
            self.events.push(Event::Switch { combo: self.combo });
        }

        // --- the sun sinks a little faster the further you go ---
        let ramp = self.ramp();
        if self.phase == Phase::Run {
            // The last of the sun lingers: there is always time for one more corner.
            let linger = lerp(0.5, 1.0, smooth(0.0, 0.22, self.light));
            let wait = if self.mercy > MERCY - 3.0 { lerp(0.25, 1.0, ramp) } else { 1.0 } * smooth(2.0, 14.0, self.time).max(0.15);
            let by = (wait * lerp(0.024, 0.100, ramp) * if self.twist == Twist::GoldenHour { 0.75 } else { 1.0 } * linger * dt).min(self.light);
            // A truck is no drift car: holding a clean, brisk pace keeps most of the sun up and pays a few points per metre.
            // Sliding still wins far more, and stopping, crashing or spinning still lets the light go out.
            let cruise = self.car.tuning.cruise * smooth(6.0, 18.0, v) * if self.car.spun || self.grace > 0.0 { 0.0 } else { 1.0 };
            let by = by * (1.0 - 0.92 * cruise);
            self.light -= by;
            self.stats.lost[0] += by;
            if cruise > 0.0 && !sliding { self.score += v * dt * 1.8 * cruise * double; }
            if v < 9.0 { self.stats.slow += dt; }
        } else {
            self.light = damp(self.light, 0.62 + 0.3 * (self.time * 0.05).sin(), 0.5, dt);
        }
        if self.light < AFTERGLOW { self.stats.afterglow_time += dt; }
        let ag = if self.in_glow { self.light < AFTERGLOW + 0.03 } else { self.light < AFTERGLOW };
        if ag != self.in_glow { self.in_glow = ag; self.events.push(Event::Afterglow(ag)); }

        self.golden(dt);

        // --- barriers ---
        if hit.impact > 5.5 && self.grace <= 0.0 { self.crash(((hit.impact - 4.0) / 14.0).clamp(0.0, 1.0)); }
        else if hit.impact > 0.0 {
            self.events.push(Event::Scrape((hit.impact / 6.0).clamp(0.05, 1.0)));
            self.hurt(0.03 * dt, 1);
        }

        self.clip_posts(double, sliding);
        self.corners();

        let r = self.track.at(self.car.s).region();
        if r != self.region {
            self.region = r;
            self.stats.regions += 1;
            self.gain(0.12);
            self.events.push(Event::Region(r));
        }
        if let Mode::Stage(r) = self.mode {
            if self.phase == Phase::Run && self.car.s >= STAGE_LENGTH {
                self.bank();
                self.medal = medal_scores(r).iter().filter(|m| self.score >= **m).count() as u8;
                self.phase = Phase::Over;
                self.events.push(Event::Finish { medal: self.medal });
                return;
            }
        }
        if self.phase == Phase::Run && self.light <= 0.0 {
            self.bank();
            self.phase = Phase::Fading;
            self.events.push(Event::LightOut);
        }
    }

    /// Golden hour: on an open stretch under a clear sky the sun comes down to the road ahead, however high the meter keeps it.
    fn golden(&mut self, dt: f32) {
        if self.gold_t > 0.0 {
            self.gold_t -= dt;
            if self.gold_t <= 0.0 { self.next_gold = self.time + 65.0; self.events.push(Event::Golden(false)); }
        } else if self.phase == Phase::Run && self.time > self.next_gold {
            let open = |s: f32| { let q = self.track.at(self.car.s + s); q.weight(Region::City) < 0.05 && !q.tunnel };
            let c = &mut self.climate;
            if c.front != crate::climate::Front::Clear {
                // The weather has had its turn; a wet run stays wet.
                if self.time > self.next_gold + 30.0 && self.twist != Twist::Slick { c.set(crate::climate::Front::Clear, 40.0); }
            } else if c.cloud < 0.25 && c.left > 14.0 && open(0.0) && open(220.0) && open(480.0) { self.gold_t = 20.0; c.left = c.left.max(21.0); self.events.push(Event::Golden(true)); }
        }
        self.gold = (self.gold + if self.gold_t > 0.0 { dt } else { -dt } / 4.5).clamp(0.0, 1.0);
    }

    /// Behind the results the world goes on: the car rolls to a stop, what was thrown up comes down, traffic drives on.
    fn wind_down(&mut self, dt: f32) {
        self.time += dt;
        self.car.park(dt, &self.track);
        self.track.advance(self.car.s);
        self.move_traffic(dt);
        self.hazards.step(dt, &self.track);
        self.move_rival(dt);
        self.collide();
        self.bend_posts(dt);
        self.glow = damp(self.glow, self.light, 1.6, dt);
    }

    fn clip_posts(&mut self, double: f32, sliding: bool) {
        let (p, s) = (self.car.pos, self.car.s);
        let mut clips = 0;
        for g in &mut self.gates {
            if g.state == 0 && s > g.s - 1.0 {
                let d = g.p - p;
                // The part of the car nearest the post counts, so nose and tail clips both work.
                let gap = d.x.hypot(d.z);
                if gap < 3.9 && sliding { g.state = 1; clips += 1; } else if s > g.s + 3.0 { g.state = 2; }
            }
        }
        for _ in 0..clips {
            self.stats.clips += 1;
            self.pending += 520.0 * double;
            self.gain(0.03);
            self.chain(1.0);
            self.events.push(Event::Clip { combo: self.combo });
        }
    }

    fn obstacles(&mut self) {
        let s = self.car.s;
        let mut hits = std::mem::take(&mut self.touches);
        hits.clear();
        self.hazards.under(&self.car.rigid(), s, &mut hits);
        let run = self.phase == Phase::Run;
        for t in &hits {
            {
                if self.slick.0 > 0.0 { continue; }
                let oil = t.item == Item::Oil;
                self.slick = if oil { (1.0, 0.58, true) } else { (0.45, 0.78, false) };
                // The tail steps out the way it already leans.
                let way = if self.car.slip.abs() > 0.05 { self.car.slip.signum() } else { -t.side };
                self.car.bump(if oil { 1.0 } else { 0.97 }, way * if oil { 0.9 } else { 0.25 });
                self.events.push(if oil { Event::Slip } else { Event::Splash { p: t.p } });
            }
        }
        self.touches = hits;
        let mut threaded = vec![];
        for q in &mut self.hazards.sets {
            if !q.warned && s > q.s0 - self.car.speed * 3.0 { q.warned = true; self.events.push(Event::Warning { side: q.closed }); }
            if !q.done && s > q.s1 + 3.0 { q.done = true; if !q.hit && q.gap < 50.0 { threaded.push(q.gap < 0.6); } }
        }
        if !run { return; }
        for close in threaded {
            self.stats.threaded += 1;
            self.pending += if close { 600.0 } else { 250.0 };
            self.gain(if close { 0.03 } else { 0.015 });
            self.chain(if close { 0.75 } else { 0.25 });
            self.events.push(Event::Threaded { close, combo: self.combo });
        }
    }

    /// Everything solid that touches pushes apart by weight and speed: cars, traffic, barriers, debris.
    fn collide(&mut self) {
        let run = self.phase == Phase::Run;
        let s = self.car.s;
        // The player, the rival, then nearby traffic.
        let mut who: Vec<(Option<usize>, f32)> = vec![(None, s)];
        let mut cars = vec![self.car.rigid()];
        let rival = self.rival.is_some();
        if let Some(r) = &self.rival { who.push((None, r.car.s)); cars.push(r.car.rigid()); }
        for (i, t) in self.traffic.iter().enumerate() { if (t.s - s).abs() < 170.0 { who.push((Some(i), t.s)); cars.push(t.rigid()); } }
        let before: Vec<(Vec3, Vec3, f32)> = cars.iter().map(|c| (c.c, c.v, c.w.y)).collect();
        let mut crash = 0.0f32;
        for i in 0..cars.len() {
            for j in i + 1..cars.len() {
                if (who[i].1 - who[j].1).abs() > cars[i].h.x + cars[j].h.x + 3.0 { continue; }
                let Some(h) = touch(&cars[i], &cars[j]) else { continue };
                let [a, b] = cars.get_disjoint_mut([i, j]).unwrap();
                // At walking pace anything in the way can be nudged aside, so a pile-up never ends a run.
                let full = b.mass;
                if i == 0 && a.v.length_squared() < 60.0 { b.mass = b.mass.min(260.0); }
                let k = strike(a, b, &h, 0.14, 0.28);
                b.mass = full;
                if k > 0.3 { self.events.push(Event::Contact { p: h.at, hard: (k / 14.0).min(1.0) }); }
                for x in [i, j] { if let Some(t) = who[x].0 { let t = &mut self.traffic[t]; if k > 1.0 && t.loose <= 0.0 { t.loose = 1e-3; } if i == 0 { t.done = true; } } }
                // Leaning on the rival is part of a tandem; running into traffic is not.
                if i == 0 && !(rival && j == 1) { if k > 3.0 { crash = crash.max((k / 22.0).clamp(0.35, 1.0)); } else if k > 0.0 { self.hurt(0.003, 1); } }
            }
        }
        let mut struck = vec![];
        for (i, c) in cars.iter_mut().enumerate() {
            let at = who[i].1;
            self.hazards.against(&self.track, c, at, |b, p, k| {
                if i == 0 && !b.struck { b.struck = true; struck.push((b.item, p, k)); }
            });
        }
        for (i, c) in cars.iter().enumerate() {
            let (p, v, w) = before[i];
            if c.c == p && c.v == v && c.w.y == w { continue; }
            match who[i].0 {
                Some(t) => { let t = &mut self.traffic[t]; t.take(c); if (c.v - v).length() > 0.9 && t.loose <= 0.0 { t.loose = 1e-3; } if t.loose <= 0.0 { t.speed = t.speed.signum() * c.v.length(); } }
                None if i == 0 => self.car.take(c),
                None => if let Some(r) = &mut self.rival { r.car.take(c); },
            }
        }
        for (item, p, k) in struck {
            if let Some(q) = self.hazards.sets.iter_mut().find(|q| s > q.s0 - 7.0 && s < q.s1 + 7.0) { q.hit = true; }
            if item.light() {
                self.stats.knocked += 1;
                if run { self.hurt(if item == Item::Drum { 0.015 } else { 0.006 }, 1); }
                self.events.push(Event::Knock { item, p });
                continue;
            }
            self.events.push(Event::Smash { item, p });
            let hard = match item { Item::Wreck | Item::Van => 1.0, Item::Rock => 0.7, Item::Board => 0.4, _ => 0.45 };
            if k > 2.0 { crash = crash.max(hard * (k / 16.0).clamp(0.3, 1.0)); }
        }
        if crash > 0.0 && run && self.grace <= 0.0 { self.crash(crash); }
    }

    /// Clipping posts are rubber: they fold under a car and whip back up.
    fn bend_posts(&mut self, dt: f32) {
        let cars = [Some(self.car.rigid()), self.rival.as_ref().map(|r| r.car.rigid())];
        for g in &mut self.gates {
            let mut down = false;
            for c in cars.iter().flatten() {
                let (f, d) = (c.q * Vec3::X, g.p - c.c);
                let (x, z) = (d.x * f.x + d.z * f.z, -d.x * f.z + d.z * f.x);
                if x.abs() < c.h.x + 0.12 && z.abs() < c.h.z + 0.12 && c.v.length_squared() > 1.0 {
                    let to = c.v.normalize() * 1.42;
                    g.sway = (to - g.lean) * 40.0;
                    down = true;
                }
            }
            if !down { let pull = g.lean * -260.0 - g.sway * 5.0; g.sway += pull * dt; }
            g.lean = (g.lean + g.sway * dt).clamp_length_max(1.45);
        }
    }

    fn corners(&mut self) {
        let s = self.car.s;
        if self.corner.is_none() {
            self.corner = self.track.corners.iter().find(|c| s >= c.s0 && s < c.s1).map(|c| (*c, false, true));
        }
        if let Some((c, slid, clean)) = &mut self.corner {
            if self.car.drifting && self.car.slip * c.dir > 0.25 { *slid = true; }
            if s >= c.s1 {
                if *slid && *clean {
                    self.streak += 1;
                    self.stats.best_streak = self.stats.best_streak.max(self.streak);
                    self.gain(0.020 + 0.005 * self.streak.min(8) as f32);
                    self.events.push(Event::CleanCorner { streak: self.streak });
                } else if !*slid { self.streak = 0; }
                self.corner = None;
            }
        }
    }

    /// Place clip posts and traffic along newly generated road.
    fn populate(&mut self) {
        let s = self.car.s;
        self.hazards.populate(&self.track, s);
        while let Some(c) = self.track.corners.iter().find(|c| c.id == self.next_corner).copied() {
            if c.s1 + 20.0 > self.track.head() || c.s1 + 20.0 > self.hazards.frontier() { break; }
            self.next_corner += 1;
            if c.s0 < 60.0 { continue; }
            let q = self.track.at(c.apex());
            self.gates.push(Gate { p: q.on(c.dir * (q.hw - 0.75)), s: c.apex(), side: c.dir, state: 0, glow: 0.0, lean: Vec3::ZERO, sway: Vec3::ZERO });
        }
        if self.next_corner < self.track.corners.front().map_or(0, |c| c.id) { self.next_corner = self.track.corners[0].id; }
        while s + 420.0 > self.next_traffic {
            let ramp = (self.next_traffic / 8000.0).min(1.0);
            let oncoming = self.rng.chance(0.4);
            let kind = self.rng.below(3) as u8;
            let t = Traffic { kind, s: self.next_traffic, lane: if oncoming { -2.9 } else { 2.9 }, speed: if oncoming { -self.rng.range(9.0, 13.0) } else { self.rng.range(13.0, 18.0) }, p: Vec3::ZERO, yaw: 0.0, done: false, tint: self.rng.below(6) as u8, gap: 99.0, pace: 0.0, v: Vec3::ZERO, yaw_rate: 0.0, loose: 0.0, turn: 0.0 };
            let t = Traffic { pace: t.speed, ..t };
            let blocked = self.hazards.closed(t.s - 25.0, t.s + 25.0, -1.0) || self.hazards.closed(t.s - 25.0, t.s + 25.0, 1.0);
            if self.phase != Phase::Attract && self.twist != Twist::OpenRoad && !blocked { self.traffic.push(t); }
            self.next_traffic += self.rng.range(lerp(210.0, 90.0, ramp), lerp(420.0, 210.0, ramp)) * if self.twist == Twist::RushHour { 0.5 } else { 1.0 };
        }
        if s > self.next_surprise && self.phase == Phase::Run { self.surprise(); }
        self.gates.retain(|g| g.s > s - 60.0);
        self.traffic.retain(|t| t.s > s - 60.0 && t.s > self.track.tail() + 10.0);
    }

    fn move_traffic(&mut self, dt: f32) {
        let (car, cs) = (self.car.rigid(), self.car.s);
        let mut near = 0;
        for i in 0..self.traffic.len() {
            // Vehicles queue short of a closure on their side. Same-way ones in the open lane hurry through it, and
            // oncoming ones wait at the far end, so the gap is never plugged when the player gets there.
            let t = self.traffic[i];
            let way = t.pace.signum();
            let mut top = t.pace.abs();
            let brake = |room: f32| (2.0 * 6.0 * (room - 1.0).max(0.0)).sqrt();
            for q in self.hazards.sets.iter().filter(|q| q.closed != 0.0) {
                let mouth = if way > 0.0 { q.s0 - 13.0 } else { q.s1 + 13.0 };
                let room = (mouth - t.s) * way;
                if way > 0.0 && q.closed * t.lane < 0.0 {
                    if t.s > q.s0 - 60.0 && t.s < q.s1 + 25.0 { top = self.target_speed + 4.0; }
                } else if room > -4.0 && room < 90.0 { top = top.min(brake(room)); }
            }
            for (j, o) in self.traffic.iter().enumerate() {
                let room = (o.s - t.s) * way;
                if j != i && o.lane * t.lane > 0.0 && room > 0.0 && room < 60.0 { let air = room - o.rigid().h.x - t.rigid().h.x; top = top.min(if air < 3.0 { o.speed.abs() * 0.6 } else { brake(air - 3.0) + o.speed.abs() }); }
            }
            let t = &mut self.traffic[i];
            let v = t.speed.abs();
            t.speed = way * (v + (top - v).clamp(-9.0 * dt, 5.0 * dt));
            if t.loose > 0.0 {
                // Knocked off its line: slides until the driver catches it, or stays where it stops.
                let mut r = t.rigid();
                r.skid(dt, 0.8);
                let q = self.track.at(t.s);
                r.walls(&q, 0.2, 0.25);
                t.take(&r);
                (t.s, t.lane) = self.track.project(t.p.x, t.p.z, t.s);
                let q = self.track.at(t.s);
                t.p.y = q.p.y + q.crown(t.lane);
                t.loose += dt;
                let rel = wrap_angle(t.yaw - q.h - if way < 0.0 { std::f32::consts::PI } else { 0.0 });
                t.speed = t.v.dot(Vec3::new(q.h.cos(), 0.0, q.h.sin()));
                if t.loose > 0.7 && rel.abs() < 0.5 && t.yaw_rate.abs() < 0.6 && t.speed * way > 2.0 { t.loose = 0.0; t.turn = rel; }
            } else {
                t.s += t.speed * dt;
                let q = self.track.at(t.s);
                let shift = (way * 2.9 - t.lane).clamp(-1.6 * dt, 1.6 * dt);
                t.lane += shift;
                t.turn = damp(t.turn, 0.0, 3.0, dt);
                let was = (t.p, t.yaw);
                t.p = q.on(t.lane);
                t.yaw = q.h + t.turn + if way < 0.0 { std::f32::consts::PI } else { 0.0 };
                let f = Vec3::new(q.h.cos(), 0.0, q.h.sin());
                t.v = f * t.speed;
                t.yaw_rate = if was.0 == Vec3::ZERO { 0.0 } else { (wrap_angle(t.yaw - was.1) / dt).clamp(-3.0, 3.0) };
            }
            if (t.s - cs).abs() > 14.0 { continue; }
            t.gap = t.gap.min(gap(&car, &t.rigid()));
            if !t.done && cs > t.s + 3.0 { t.done = true; if t.gap < 1.1 { near += 1; } }
        }
        if self.phase == Phase::Run {
            for _ in 0..near {
                self.stats.near += 1;
                self.pending += if self.twist == Twist::RushHour { 1140.0 } else { 380.0 };
                self.gain(0.02);
                self.chain(0.75);
                self.events.push(Event::NearMiss { combo: self.combo });
            }
        }
    }

    /// Every kilometre or so something out of the ordinary happens; never the same thing twice running.
    fn surprise(&mut self) {
        let s = self.car.s;
        self.next_surprise = s + self.rng.range(800.0, 1500.0);
        let mut k = self.rng.below(4) as u8;
        if k == self.last_surprise { k = (k + 1) % 4; }
        self.last_surprise = k;
        match k {
            0 => {
                let mut car = Car::new(&self.track, s + 75.0);
                car.bump(self.car.speed / 24.0, 0.0);
                self.traffic.retain(|t| (t.s - s - 75.0).abs() > 30.0);
                self.rival = Some(Rival { car, left: 32.0, tandem: 0.0, tint: 1 + self.rng.below(5) as u8 });
                self.events.push(Event::RivalAhead);
            }
            1 => {
                let speed = self.rng.range(12.0, 15.0);
                self.traffic.retain(|t| t.lane < 0.0 || t.s < s + 270.0 || t.s > s + 420.0);
                for i in 0..4 { self.traffic.push(Traffic { kind: 2, s: s + 300.0 + i as f32 * 26.0, lane: 2.9, speed, p: Vec3::ZERO, yaw: 0.0, done: false, tint: i, gap: 99.0, pace: speed, v: Vec3::ZERO, yaw_rate: 0.0, loose: 0.0, turn: 0.0 }); }
                self.events.push(Event::Convoy);
            }
            2 if self.climate.front != Front::Storm => {
                // A squall rolls in out of nowhere.
                self.climate.set(Front::Storm, 26.0);
                self.events.push(Event::Front(Front::Storm));
            }
            _ => { self.gain(0.10); self.rockets = true; }
        }
    }

    /// How much water stands on the road here: city streets are hosed down every night, the rest waits for rain.
    pub fn fill(&self, q: &crate::track::Sample) -> f32 { self.climate.pools.max(0.80 * q.weight(Region::City)) }

    fn move_rival(&mut self, dt: f32) {
        let Some(mut r) = self.rival.take() else { return };
        r.left -= dt;
        r.car.surface = self.car.surface;
        let (rs, rv) = (r.car.s, r.car.speed);
        let slow = self.traffic.iter().filter(|t| t.s > rs - 2.0 && t.s - rs < (rv - t.speed) * 1.5).min_by(|a, b| a.s.total_cmp(&b.s));
        let aim = self.hazards.line(rs, rv, 6.4).or(slow.map(|t| -t.lane.signum() * 2.9));
        let inp = autopilot(&r.car, &self.track, 0.4, aim);
        // Lets the player catch up, then keeps pace alongside for a while before easing off.
        let gap = r.car.s - self.car.s;
        let pace = self.target_speed + if r.left < 6.0 { -5.0 } else if gap > 25.0 { -4.0 } else if gap > 6.0 { -1.2 } else { -0.4 };
        r.car.step(dt, inp, &self.track, pace);
        let d = r.car.pos - self.car.pos;
        let dist = d.x.hypot(d.z);
        if self.phase == Phase::Run && self.car.drifting && r.car.drifting && dist < 11.0 {
            let was = r.tandem as u32;
            r.tandem += dt;
            self.stats.tandem += dt;
            self.pending += self.car.speed * 9.0 * dt;
            self.gain(0.05 * dt);
            if r.tandem as u32 > was { self.chain(0.5); self.events.push(Event::Tandem { seconds: r.tandem as u32 }); }
        }
        if gap < -14.0 {
            self.stats.rivals += 1;
            self.pending += 1500.0;
            self.gain(0.08);
            self.chain(1.0);
            self.events.push(Event::RivalGone { beaten: true });
        } else if r.left <= 0.0 && gap > 130.0 || gap > 260.0 || r.left < -25.0 {
            self.events.push(Event::RivalGone { beaten: false });
        } else { self.rival = Some(r); }
    }

    /// 0 calm .. 1 peak, for music and camera.
    pub fn intensity(&self) -> f32 {
        let c = ((self.mult - 1.0) / 7.0).clamp(0.0, 1.0);
        let d = if self.car.drifting { 0.25 } else { 0.0 };
        (0.25 + 0.5 * c + d).min(1.0)
    }

    /// Autopilot used by attract mode and balance tests.
    /// Where to be on the road to miss what is coming.
    pub fn clear_line(&self) -> Option<f32> {
        let (s, v) = (self.car.s, self.car.speed);
        let hw = self.track.at(s).hw;
        let ahead = self.traffic.iter().filter(|t| t.s > s - 2.0 && t.s - s < (v - t.speed) * 1.5).min_by(|a, b| a.s.total_cmp(&b.s));
        self.hazards.line(s, v, hw).or(ahead.map(|t| -t.lane.signum() * 2.7))
    }
    pub fn bot(&self) -> Input {
        let (c, i) = (&self.car, autopilot(&self.car, &self.track, 1.6, self.clear_line()));
        // Saves the bottle for a clear straight, then uses it properly.
        let open = !c.drifting && wanted(c, &self.track, 1.6, None).is_none() && self.track.at(c.s + c.speed * 1.6).k.abs() * c.speed * c.speed < 8.0;
        Input { nitro: open && (c.nitro > 0.45 || c.burn > 0.5 && c.nitro > 0.0), ..i }
    }
}

/// The slide angle that would carry the car round what is ahead, or None where no slide is needed. Signed like `Car::slip`.
/// `line`: how far inside a bend to run; `aim`: a lateral position that overrides it.
pub fn wanted(c: &Car, track: &Track, line: f32, aim: Option<f32>) -> Option<f32> {
    let v = c.speed;
    let (near, far) = (track.at(c.s + v * 0.30), track.at(c.s + v * 0.62));
    let k = if near.k.abs() > far.k.abs() { near.k } else { far.k };
    let need = k.abs() * v * v;
    if need < if c.drifting { 6.0 } else { 10.0 } { return None; }
    let (d, t) = (k.signum(), c.tuning);
    let want = ((need - t.drift_lo) / (t.drift_hi - t.drift_lo)).clamp(0.0, 1.0);
    let herr = wrap_angle(track.at(c.s).h - c.vdir) * d;
    let target = aim.unwrap_or(d * line);
    Some(d * (0.12 + (t.slip_max - 0.12) * want + (target - c.lat) * d * 0.055 + herr * 0.85).clamp(0.24, 0.92))
}
pub fn autopilot(c: &Car, track: &Track, line: f32, aim: Option<f32>) -> Input {
    let v = c.speed;
    let want = wanted(c, track, line, aim);
    if c.drifting {
        let w = want.unwrap_or(0.0);
        // The steady push of the throttle has to be held against.
        let e = w - c.aim;
        let gas = if want.is_none() && c.aim.abs() < 0.3 { 0.35 } else if c.aim.abs() > w.abs() + 0.35 { 0.4 } else { 1.0 };
        return Input { gas, steer: (e * 3.6 - c.aim_v * 0.45 - if want.is_some() { c.aim.signum() * 0.12 } else { 0.0 }).clamp(-1.0, 1.0), ..Default::default() };
    }
    if let Some(w) = want { return Input { gas: 1.0, steer: w.signum(), kick: v > 13.5, ..Default::default() }; }
    let k = track.at(c.s + v * 0.7).k;
    let herr = wrap_angle(track.at(c.s + v * 0.3).h - c.vdir);
    let ask = k + herr * 0.050 - if let Some(a) = aim { (c.lat - a) * 0.0030 } else { c.lat * 0.0012 };
    Input { gas: 1.0, steer: (ask * v * v / c.tuning.grip).clamp(-1.0, 1.0), ..Default::default() }
}
