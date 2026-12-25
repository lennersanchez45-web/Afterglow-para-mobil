//! Weather that lives and changes during a run. It belongs to the simulation, so grip, puddles, sound and picture all follow the same rain.
use crate::math::*;
use crate::track::{Region, Weather};

#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub enum Front { Clear, Mist, Rain, Storm }

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Bolt { /// Compass bearing in the world, radians from +X.
    pub bearing: f32, pub km: f32, pub seed: f32 }

#[derive(Clone)]
pub struct Climate {
    pub front: Front,
    /// Falling rain, fog, cloud and storm strength, all 0..1 and always moving smoothly.
    pub rain: f32,
    pub mist: f32,
    pub cloud: f32,
    pub storm: f32,
    /// Water film on the road, and standing water. Both gather slowly and take far longer to dry.
    pub wet: f32,
    pub pools: f32,
    /// Wind over the ground, m/s, along +X and +Z.
    pub wind: (f32, f32),
    /// Seconds until the next front.
    pub left: f32,
    next_bolt: f32,
    age: f32,
    /// A run that is wet from start to finish.
    soaked: bool,
    rng: Rng,
}

impl Climate {
    pub fn new(seed: u64, zone: Weather, soaked: bool) -> Self {
        let mut rng = Rng::new(seed ^ 0xC11A_7E);
        let front = if soaked { Front::Storm } else { match zone { Weather::Clear => Front::Clear, Weather::Mist => Front::Mist, Weather::Rain => Front::Rain } };
        let left = rng.range(26.0, 40.0);
        let mut c = Climate { front, rain: 0.0, mist: 0.0, cloud: 0.0, storm: 0.0, wet: 0.0, pools: 0.0, wind: (0.0, 0.0), left, next_bolt: 4.0, age: 0.0, soaked, rng };
        c.settle();
        c
    }
    /// Jump to the end state of the current front: used at the start of a run, and by tests and tools.
    pub fn settle(&mut self) {
        let t = self.target();
        (self.rain, self.mist, self.cloud, self.storm) = (t[0], t[1], t[2], t[3]);
        self.wet = if t[0] > 0.0 { 1.0 } else { 0.35 * t[1] };
        self.pools = if t[0] > 0.0 { 0.55 + 0.45 * t[3] } else { 0.0 };
        self.wind = self.blow();
    }
    pub fn set(&mut self, front: Front, seconds: f32) { self.front = front; self.left = seconds; }
    /// Rain, mist, cloud, storm.
    fn target(&self) -> [f32; 4] {
        match self.front { Front::Clear => [0.0, 0.0, 0.0, 0.0], Front::Mist => [0.0, 1.0, 0.45, 0.0], Front::Rain => [0.60, 0.50, 0.75, 0.0], Front::Storm => [1.0, 0.70, 1.0, 1.0] }
    }
    fn blow(&self) -> (f32, f32) {
        let gust = 1.0 + 0.5 * (vnoise(self.age * 0.45, 3.0) - 0.5) * (1.0 + self.storm);
        let a = 2.5 + 0.9 * (vnoise(self.age * 0.03, 9.0) - 0.5);
        let v = (1.6 + 2.0 * self.rain + 7.0 * self.storm) * gust;
        (a.cos() * v, a.sin() * v)
    }
    fn next(&mut self, region: Region, zone: Weather) -> Front {
        // What tends to follow what: clear, mist, rain, storm.
        let mut w = match self.front { Front::Clear => [0.0, 0.42, 0.50, 0.08], Front::Mist => [0.50, 0.0, 0.42, 0.08], Front::Rain => [0.38, 0.22, 0.0, 0.40], Front::Storm => [0.25, 0.15, 0.60, 0.0] };
        match region { Region::City => w[2] *= 1.8, Region::Pass => w[1] *= 1.8, Region::Coast => w[0] *= 1.5, Region::Bridge => w[3] *= 1.6 }
        match zone { Weather::Clear => w[0] *= 1.6, Weather::Mist => w[1] *= 1.6, Weather::Rain => w[2] *= 1.6 }
        if self.soaked { w = [0.0, 0.0, if self.front == Front::Rain { 0.0 } else { 1.0 }, if self.front == Front::Rain { 1.0 } else { 0.0 }]; }
        let mut pick = self.rng.f() * w.iter().sum::<f32>();
        for (i, k) in w.iter().enumerate() { pick -= k; if pick <= 0.0 && *k > 0.0 { return [Front::Clear, Front::Mist, Front::Rain, Front::Storm][i]; } }
        Front::Clear
    }
    /// Advance the weather. Returns a lightning strike when one happens.
    pub fn step(&mut self, dt: f32, region: Region, zone: Weather, heading: f32) -> Option<Bolt> {
        self.age += dt;
        self.left -= dt;
        if self.left <= 0.0 {
            self.front = self.next(region, zone);
            self.left = match self.front { Front::Storm => self.rng.range(20.0, 32.0), Front::Mist => self.rng.range(20.0, 34.0), _ => self.rng.range(26.0, 46.0) };
        }
        let t = self.target();
        // Cloud comes first, rain follows once it has closed in; both leave in the opposite order.
        self.cloud = damp(self.cloud, t[1].max(t[2]).min(t[2] + 0.2), 0.30, dt);
        let open = smooth(0.35, 0.65, self.cloud);
        self.rain = damp(self.rain, t[0] * open, 0.42, dt);
        self.mist = damp(self.mist, t[1], 0.20, dt);
        self.storm = damp(self.storm, t[3], 0.35, dt);
        let r = self.rain;
        self.wet = (self.wet + (r * 0.24 * (1.05 - self.wet) - 0.020 * (1.0 - smooth(0.0, 0.25, r)) * (1.3 - 0.6 * self.mist)) * dt).clamp(0.22 * self.mist, 1.0);
        self.pools = (self.pools + (r * 0.075 * (1.05 - self.pools) - 0.014 * (1.0 - smooth(0.0, 0.25, r))) * dt).clamp(0.0, 1.0);
        self.wind = self.blow();
        self.next_bolt -= dt * smooth(0.35, 0.8, self.storm);
        if self.next_bolt > 0.0 { return None; }
        self.next_bolt = self.rng.range(2.6, 8.5);
        Some(Bolt { bearing: heading + self.rng.range(-0.62, 0.62), km: self.rng.range(0.7, 4.5), seed: self.rng.range(1.0, 90.0) })
    }
    /// Tyre grip on open road. Tunnels stay dry.
    pub fn grip(&self, sheltered: bool) -> f32 {
        if sheltered { 1.0 } else { 1.0 - 0.105 * self.wet - 0.035 * self.pools }
    }
}
