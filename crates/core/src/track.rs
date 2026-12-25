//! Endless road generation: a journey of regions, each with its own corner grammar.
use crate::math::*;
use glam::Vec3;
use std::collections::VecDeque;

pub const DS: f32 = 2.0;
/// Heading never strays further than this from the sunset, so the road cannot cross itself.
pub const MAX_HEADING: f32 = 1.18;
/// Land is shaped by all the road around it, so the road is known well beyond what can be seen.
const LOOK_AHEAD: f32 = 7000.0;
const KEEP_BEHIND: f32 = 700.0;

#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
#[repr(u8)]
pub enum Region {
    Coast = 0,
    Pass = 1,
    City = 2,
    Bridge = 3,
}
impl Region {
    pub const ALL: [Region; 4] = [Region::Coast, Region::Pass, Region::City, Region::Bridge];
    pub fn name(self) -> &'static str {
        ["Golden Coast", "Maple Pass", "Neon City", "Harbour Bridge"][self as usize]
    }
    /// Road height the region settles towards, metres above the sea.
    fn altitude(self) -> f32 {
        [20.0, 46.0, 5.0, 30.0][self as usize]
    }
    /// Sun elevation in degrees when the light meter is empty / full.
    pub fn sun_range(self) -> (f32, f32) {
        [(-5.0, 13.0), (-5.0, 15.0), (-9.0, -1.0), (-7.0, 3.5)][self as usize]
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[repr(u8)]
pub enum Weather {
    Clear = 0,
    Mist = 1,
    Rain = 2,
}

#[derive(Clone, Copy, Debug)]
pub struct Zone {
    pub region: Region,
    pub weather: Weather,
    pub s0: f32,
    pub s1: f32,
    pub tunnel: Option<(f32, f32)>,
}

#[derive(Clone, Copy, Debug)]
pub struct Sample {
    pub p: Vec3,
    pub h: f32,
    pub k: f32,
    pub s: f32,
    /// Half width of the drivable surface, up to the barriers.
    pub hw: f32,
    pub ra: Region,
    pub rb: Region,
    pub t: f32,
    pub tunnel: bool,
    /// Side of the street that opens onto a river: -1 left, 1 right, 0 neither.
    pub river: i8,
}
impl Sample {
    /// The road is higher in the middle, so water runs off: height of the surface at `lat` above the centre line `p`.
    pub fn crown(&self, lat: f32) -> f32 { let f = lat / (self.hw + 0.5); 0.05 * (1.0 - f * f).max(0.0) }
    /// A point on the road surface.
    pub fn on(&self, lat: f32) -> Vec3 { self.at(lat, self.crown(lat)) }
    pub fn region(&self) -> Region {
        if self.t > 0.5 { self.rb } else { self.ra }
    }
    pub fn weight(&self, r: Region) -> f32 {
        (if self.ra == r { 1.0 - self.t } else { 0.0 }) + (if self.rb == r { self.t } else { 0.0 })
    }
    pub fn right(&self) -> Vec3 {
        Vec3::new(-self.h.sin(), 0.0, self.h.cos())
    }
    pub fn at(&self, l: f32, y: f32) -> Vec3 {
        self.p + self.right() * l + Vec3::Y * y
    }
}

#[derive(Clone, Copy, Debug)]
pub struct Corner {
    pub id: u32,
    pub s0: f32,
    pub s1: f32,
    pub dir: f32,
    pub angle: f32,
    pub radius: f32,
}
impl Corner {
    pub fn apex(&self) -> f32 {
        self.s0 + (self.s1 - self.s0) * 0.52
    }
}

#[derive(Clone, Copy, Debug)]
enum Seg {
    Line(f32),
    Turn { angle: f32, accel: f32 },
}

#[derive(Clone)]
pub struct Track {
    pub samples: VecDeque<Sample>,
    pub base: usize,
    pub corners: VecDeque<Corner>,
    pub zones: VecDeque<Zone>,
    rng: Rng,
    queue: VecDeque<Seg>,
    /// Curvature plan for the segment being laid: (length left, k0, k1)
    ramps: VecDeque<(f32, f32, f32, f32)>,
    slope: f32,
    last_dir: f32,
    river: i8,
    next_corner: u32,
    pub only: Option<Region>,
    pub seed: u64,
    /// Fixed first-ever journey, so newcomers see every area in a good order.
    tour: bool,
    bag: Vec<Region>,
    /// Forces rain everywhere (the Slick twist).
    wet: bool,
}

/// Cruising speed the road is designed around at distance `s`.
pub fn design_speed(s: f32) -> f32 {
    31.0 + 15.0 * (1.0 - (-s.max(0.0) / 5200.0).exp())
}

impl Track {
    pub fn new(seed: u64, start: Region, only: bool) -> Self {
        Self::with(seed, start, only, true, false)
    }
    pub fn with(seed: u64, start: Region, only: bool, tour: bool, wet: bool) -> Self {
        let mut t = Track {
            samples: VecDeque::new(), base: 0, corners: VecDeque::new(), zones: VecDeque::new(), rng: Rng::new(seed), queue: VecDeque::new(),
            ramps: VecDeque::new(), slope: 0.0, last_dir: -1.0, river: 0, next_corner: 0, only: only.then_some(start), seed, tour, bag: vec![], wet,
        };
        let w = if wet || start == Region::City { Weather::Rain } else { Weather::Clear };
        let first = if tour { 1150.0 } else { t.rng.range(650.0, 1300.0) };
        t.zones.push_back(Zone { region: start, weather: w, s0: -200.0, s1: first, tunnel: None });
        let s0 = -160.0;
        t.samples.push_back(Sample { p: Vec3::new(s0, start.altitude(), 0.0), h: 0.0, k: 0.0, s: s0, hw: 6.4, ra: start, rb: start, t: 0.0, tunnel: false, river: 0 });
        t.queue.push_back(Seg::Line(-s0 + 70.0));
        t.extend(LOOK_AHEAD);
        t
    }

    pub fn head(&self) -> f32 {
        self.samples.back().unwrap().s
    }
    pub fn tail(&self) -> f32 {
        self.samples.front().unwrap().s
    }
    /// Keep the road generated ahead of `s` and forget what is far behind.
    pub fn advance(&mut self, s: f32) {
        self.extend(s + LOOK_AHEAD);
        while self.samples.front().is_some_and(|q| q.s < s - KEEP_BEHIND) {
            self.samples.pop_front();
            self.base += 1;
        }
        while self.corners.front().is_some_and(|c| c.s1 < s - KEEP_BEHIND) {
            self.corners.pop_front();
        }
        while self.zones.len() > 1 && self.zones[0].s1 < s - KEEP_BEHIND - 100.0 {
            self.zones.pop_front();
        }
    }
    pub fn zone(&self, s: f32) -> &Zone {
        self.zones.iter().find(|z| s < z.s1).unwrap_or(self.zones.back().unwrap())
    }

    fn extend(&mut self, to: f32) {
        while self.head() < to {
            self.step();
        }
    }

    fn plan_zone(&mut self) {
        let last = *self.zones.back().unwrap();
        let region = match self.only {
            Some(r) => r,
            None if self.tour && last.s0 < 3500.0 => match last.region {
                Region::Coast => Region::Pass,
                Region::Pass => Region::City,
                Region::City => Region::Bridge,
                Region::Bridge => Region::Coast,
            },
            // Shuffle bag: random order, but every area turns up before any repeats, and never twice in a row.
            None => {
                if self.bag.iter().all(|r| *r == last.region) { self.bag = Region::ALL.to_vec(); }
                loop {
                    let i = self.rng.below(self.bag.len());
                    if self.bag[i] != last.region { break self.bag.swap_remove(i); }
                }
            }
        };
        let r = self.rng.f();
        let weather = match region {
            Region::City => if r < 0.7 { Weather::Rain } else { Weather::Mist },
            Region::Bridge => if r < 0.35 { Weather::Rain } else { Weather::Clear },
            _ if self.tour && last.s0 < 3000.0 => Weather::Clear,
            _ => if r < 0.5 { Weather::Clear } else if r < 0.75 { Weather::Mist } else { Weather::Rain },
        };
        let weather = if self.wet { Weather::Rain } else { weather };
        let len = self.rng.range(750.0, 1450.0);
        let through_hill = matches!((last.region, region), (Region::Pass, Region::City) | (Region::Bridge, Region::Coast) | (Region::Coast, Region::Bridge) | (Region::Pass, Region::Pass));
        let tunnel = (through_hill || (region != last.region && region != Region::Bridge && self.rng.chance(0.35))).then(|| {
            let l = self.rng.range(150.0, 230.0);
            (last.s1 - l * 0.6, last.s1 + l * 0.4)
        });
        self.zones.push_back(Zone { region, weather, s0: last.s1, s1: last.s1 + len, tunnel });
    }

    fn plan_segments(&mut self, region: Region, s: f32) {
        let hard = 0.9 + 0.25 * (1.0 - (-s / 7000.0).exp());
        let r = self.rng.f();
        let deg = |d: f32| d.to_radians();
        let gap = self.rng.range(8.0, 34.0);
        // Cumulative weights: sweeper, corner, hairpin, esses, long hold.
        let w: [f32; 5] = match region {
            Region::Coast => [0.30, 0.58, 0.72, 0.90, 1.0],
            Region::Pass => [0.12, 0.40, 0.72, 0.97, 1.0],
            Region::City => [0.30, 0.55, 0.65, 0.88, 1.0],
            Region::Bridge => [0.35, 0.45, 0.45, 0.65, 1.0],
        };
        let q = w.iter().position(|x| r < *x).unwrap_or(0);
        let turn = |this: &mut Self, lo: f32, hi: f32, a: f32| {
            let angle = deg(this.rng.range(lo, hi));
            this.queue.push_back(Seg::Turn { angle, accel: a * hard });
        };
        match q {
            0 => turn(self, 38.0, 66.0, 13.0),
            1 => turn(self, 62.0, 95.0, 17.0),
            2 => turn(self, 108.0, 135.0, 21.0),
            3 => for _ in 0..(3 + self.rng.below(2)) {
                turn(self, 44.0, 64.0, 16.0);
                self.queue.push_back(Seg::Line(3.0));
            },
            _ => turn(self, 95.0, 130.0, 13.0),
        }
        self.queue.push_back(Seg::Line(gap + if self.rng.chance(0.16) { 45.0 } else { 0.0 }));
    }

    fn step(&mut self) {
        let last = *self.samples.back().unwrap();
        while self.zones.back().unwrap().s1 < last.s + 500.0 {
            self.plan_zone();
        }
        if self.ramps.is_empty() {
            if self.queue.is_empty() {
                let r = self.zone(last.s + 40.0).region;
                self.plan_segments(r, last.s);
            }
            match self.queue.pop_front().unwrap() {
                Seg::Line(l) => { self.river = 0; self.ramps.push_back((l, l, 0.0, 0.0)) }
                Seg::Turn { angle, accel } => {
                    let v = design_speed(last.s);
                    let mut sign = if self.rng.chance(0.86) { -self.last_dir } else { self.last_dir };
                    let mut a = angle;
                    let room = |sg: f32| MAX_HEADING - sg * last.h;
                    if room(sign) < a { if room(-sign) > room(sign) { sign = -sign; } a = a.min(room(sign)); }
                    if a > 0.3 {
                        let k = accel / (v * v);
                        let ease = (0.55 * v).min(a / k * 0.6);
                        let arc = (a / k - ease).max(2.0);
                        for (l, k0, k1) in [(ease, 0.0, k), (arc, k, k), (ease, k, 0.0)] {
                            self.ramps.push_back((l, l, sign * k0, sign * k1));
                        }
                        self.corners.push_back(Corner { id: self.next_corner, s0: last.s, s1: last.s + arc + 2.0 * ease, dir: sign, angle: a, radius: 1.0 / k });
                        // Buildings step back on the outside of some city bends and the street runs along the water.
                        let roll = (self.next_corner as u64 ^ self.seed).wrapping_mul(0x9E37_79B9_7F4A_7C15) >> 56;
                        self.river = if roll < 100 { -sign as i8 } else { 0 };
                        self.next_corner += 1;
                        self.last_dir = sign;
                    } else {
                        self.ramps.push_back((12.0, 12.0, 0.0, 0.0));
                    }
                }
            }
        }
        let (left, len, k0, k1) = self.ramps.front_mut().map(|r| { r.0 -= DS; *r }).unwrap();
        let k = lerp(k1, k0, smooth(0.0, 1.0, (left / len).clamp(0.0, 1.0)));
        if left <= 0.0 { self.ramps.pop_front(); }

        let s = last.s + DS;
        let h = last.h + k * DS;
        let z = *self.zone(s);
        let idx = self.zones.iter().position(|q| q.s0 == z.s0).unwrap();
        // Blend regions across +-60 m of each border.
        let (mut ra, mut rb, mut t) = (z.region, z.region, 0.0);
        const B: f32 = 60.0;
        if idx > 0 && s < z.s0 + B { ra = self.zones[idx - 1].region; t = 0.5 + 0.5 * (s - z.s0) / B; }
        if idx + 1 < self.zones.len() && s > z.s1 - B { rb = self.zones[idx + 1].region; t = 0.5 - 0.5 * (z.s1 - s) / B; }
        let tunnel = self.zones.iter().any(|q| q.tunnel.is_some_and(|(a, b)| s >= a && s <= b));
        let hills = (fbm(s * 0.0045 + (self.seed % 977) as f32, 3.7, 3) - 0.5) * match z.region { Region::Coast => 26.0, Region::Pass => 60.0, Region::City => 5.0, Region::Bridge => 6.0 };
        let want = ((z.region.altitude() + hills - last.p.y) * 0.022).clamp(-0.075, 0.075);
        self.slope = damp(self.slope, want, 0.03, DS);
        let d = dir(last.h + 0.5 * k * DS);
        let hw = match z.region { Region::City => 7.2, Region::Bridge => 7.4, _ => 6.4 };
        self.samples.push_back(Sample { p: last.p + Vec3::new(d.x * DS, self.slope * DS, d.y * DS), h, k, s, hw: damp(last.hw, hw, 0.04, DS), ra, rb, t, tunnel, river: if z.region == Region::City && ra == rb { self.river } else { 0 } });
    }

    /// Absolute sample index: stable while the window slides.
    pub fn index(&self, s: f32) -> usize {
        self.base + (((s - self.tail()) / DS).max(0.0) as usize).min(self.samples.len() - 2)
    }
    pub fn get(&self, i: usize) -> Option<&Sample> {
        i.checked_sub(self.base).and_then(|j| self.samples.get(j))
    }
    /// Interpolated sample at arc length `s`.
    pub fn at(&self, s: f32) -> Sample {
        let i = self.index(s) - self.base;
        let (a, b) = (self.samples[i], self.samples[i + 1]);
        let t = ((s - a.s) / DS).clamp(0.0, 1.0);
        Sample { p: lerp3(a.p, b.p, t), h: lerp(a.h, b.h, t), k: lerp(a.k, b.k, t), s, hw: lerp(a.hw, b.hw, t), t: if a.ra == b.ra && a.rb == b.rb { lerp(a.t, b.t, t) } else { b.t }, ..b }
    }
    /// Which way is up on the road surface: it climbs, falls and slopes away from the crown.
    pub fn up(&self, s: f32, lat: f32) -> Vec3 {
        let (a, b, q) = (self.at(s - 1.3), self.at(s + 1.3), self.at(s));
        let grade = (b.p.y - a.p.y) / 2.6;
        let across = -0.1 * lat / (q.hw + 0.5).powi(2);
        (Vec3::Y - Vec3::new(q.h.cos(), 0.0, q.h.sin()) * grade - q.right() * across).normalize()
    }
    /// Project a ground position near `s_hint`: returns (arc length, lateral offset, +right).
    pub fn project(&self, x: f32, z: f32, s_hint: f32) -> (f32, f32) {
        let mut s = s_hint;
        for _ in 0..3 {
            let q = self.at(s);
            let (dx, dz) = (x - q.p.x, z - q.p.z);
            let along = dx * q.h.cos() + dz * q.h.sin();
            let lat = -dx * q.h.sin() + dz * q.h.cos();
            s += along / (1.0 - (lat * q.k).clamp(-0.7, 0.7));
        }
        let q = self.at(s);
        (s, -(x - q.p.x) * q.h.sin() + (z - q.p.z) * q.h.cos())
    }
}
