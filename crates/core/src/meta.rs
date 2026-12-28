//! Persistent progression: unlocks, missions, medals. Serialised as plain `key=value` lines so any platform can store it.
use crate::car::{Tuning, Voice};
use crate::game::*;
use crate::math::Rng;
use crate::track::Region;

#[derive(Clone, Copy, Debug)]
pub struct CarSpec {
    pub name: &'static str,
    pub blurb: &'static str,
    pub cost: u32,
    /// Linear RGB paint, metallic flake, rim colour.
    pub paint: [f32; 3],
    pub flake: f32,
    pub rim: [f32; 3],
    pub wheel: u8,
    /// Front and rear axle positions, then half the front and rear track, in metres.
    pub axles: [f32; 4],
    /// Exhaust tip: distance behind the centre, offset to the right, and whether there is a second one opposite.
    pub exhaust: (f32, f32, bool),
    /// Height of the pipe's mouth above the road.
    pub pipe: f32,
    pub tuning: Tuning,
}
const T: Tuning = Tuning { grip: 20.0, drift_lo: 4.0, drift_hi: 31.0, slip_min: 0.28, slip_max: 0.92, assist: 0.45, turn: 1.0, inertia: 1.0, flick: 0.24, bite: 1.0, power: 1.0, roll: 1.0, stiff: 1.0, mass: 1.0, gearing: 1.0, cruise: 0.0, voice: Voice::Four };
pub const CARS: [CarSpec; 6] = [
    CarSpec { name: "Alba", blurb: "Light, balanced, forgiving", cost: 0, wheel: 0, axles: [1.262, -1.262, 0.799, 0.824], exhaust: (2.245, -0.44, false), pipe: 0.285, paint: [0.80, 0.77, 0.71], flake: 0.0, rim: [0.62, 0.40, 0.12], tuning: Tuning { cruise: 1.0, ..T } },
    // Featherweight: darts in, screams, bounces off the walls.
    CarSpec { name: "Cinder", blurb: "Featherweight. Darts into hairpins and lives at the redline", cost: 250, wheel: 1, axles: [1.2, -1.2, 0.768, 0.795], exhaust: (2.197, -0.44, false), pipe: 0.285, paint: [0.62, 0.05, 0.02], flake: 0.25, rim: [0.75, 0.75, 0.78],
        tuning: Tuning { grip: 21.0, drift_hi: 32.5, assist: 0.40, turn: 1.18, inertia: 0.78, flick: 0.19, bite: 1.08, power: 0.88, roll: 1.35, stiff: 1.15, mass: 0.78, gearing: 0.84, voice: Voice::HighRev, ..T } },
    // Long, stable, floaty: huge lazy slides.
    CarSpec { name: "Tidewater", blurb: "Long and planted. Holds endless shallow slides", cost: 600, wheel: 2, axles: [1.275, -1.275, 0.817, 0.856], exhaust: (2.298, -0.44, false), pipe: 0.305, paint: [0.015, 0.16, 0.26], flake: 0.6, rim: [0.85, 0.80, 0.70],
        tuning: Tuning { slip_min: 0.20, slip_max: 0.84, drift_lo: 3.0, drift_hi: 30.0, assist: 0.50, turn: 0.88, inertia: 1.28, flick: 0.28, bite: 0.82, power: 1.08, roll: 1.20, stiff: 0.82, mass: 1.15, gearing: 1.12, voice: Voice::Six, ..T } },
    // Big saloon on soft springs: heaves its weight from side to side.
    CarSpec { name: "Violetta", blurb: "Throws its weight. Made for switchbacks", cost: 1200, wheel: 2, axles: [1.365, -1.365, 0.800, 0.846], exhaust: (2.428, -0.44, false), pipe: 0.272, paint: [0.10, 0.02, 0.20], flake: 0.8, rim: [0.70, 0.72, 0.78],
        tuning: Tuning { slip_max: 0.98, drift_hi: 32.5, assist: 0.38, turn: 1.08, inertia: 1.10, flick: 0.15, bite: 1.02, power: 1.05, roll: 1.55, stiff: 0.78, mass: 1.25, gearing: 1.0, voice: Voice::SixTurbo, ..T } },
    // Low, flat, sharp.
    CarSpec { name: "Citrine", blurb: "Low and razor sharp. Grips hard between drifts", cost: 2200, wheel: 1, axles: [1.212, -1.212, 0.806, 0.844], exhaust: (2.118, -0.44, false), pipe: 0.285, paint: [0.80, 0.42, 0.01], flake: 0.3, rim: [0.03, 0.03, 0.035],
        tuning: Tuning { grip: 23.0, drift_hi: 32.0, assist: 0.35, turn: 1.22, inertia: 0.86, flick: 0.20, bite: 1.10, power: 1.10, roll: 0.55, stiff: 1.40, mass: 0.92, gearing: 0.92, voice: Voice::Rotary, ..T } },
    // Too much of everything.
    CarSpec { name: "Nocturne", blurb: "Brutal power, little to save you", cost: 4000, wheel: 0, axles: [1.332, -1.332, 0.812, 0.874], exhaust: (2.356, -0.44, false), pipe: 0.330, paint: [0.010, 0.055, 0.34], flake: 0.7, rim: [0.46, 0.27, 0.10],
        tuning: Tuning { grip: 21.0, drift_hi: 35.0, slip_max: 1.02, assist: 0.32, turn: 1.05, inertia: 1.12, flick: 0.22, bite: 0.92, power: 1.24, roll: 0.80, stiff: 1.20, mass: 1.35, gearing: 1.08, voice: Voice::Eight, ..T } },
];

/// A paint to choose in the garage: linear RGB and metallic flake.
impl CarSpec {
    /// The colour of the driver's stripes: the paint, brightened if it is dark; a car without much colour of its own lends them that of its wheels, or else orange.
    pub fn accent(&self) -> [f32; 3] {
        let vivid = |c: [f32; 3]| { let (hi, lo) = (c.iter().fold(0.0f32, |a, b| a.max(*b)), c.iter().fold(1.0f32, |a, b| a.min(*b))); (hi - lo > 0.45 * hi && hi > 0.08).then(|| c.map(|x| x * (0.55 / hi).max(1.0).min(3.2))) };
        vivid(self.paint).or_else(|| vivid(self.rim)).unwrap_or([0.72, 0.16, 0.02])
    }
    pub fn engine(&self) -> &'static str {
        match self.tuning.voice { Voice::Four => "Turbo four", Voice::HighRev => "High-revving four", Voice::Six => "Big turbo straight six", Voice::SixTurbo => "Turbo straight six", Voice::Rotary => "Twin-turbo rotary", Voice::Eight => "Twin-turbo straight six" }
    }
    /// Power, grip, agility and how much it forgives, each from 0.2 for the least of the six to 1 for the most. Straight from what the physics uses.
    pub fn stats(&self) -> [f32; 4] {
        let f: [fn(&Tuning) -> f32; 4] = [|t| t.power, |t| t.grip, |t| t.turn / t.inertia, |t| t.assist];
        f.map(|f| {
            let all = CARS.map(|c| f(&c.tuning));
            let (lo, hi) = all.iter().fold((f32::MAX, f32::MIN), |(a, b), x| (a.min(*x), b.max(*x)));
            0.2 + 0.8 * (f(&self.tuning) - lo) / (hi - lo).max(1e-6)
        })
    }
}
#[derive(Clone, Copy, Debug)]
pub struct Paint { pub name: &'static str, pub rgb: [f32; 3], pub flake: f32 }
const fn pt(name: &'static str, rgb: [f32; 3], flake: f32) -> Paint { Paint { name, rgb, flake } }
const WHITE: Paint = pt("Chalk white", [0.80, 0.80, 0.78], 0.05);
const SILVER: Paint = pt("Silver", [0.46, 0.48, 0.50], 0.95);
const GUN: Paint = pt("Gunmetal", [0.085, 0.092, 0.105], 0.9);
const BLACK: Paint = pt("Black pearl", [0.008, 0.008, 0.012], 0.55);
/// What each car can wear. The first is the paint it is known by.
pub const PAINTS: [[Paint; 6]; 6] = [
    [pt("Ivory", CARS[0].paint, CARS[0].flake), pt("Lagoon", [0.01, 0.20, 0.30], 0.6), pt("Signal red", [0.52, 0.02, 0.012], 0.1), pt("Mint", [0.22, 0.52, 0.38], 0.15), SILVER, BLACK],
    [pt("Ember red", CARS[1].paint, CARS[1].flake), WHITE, pt("Moss", [0.05, 0.11, 0.045], 0.3), pt("Sand", [0.52, 0.38, 0.20], 0.2), pt("Night blue", [0.010, 0.035, 0.16], 0.5), BLACK],
    [pt("Deep teal", CARS[2].paint, CARS[2].flake), pt("Sunset orange", [0.72, 0.15, 0.012], 0.45), WHITE, pt("Cherry", [0.28, 0.008, 0.02], 0.65), SILVER, BLACK],
    [pt("Dusk violet", CARS[3].paint, CARS[3].flake), WHITE, pt("Rose", [0.62, 0.17, 0.22], 0.5), pt("Bottle green", [0.008, 0.075, 0.045], 0.7), GUN, pt("Champagne", [0.48, 0.38, 0.25], 0.9)],
    [pt("Sunflower", CARS[4].paint, CARS[4].flake), pt("Signal red", [0.52, 0.015, 0.012], 0.2), pt("Cobalt", [0.012, 0.09, 0.46], 0.5), WHITE, pt("Lime", [0.30, 0.52, 0.02], 0.35), BLACK],
    [pt("Midnight blue", CARS[5].paint, CARS[5].flake), SILVER, WHITE, pt("Plum", [0.085, 0.012, 0.12], 0.85), pt("Copper", [0.40, 0.13, 0.035], 0.9), BLACK],
];

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[repr(u8)]
pub enum Goal { Score, DriftMetres, Clips, Switches, NearMisses, Threaded, Mult, Streak, Distance, AfterglowTime, Regions }
#[derive(Clone, Copy, Debug)]
pub struct Mission { pub goal: Goal, pub target: u32, pub total: bool, pub progress: u32, pub reward: u32 }
impl Mission {
    pub fn text(&self) -> String {
        let n = self.target;
        let run = if self.total { "" } else { " in one run" };
        match self.goal {
            Goal::Score => format!("Score {} in one run", group(n)),
            Goal::DriftMetres => format!("Drift {} m{run}", group(n)),
            Goal::Clips => format!("Hit {n} clip posts{run}"),
            Goal::Switches => format!("Land {n} switchbacks{run}"),
            Goal::NearMisses => format!("Get {n} near misses{run}"),
            Goal::Threaded => format!("Slip past {n} road blocks untouched{run}"),
            Goal::Mult => format!("Reach a x{n} multiplier"),
            Goal::Streak => format!("Drift {n} clean corners in a row"),
            Goal::Distance => format!("Travel {} m in one run", group(n)),
            Goal::AfterglowTime => format!("Spend {n} seconds in Afterglow{run}"),
            Goal::Regions => format!("Pass through {n} areas in one run"),
        }
    }
    pub fn done(&self) -> bool { self.progress >= self.target }
}
pub fn group(n: u32) -> String {
    let s = n.to_string();
    let mut o = String::new();
    for (i, c) in s.chars().enumerate() {
        if i > 0 && (s.len() - i) % 3 == 0 { o.push(','); }
        o.push(c);
    }
    o
}

#[derive(Clone, Debug)]
pub struct Profile {
    pub embers: u32,
    pub best: u32,
    pub best_distance: u32,
    pub runs: u32,
    pub car: usize,
    /// Paint chosen for each car, an index into `PAINTS`.
    pub paints: [u8; CARS.len()],
    pub owned: u32,
    pub reached: u32,
    pub medals: [u8; 4],
    pub stage_best: [u32; 4],
    pub daily_day: u32,
    pub daily_best: u32,
    pub level: u32,
    pub missions: [Mission; 3],
}
#[derive(Clone, Debug, Default)]
pub struct Report { pub best: bool, pub embers: u32, pub completed: Vec<String>, pub unlocked: Vec<String> }

fn mission(level: u32, slot: u32) -> Mission {
    let mut r = Rng::from2(0x5EED, level as i32, slot as i32);
    let hard = 1.0 + (level as f32) * 0.16;
    let total = r.chance(0.35);
    let k = if total { 3.0 } else { 1.0 };
    let pool = [(Goal::Score, 30_000.0, false), (Goal::DriftMetres, 700.0, total), (Goal::Clips, 6.0, total), (Goal::Switches, 4.0, total), (Goal::NearMisses, 3.0, total), (Goal::Threaded, 4.0, total), (Goal::Mult, 5.0, false), (Goal::Streak, 5.0, false), (Goal::Distance, 1800.0, false), (Goal::AfterglowTime, 6.0, total), (Goal::Regions, 2.0, false)];
    // Slots draw from disjoint thirds so three active missions never repeat a goal.
    let i = (r.below(4) * 3 + slot as usize) % pool.len();
    let (goal, base, tot) = pool[i];
    let mut t = base * if goal == Goal::Regions { 1.0 + level as f32 * 0.08 } else { hard } * if tot { k } else { 1.0 };
    t = if t > 1000.0 { (t / 100.0).round() * 100.0 } else { t.round() };
    if goal == Goal::Mult { t = t.min(20.0); }
    Mission { goal, target: t as u32, total: tot, progress: 0, reward: 60 + level * 12 }
}

/// Every car is open from the first visit.
const ALL: u32 = (1 << CARS.len()) - 1;
impl Default for Profile {
    fn default() -> Self {
        Profile { embers: 0, best: 0, best_distance: 0, runs: 0, car: 0, paints: [0; CARS.len()], owned: ALL, reached: 1, medals: [0; 4], stage_best: [0; 4], daily_day: 0, daily_best: 0, level: 0, missions: [mission(0, 0), mission(0, 1), mission(0, 2)] }
    }
}
impl Profile {
    pub fn spec(&self) -> &'static CarSpec { &CARS[self.car.min(CARS.len() - 1)] }
    /// Car `i` as it leaves the garage, in the paint chosen for it.
    pub fn dressed(&self, i: usize) -> CarSpec {
        let i = i.min(CARS.len() - 1);
        let p = PAINTS[i][self.paints[i] as usize % PAINTS[i].len()];
        CarSpec { paint: p.rgb, flake: p.flake, ..CARS[i] }
    }
    pub fn owns(&self, i: usize) -> bool { self.owned >> i & 1 == 1 }
    pub fn unlocked(&self, r: Region) -> bool { self.reached >> (r as u32) & 1 == 1 }
    /// Select a car, buying it first if affordable. Returns false if it stays locked.
    pub fn choose(&mut self, i: usize) -> bool {
        if i >= CARS.len() { return false; }
        if !self.owns(i) {
            if self.embers < CARS[i].cost { return false; }
            self.embers -= CARS[i].cost;
            self.owned |= 1 << i;
        }
        self.car = i;
        true
    }
    pub fn reach(&mut self, r: Region) -> bool {
        let new = !self.unlocked(r);
        self.reached |= 1 << r as u32;
        new
    }
    pub fn finish(&mut self, g: &Game) -> Report {
        let s = &g.stats;
        let score = g.score as u32;
        let mut rep = Report::default();
        self.runs += 1;
        self.best_distance = self.best_distance.max(s.distance as u32);
        // Embers, the garage currency, come from driving well.
        let mut earned = (s.drift_metres / 14.0) as u32 + s.clips * 2 + (g.score / 4000.0) as u32;
        match g.mode {
            Mode::Journey(_) => { rep.best = score > self.best; self.best = self.best.max(score); }
            Mode::Daily(d) => {
                if self.daily_day != d { self.daily_day = d; self.daily_best = 0; }
                rep.best = score > self.daily_best;
                self.daily_best = self.daily_best.max(score);
            }
            Mode::Stage(r) => {
                let i = r as usize;
                rep.best = score > self.stage_best[i];
                self.stage_best[i] = self.stage_best[i].max(score);
                if g.medal > self.medals[i] {
                    earned += (g.medal - self.medals[i]) as u32 * 80;
                    self.medals[i] = g.medal;
                }
            }
        }
        for m in &mut self.missions {
            let v = match m.goal {
                Goal::Score => score, Goal::DriftMetres => s.drift_metres as u32, Goal::Clips => s.clips, Goal::Switches => s.switches, Goal::NearMisses => s.near, Goal::Threaded => s.threaded,
                Goal::Mult => s.best_mult as u32, Goal::Streak => s.best_streak, Goal::Distance => s.distance as u32, Goal::AfterglowTime => s.afterglow_time as u32, Goal::Regions => s.regions,
            };
            m.progress = if m.total { m.progress + v } else { m.progress.max(v) }.min(m.target);
        }
        for i in 0..3 {
            if self.missions[i].done() {
                rep.completed.push(self.missions[i].text());
                earned += self.missions[i].reward;
                self.level += 1;
                self.missions[i] = mission(self.level, i as u32);
            }
        }
        for (i, c) in CARS.iter().enumerate() {
            if !self.owns(i) && self.embers < c.cost && self.embers + earned >= c.cost { rep.unlocked.push(format!("{} is ready to unlock", c.name)); }
        }
        self.embers += earned;
        rep.embers = earned;
        rep
    }
    pub fn save(&self) -> String {
        let a = |v: &[u32]| v.iter().map(|x| x.to_string()).collect::<Vec<_>>().join(",");
        let mut o = String::from("v=1\n");
        for (k, v) in [("embers", self.embers), ("best", self.best), ("best_distance", self.best_distance), ("runs", self.runs), ("car", self.car as u32), ("owned", self.owned), ("reached", self.reached), ("daily_day", self.daily_day), ("daily_best", self.daily_best), ("level", self.level)] {
            o += &format!("{k}={v}\n");
        }
        o += &format!("medals={}\n", a(&self.medals.map(|x| x as u32)));
        o += &format!("stage_best={}\n", a(&self.stage_best));
        o += &format!("paints={}\n", a(&self.paints.map(|x| x as u32)));
        for m in &self.missions { o += &format!("mission={}\n", a(&[m.goal as u32, m.target, m.total as u32, m.progress, m.reward])); }
        o
    }
    pub fn load(text: &str) -> Self {
        use Goal::*;
        let goals = [Score, DriftMetres, Clips, Switches, NearMisses, Threaded, Mult, Streak, Distance, AfterglowTime, Regions];
        let mut p = Profile::default();
        let mut mi = 0;
        for line in text.lines() {
            let Some((k, v)) = line.split_once('=') else { continue };
            let n: Vec<u32> = v.split(',').filter_map(|x| x.trim().parse().ok()).collect();
            let Some(&x) = n.first() else { continue };
            match k {
                "embers" => p.embers = x, "best" => p.best = x, "best_distance" => p.best_distance = x, "runs" => p.runs = x, "car" => p.car = (x as usize).min(CARS.len() - 1),
                "owned" => p.owned = x | ALL, "reached" => p.reached = x | 1, "daily_day" => p.daily_day = x, "daily_best" => p.daily_best = x, "level" => p.level = x,
                "medals" if n.len() == 4 => for i in 0..4 { p.medals[i] = n[i].min(3) as u8 },
                "stage_best" if n.len() == 4 => p.stage_best.copy_from_slice(&n),
                "paints" if n.len() == CARS.len() => for i in 0..CARS.len() { p.paints[i] = (n[i] as usize % PAINTS[i].len()) as u8 },
                "mission" if n.len() == 5 && mi < 3 && (x as usize) < goals.len() => { p.missions[mi] = Mission { goal: goals[x as usize], target: n[1].max(1), total: n[2] > 0, progress: n[3], reward: n[4] }; mi += 1; }
                _ => {}
            }
        }
        if !p.owns(p.car) { p.car = 0; }
        p
    }
}
