//! World streaming: turns the road into terrain tiles, road furniture, props and lights.
//! Output is plain data (meshes + instance lists), so any renderer or engine can consume it.
use crate::geo::*;
use crate::math::*;
use crate::track::*;
use glam::{Vec2, Vec3};
use std::collections::HashMap;

macro_rules! kinds { ($($id:ident = $name:literal),* $(,)?) => {
    #[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)] #[repr(u16)] pub enum Kind { $($id),* }
    impl Kind { pub const ALL: &'static [(Kind, &'static str)] = &[$((Kind::$id, $name)),*]; pub fn name(self) -> &'static str { Self::ALL[self as usize].1 } }
} }
// Names match the meshes in assets/world.agp. A trailing `*` means three LODs named 0, 1, 2.
kinds! {
    PineA = "pine_a*", PineB = "pine_b*", MapleA = "maple_a*", MapleB = "maple_b*", Cypress = "cypress*", Cedar = "cedar*", BushA = "bush_a*", BushB = "bush_b*", CliffA = "cliff_a", CliffB = "cliff_b",
    RockA = "rock_a", RockB = "rock_b", RockC = "rock_c", Stack = "stack", RailPost = "railpost", Chevron = "chevron", Lantern = "lantern", Lamp = "lamp", Gantry = "gantry",
    Sign0 = "sign0", Sign1 = "sign1", Sign2 = "sign2", Sign3 = "sign3", Billboard = "billboard", Tower0 = "tower0", Tower1 = "tower1", Tower2 = "tower2", Tower3 = "tower3", Tower4 = "tower4", Tower5 = "tower5",
    Villa0 = "villa0", Villa1 = "villa1", Pavilion = "pavilion", Lighthouse = "lighthouse", Sailboat = "sailboat", Ship = "ship", Crane = "crane", Pylon = "pylon", Pillar = "pillar", Portal = "portal",
    ClipPost = "clippost",
    Shop0 = "shop0", Shop1 = "shop1", Shop2 = "shop2", Shop3 = "shop3", Shop4 = "shop4", Shop5 = "shop5", Shop6 = "shop6", Shop7 = "shop7", Shop8 = "shop8", Shop9 = "shop9",
    Pole = "pole", Vend = "vend", Stand = "stand", Bikes = "bikes", Signal = "signal", LampC = "lampc", Gate = "gate", Garland = "garland", Planter = "planter", GPost = "gpost",
    TLamp = "tlamp", JetFan = "jetfan", Sos = "sos", ExitSign = "exitsign", Stud = "stud", PylonGlow = "pylonglow",
}

#[derive(Clone, Copy, Debug)]
pub struct Prop {
    pub kind: Kind,
    pub p: Vec3,
    pub yaw: f32,
    pub scale: f32,
    pub tint: [u8; 4],
    /// Emissive multiplier.
    pub glow: f32,
}
#[derive(Clone, Copy, Debug)]
pub struct Light {
    pub p: Vec3,
    pub color: Vec3,
    pub radius: f32,
    /// Always on (tunnels, neon) versus switched on at dusk.
    pub always: bool,
    /// A fixture with a housing: shines below itself only.
    pub down: bool,
}
#[derive(Default)]
pub struct Block {
    pub mesh: Mesh,
    /// Cut-out cards: grass tufts and distant trees. The vertex shader unfolds them around their base point.
    pub cards: Mesh,
    pub origin: Vec3,
    pub props: Vec<Prop>,
    pub lights: Vec<Light>,
    pub centre: Vec3,
    pub radius: f32,
}

pub const CHUNK: f32 = 80.0;
pub const TILE: f32 = 48.0;
const VERGE: f32 = 16.0;
/// Width of a city footway, and distance from the kerb to the far bank of the river.
const WALK: f32 = 3.9;
const RIVER: f32 = 27.0;
const CELLS: usize = 24;
/// Fine land is built this far along the road, as long as it lies within `NEAR` metres: bends bring far-off road close.
const AHEAD: f32 = 1200.0;
const NEAR: f32 = 740.0;
/// Coarse landscape: visible to the haze, always present before anything near is swapped in.
pub const FAR_TILE: f32 = 384.0;
const FAR_CELL: f32 = 16.0;
const FAR_REACH: f32 = 1150.0;
const FAR_AHEAD: f32 = 2350.0;
const FAR_ROAD: f32 = 240.0;
/// Trees stand on one global grid, so every level of detail agrees on where they are.
const GROVE: f32 = 8.0;
/// Fine ground melts into the coarse landscape between these distances from the road.
const MELT: (f32, f32) = (66.0, 92.0);

pub const NEON: [[u8; 3]; 7] = [[255, 60, 140], [40, 215, 255], [255, 140, 50], [150, 90, 255], [60, 255, 170], [255, 225, 190], [255, 50, 60]];
fn lin(c: [u8; 3]) -> Vec3 {
    Vec3::new((c[0] as f32 / 255.0).powi(2), (c[1] as f32 / 255.0).powi(2), (c[2] as f32 / 255.0).powi(2))
}

pub struct World {
    pub chunks: HashMap<i32, Block>,
    pub tiles: HashMap<(i32, i32), Block>,
    pub roads: HashMap<i32, Block>,
    /// Coarse tile and its distance to the road when it was built.
    pub far: HashMap<(i32, i32), (Block, f32)>,
    /// Grass is planted late: only where it is about to be seen.
    pub verges: HashMap<i32, Block>,
    pub meadows: HashMap<(i32, i32), Block>,
    lawns: HashMap<(i32, i32), Vec<[f32; 3]>>,
    building: Option<FarBuild>,
    /// Keys whose content changed since the renderer last looked.
    pub added: Vec<Key>,
    pub removed: Vec<Key>,
    seed: u64,
}
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub enum Key { Chunk(i32), Tile(i32, i32), Road(i32), Far(i32, i32), Verge(i32), Meadow(i32, i32) }

/// Ridged noise: sharp crests, broad valleys. 0..1.
fn ridge(x: f32, z: f32, f: f32) -> f32 {
    let (mut a, mut k, mut o, mut w) = (0.0, 0.55, f, 1.0);
    for i in 0..4 {
        let n = 1.0 - (2.0 * fbm(x * o + i as f32 * 17.3, z * o - i as f32 * 9.1, 1) - 1.0).abs();
        let n = n * n * w;
        a += n * k;
        w = (n * 1.6).min(1.0);
        k *= 0.5;
        o *= 2.07;
    }
    a
}

/// Ground height relative to the road, by region. `a` = distance beyond the barrier, `side` = -1 left, 1 right.
fn relief(r: Region, a: f32, side: f32, x: f32, z: f32, road_y: f32, s: f32, river: bool) -> f32 {
    let n = fbm(x * 0.021, z * 0.021, 4);
    let d = if a < 400.0 { fbm(x * 0.19 + 40.0, z * 0.19, 3) - 0.5 } else { 0.0 };
    let out = (a - 1.4).max(0.0);
    // Rise that starts with slope `k` and levels off at `cap`.
    let rise = |k: f32, cap: f32, o: f32| cap * (1.0 - (-o * k / cap).exp());
    match r {
        Region::Coast if side < 0.0 => {
            let ledge = 0.8 + 6.5 * smooth(0.35, 0.75, fbm(s * 0.011, 5.0, 2));
            let hills = smooth(110.0, 700.0, out) * 190.0 * ridge(x, z, 0.0016);
            road_y - 0.12 + smooth(0.0, 5.5, out) * ledge * (0.6 + 0.8 * n) + rise(0.5 * (0.25 + n), 46.0, (out - 4.0).max(0.0)) + hills + d * 1.5 * smooth(0.5, 5.0, out)
        }
        Region::Coast => {
            let shelf = 1.5 + 9.0 * smooth(0.5, 0.8, fbm(s * 0.009, 77.0, 2));
            let shore = (road_y - 0.12 - (out - shelf).max(0.0) * 1.5 * (0.45 + n) + d * 1.6 * smooth(0.5, 5.0, out)).max(-7.0);
            // Islands and headlands across the bay.
            let isle = smooth(420.0, 760.0, out) * smooth(0.50, 0.66, fbm(x * 0.0017 + 3.0, z * 0.0017, 2));
            shore.max(-7.0 + isle * (22.0 + 170.0 * ridge(x, z, 0.0021)))
        }
        Region::Pass if side < 0.0 => road_y - 0.12 + smooth(0.0, 4.0, out) * 2.2 + rise(0.62 * (0.4 + n), 85.0, out) + smooth(90.0, 620.0, out) * 260.0 * ridge(x, z, 0.0018) + d * 2.4 * smooth(0.5, 6.0, out),
        Region::Pass => road_y - 0.12 - out.min(85.0) * 0.42 * (0.35 + n) + rise(0.75, 120.0, (out - 120.0).max(0.0)) + smooth(200.0, 800.0, out) * 240.0 * ridge(x, z, 0.0018) + d * 2.4 * smooth(0.5, 6.0, out),
        // City blocks stand level with the street; some bends run along a walled river. Canals and hills lie behind the skyline.
        Region::City => if (river && a > 2.5 && a < RIVER + 2.5) || (a > 110.0 && a < 720.0 && canal(x, z)) { -4.0 } else { lerp(road_y - 0.12, 1.6, smooth(60.0, 200.0, a)) + smooth(700.0, 1500.0, a) * (30.0 + 250.0 * ridge(x, z, 0.0016)) },
        Region::Bridge => (-14.0f32).max(-14.0 + smooth(520.0, 720.0, out) * 17.0 + smooth(760.0, 1500.0, out) * (20.0 + 260.0 * ridge(x, z, 0.0016))),
    }
}
fn canal(x: f32, z: f32) -> bool {
    (fbm(x * 0.0085 + 9.0, z * 0.0085, 2) - 0.5).abs() < 0.05 || ((x / 96.0).floor() as i32 % 3 == 0 && (x.rem_euclid(96.0)) < 34.0)
}

/// How far the road pulls on the land around a spot that lies `d` from it.
fn reach(d: f32) -> f32 { d * 1.3 + 160.0 }
/// True once no road still to come can reach the square of half width `half` around a spot: its land is final.
fn settled(track: &Track, x: f32, z: f32, half: f32, near: f32) -> bool {
    // The road goes on somewhere inside a wedge that opens towards the sunset.
    let h = track.samples.back().unwrap().p;
    let (a, b) = (h.x - x, (z - h.z).abs());
    let (sn, cs) = crate::track::MAX_HEADING.sin_cos();
    let d = if b * sn > a * cs { a * sn + b * cs } else { a.hypot(b) };
    a > half && d - half * 1.42 > reach(near + half * 1.42)
}

/// Height of the land at a spot near the road.
pub fn height(track: &Track, x: f32, z: f32) -> f32 { Field::new(track, x, z, 1.0).at(x, z, true).y }

pub struct Ground { pub y: f32, pub a: f32, pub side: f32, pub s: f32, pub smp: Sample, pub road_y: f32, /// Region weights.
    pub w: [f32; 4] }

/// Height field around the stretch of road that matters for one patch of land.
/// Close to the road it follows the nearest sample; further out it blends the pull of every sample, so valleys between bends stay smooth.
/// The height of a spot depends on the road alone, never on which patch asked: every level of detail has to agree on it.
pub struct Field {
    q: Vec<Sample>,
    /// Every eighth sample: x, z, road height, heading cosine and sine, region a, region b, blend.
    c: Vec<[f32; 8]>,
    /// Arc length ranges of the tunnels in reach.
    bores: Vec<(f32, f32)>,
    pub near: f32,
}
impl Field {
    pub fn new(track: &Track, cx: f32, cz: f32, half: f32) -> Self {
        let mut near = f32::MAX;
        let odd = (8 - track.base % 8) % 8;
        for q in track.samples.iter().skip(odd).step_by(8) { near = near.min((q.p.x - cx).hypot(q.p.z - cz)); }
        let lim = reach(near + half * 1.45) + 20.0;
        // The road only ever runs towards +x, so what lies in reach is one contiguous stretch.
        let inside = |q: &Sample| (q.p.x - cx).hypot(q.p.z - cz) < lim;
        let (i0, i1) = (track.samples.iter().position(inside).unwrap_or(0), track.samples.iter().rposition(inside).unwrap_or(0));
        // Every eighth sample counted from the start of the run, not from wherever the kept road happens to begin.
        let i0 = if i0 < odd { odd } else { (i0 - odd) / 8 * 8 + odd };
        let q: Vec<Sample> = track.samples.range(i0..=i1.max(i0)).copied().collect();
        let c = q.iter().step_by(8).map(|q| [q.p.x, q.p.z, q.p.y, q.h.cos(), q.h.sin(), q.ra as u8 as f32, q.rb as u8 as f32, q.t]).collect();
        let mut bores: Vec<(f32, f32)> = vec![];
        for k in q.iter().filter(|k| k.tunnel) { match bores.last_mut() { Some(b) if k.s - b.1 < 3.0 => b.1 = k.s, _ => bores.push((k.s, k.s)) } }
        Field { q, c, bores, near }
    }
    fn at(&self, x: f32, z: f32, trench: bool) -> Ground {
        let mut best = (f32::MAX, 0);
        let (mut wt, mut wy, mut ws, mut wr) = (1e-20f32, 0.0f32, 0.0f32, [0.0f32; 4]);
        for (i, q) in self.c.iter().enumerate() {
            let d = (x - q[0]).powi(2) + (z - q[1]).powi(2);
            if d < best.0 { best = (d, i); }
        }
        let r2 = reach(best.0.sqrt()).powi(2);
        for q in &self.c {
            let (dx, dz) = (x - q[0], z - q[1]);
            let d = dx * dx + dz * dz;
            if d >= r2 { continue; }
            let k = (1.0 - d / r2) / (d + 400.0);
            let k = k * k;
            wt += k; wy += k * q[2];
            ws += k * (dz * q[3] - dx * q[4]) / (d.sqrt() + 1.0);
            wr[q[5] as usize] += k * (1.0 - q[7]); wr[q[6] as usize] += k * q[7];
        }
        let cand = &self.q;
        let m = best.1 * 8;
        let mut best = (f32::MAX, 0);
        for i in m.saturating_sub(8)..(m + 9).min(cand.len()) {
            let q = &cand[i];
            let d = (x - q.p.x).powi(2) + (z - q.p.z).powi(2);
            if d < best.0 { best = (d, i); }
        }
        let q = cand[best.1];
        let (c, sn) = (q.h.cos(), q.h.sin());
        let (dx, dz) = (x - q.p.x, z - q.p.z);
        let along = (dx * c + dz * sn).clamp(-3.0, 3.0);
        let l = (-dx * sn + dz * c).abs().max((best.0 - along * along).max(0.0).sqrt()) * (-dx * sn + dz * c).signum();
        let next = cand[(best.1 + 1).min(cand.len() - 1)];
        let slope = if next.s > q.s { (next.p.y - q.p.y) / (next.s - q.s) } else { 0.0 };
        let road_y = q.p.y + slope * along;
        let a = l.abs() - q.hw;
        let side = l.signum();
        let s = q.s + along;
        let far = smooth(12.0, 70.0, a);
        let (mut y, mut w) = (0.0, [0.0; 4]);
        if far < 1.0 {
            let riv = q.river as f32 == side;
            y = relief(q.ra, a, side, x, z, road_y, s, riv);
            if q.t > 0.0 && q.ra != q.rb { y = lerp(y, relief(q.rb, a, side, x, z, road_y, s, riv), q.t); }
            w[q.ra as usize] += 1.0 - q.t; w[q.rb as usize] += q.t;
        }
        if far > 0.0 {
            let (ry, right) = (wy / wt, smooth(-0.30, 0.30, ws / wt));
            let mut f = 0.0;
            for r in Region::ALL {
                let k = wr[r as usize] / wt;
                w[r as usize] = lerp(w[r as usize], k, far);
                if k < 0.004 { continue; }
                if right < 1.0 { f += k * (1.0 - right) * relief(r, a, -1.0, x, z, ry, s, q.river < 0); }
                if right > 0.0 { f += k * right * relief(r, a, 1.0, x, z, ry, s, q.river > 0); }
            }
            y = lerp(y, f, far);
        }
        if !self.bores.is_empty() {
            // Tunnels run through a hill: ground rises over the bore, except in the road trench itself.
            let near = self.bores.iter().map(|b| (b.0 - s).max(s - b.1).max(0.0)).fold(1e9, f32::min);
            if near < 60.0 {
                let hill = road_y + 13.0 + 12.0 * fbm(x * 0.02, z * 0.02, 3) + (a - 10.0).clamp(0.0, 40.0) * 0.25;
                let flank = smooth(9.0, 26.0, a) * (1.0 - smooth(4.0, 60.0, near)) * (1.0 - smooth(120.0, 260.0, a));
                y = y.max(lerp(y, hill, flank));
                if q.tunnel {
                    // Above the mouth the slope starts at the headwall's coping and climbs from there.
                    let depth = self.bores.iter().map(|b| (s - b.0).min(b.1 - s)).fold(-1e9, f32::max);
                    let hill = lerp(road_y + MOUTH - 0.7, hill, smooth(0.0, 40.0, depth).max(smooth(16.0, 42.0, a)));
                    y = if l.abs() < 10.5 && trench { road_y - 0.2 } else { y.max(hill - (a - 90.0).max(0.0) * 0.4) };
                }
            }
        }
        if a < 0.6 && (trench || !q.tunnel) && q.region() != Region::City && q.region() != Region::Bridge { y = y.min(road_y - 0.14); }
        if a < 1.0 && (trench || !q.tunnel) { y = y.min(road_y - 0.14); }
        Ground { y, a, side, s, smp: q, road_y, w }
    }
}

/// A coarse tile under construction.
struct FarBuild { k: (i32, i32), f: Field, g: Vec<Ground>, b: Block, row: usize }
impl FarBuild {
    fn new(track: &Track, k: (i32, i32)) -> Self {
        let o = Vec3::new(k.0 as f32 * FAR_TILE, 0.0, k.1 as f32 * FAR_TILE);
        FarBuild { k, f: Field::new(track, o.x + FAR_TILE * 0.5, o.z + FAR_TILE * 0.5, FAR_TILE * 0.5), g: vec![], b: Block { origin: o, ..Default::default() }, row: 0 }
    }
}

/// One tree or bush.
#[derive(Clone, Copy)]
struct Plant { kind: Kind, p: Vec3, yaw: f32, scale: f32, tint: [u8; 3] }
/// Atlas layer and card size of the far version of a plant (sizes printed by tools/blender/nature.py).
fn far_card(k: Kind) -> (u8, f32) {
    match k { Kind::MapleA => (16, 8.92), Kind::MapleB => (17, 11.32), Kind::PineA => (18, 12.43), Kind::PineB => (19, 13.14), Kind::Cypress => (20, 9.81), Kind::Cedar => (21, 13.86), Kind::BushA => (22, 2.43), _ => (23, 2.22) }
}
fn quad(m: &mut Mesh, v: [Vertex; 4]) {
    let b = m.v.len() as u32;
    m.v.extend(v);
    m.i.extend([b, b + 1, b + 2, b + 2, b + 1, b + 3]);
}
/// A tuft of grass: two crossed cards. `col` is the average colour wanted, linear.
fn tuft(m: &mut Mesh, p: Vec3, layer: u8, w: f32, h: f32, yaw: f32, col: Vec3) {
    for k in 0..2 {
        let a = yaw + k as f32 * 1.4;
        let d = Vec3::new(a.cos(), 0.0, a.sin());
        let f = |x: f32, y: f32| vert(p, d, 1.0, col, [0.6, layer as f32 / 255.0, 0.0], mat::TUFT, Vec2::new(x * w, y * h));
        quad(m, [f(-0.5, 0.0), f(0.5, 0.0), f(-0.5, 1.0), f(0.5, 1.0)]);
    }
}
/// Grass for a spot: layer, width, height, colour.
fn grass(r: &mut Rng, coast: bool, tall: f32) -> (u8, f32, f32, Vec3) {
    let g = r.range(0.72, 1.12);
    let p = r.f();
    if coast {
        // Bleached summer grass, no two clumps alike: straw, some still olive.
        let c = Vec3::new(0.300, 0.250, 0.142).lerp(Vec3::new(0.150, 0.170, 0.080), r.f().powi(2) * 0.8) * g;
        if p < 0.52 { (12, 0.95, 0.90 * tall, c) } else if p < 0.80 { (8, 1.15, 1.00 * tall, c * Vec3::new(0.80, 0.86, 0.80)) } else if p < 0.92 { (10, 0.85, 1.15 * tall, c) } else { (13, 0.9, 0.9, Vec3::new(0.180, 0.180, 0.078) * g) }
    } else {
        let c = Vec3::new(0.175, 0.178, 0.082) * g;
        if p < 0.45 { (9, 1.10, 0.85 * tall, c) } else if p < 0.68 { (11, 1.15, 1.0, Vec3::new(0.150, 0.165, 0.058) * g) } else if p < 0.9 { (8, 1.10, 0.95 * tall, c * 1.15) } else { (12, 0.9, 0.85, Vec3::new(0.225, 0.182, 0.092) * g) }
    }
}

/// Sweeps a cross-section along samples. `prof` entries: (lateral, height); normals come from the profile.
struct Sweep<'a> { m: &'a mut Mesh, o: Vec3 }
impl Sweep<'_> {
    #[allow(clippy::too_many_arguments)]
    fn run(&mut self, road: &[Sample], prof: impl Fn(&Sample) -> Vec<Vec2>, flip: bool, col: Vec3, m: [f32; 3], id: u8, ao: impl Fn(usize) -> f32) {
        if road.len() < 2 { return; }
        let k = prof(&road[0]).len();
        // Every profile edge gets its own vertices, so corners stay crisp.
        for e in 0..k - 1 {
            let base = self.m.v.len() as u32;
            for q in road {
                let p = prof(q);
                let (a, b) = (p[e], p[e + 1]);
                let d = (b - a).normalize_or_zero();
                let n2 = if flip { Vec2::new(d.y, -d.x) } else { Vec2::new(-d.y, d.x) };
                let n = q.right() * n2.x + Vec3::Y * n2.y;
                for (j, w) in [a, b].iter().enumerate() {
                    let u = if (b - a).length() > 0.0 { w.x + w.y } else { 0.0 };
                    self.m.v.push(vert(q.at(w.x, w.y) - self.o, n, ao(e + j), col, m, id, Vec2::new(u, along(q, road))));
                }
            }
            for i in 0..road.len() as u32 - 1 {
                let (a, b, c, d) = (base + i * 2, base + i * 2 + 1, base + i * 2 + 2, base + i * 2 + 3);
                self.m.i.extend(if flip { [a, b, c, b, d, c] } else { [a, c, b, b, c, d] });
            }
        }
    }
}

/// Distance along the road as surfaces are painted by it. It starts over every 640 m, but never within one stretch: that would squeeze the
/// whole pattern into the last two metres.
fn along(q: &Sample, road: &[Sample]) -> f32 { q.s - ((road[0].s + 1.0) / 640.0).floor() * 640.0 }

/// One point of a smooth cross-section: where it is, which way it faces, distance along the section, occlusion.
type Rib = (Vec2, Vec2, f32, f32);
impl Sweep<'_> {
    /// Like `run`, but with given normals shared between neighbours, so curves stay round. Sections go from left to right, seen from inside.
    fn shell(&mut self, road: &[Sample], prof: impl Fn(&Sample) -> Vec<Rib>, col: Vec3, m: [f32; 3], id: u8) {
        if road.len() < 2 { return; }
        let (base, k) = (self.m.v.len() as u32, prof(&road[0]).len() as u32);
        for q in road { for (w, n, u, ao) in prof(q) { self.m.v.push(vert(q.at(w.x, w.y) - self.o, q.right() * n.x + Vec3::Y * n.y, ao, col, m, id, Vec2::new(u, along(q, road)))); } }
        for i in 0..road.len() as u32 - 1 { for j in 0..k - 1 { let a = base + i * k + j; self.m.i.extend([a, a + 1, a + k, a + 1, a + k + 1, a + k]); } }
    }
    /// A pipe or cable alongside the road.
    fn pipe(&mut self, road: &[Sample], at: impl Fn(&Sample) -> Vec2, r: f32, sides: usize, col: Vec3, m: [f32; 3], id: u8) {
        self.shell(road, |q| (0..=sides).map(|i| { let a = -(i as f32) / sides as f32 * std::f32::consts::TAU; let n = Vec2::new(a.cos(), a.sin()); (at(q) + n * r, n, i as f32 / sides as f32, 0.9) }).collect(), col, m, id);
    }
}

/// Cross-section of the tunnel bore: walls stand `BORE` beyond the kerb, the vault springs at 3.3 m and tops out at 7.5 m.
const BORE: f32 = 0.88;
const SPRING: f32 = 3.3;
const RISE: f32 = 4.2;
/// Height of the headwall at the tunnel mouth.
const MOUTH: f32 = 10.8;
/// Point on the vault and its inward normal; `a` runs from 0 (right) to pi (left).
fn vault(q: &Sample, a: f32) -> (Vec2, Vec2) {
    let w = q.hw + BORE;
    (Vec2::new(a.cos() * w, SPRING + a.sin() * RISE), -Vec2::new(a.cos() * RISE, a.sin() * w).normalize())
}

impl World {
    pub fn new(seed: u64) -> Self {
        World { chunks: HashMap::new(), tiles: HashMap::new(), roads: HashMap::new(), far: HashMap::new(), verges: HashMap::new(), meadows: HashMap::new(), lawns: HashMap::new(), building: None, added: vec![], removed: vec![], seed }
    }
    pub fn block(&self, k: Key) -> Option<&Block> {
        match k { Key::Chunk(i) => self.chunks.get(&i), Key::Tile(x, z) => self.tiles.get(&(x, z)), Key::Road(i) => self.roads.get(&i), Key::Far(x, z) => self.far.get(&(x, z)).map(|b| &b.0), Key::Verge(i) => self.verges.get(&i), Key::Meadow(x, z) => self.meadows.get(&(x, z)) }
    }
    pub fn keys(&self) -> Vec<Key> {
        self.chunks.keys().map(|c| Key::Chunk(*c)).chain(self.tiles.keys().map(|k| Key::Tile(k.0, k.1))).chain(self.roads.keys().map(|c| Key::Road(*c))).chain(self.far.keys().map(|k| Key::Far(k.0, k.1))).chain(self.verges.keys().map(|c| Key::Verge(*c))).chain(self.meadows.keys().map(|k| Key::Meadow(k.0, k.1))).collect()
    }

    /// Stream around arc length `s`, building at most `budget` blocks (nearest first). Returns true when caught up.
    pub fn update(&mut self, track: &Track, s: f32, budget: usize) -> bool {
        let mut left = budget;
        let (c0, c1) = (((s - 100.0) / CHUNK).floor() as i32, ((s + AHEAD) / CHUNK).floor() as i32);
        let old: Vec<i32> = self.chunks.keys().copied().filter(|c| *c < c0 || *c > c1).collect();
        for c in old { self.chunks.remove(&c); self.removed.push(Key::Chunk(c)); }
        let car = track.at(s).p;
        for c in c0..=c1 {
            if self.chunks.contains_key(&c) || (c as f32) * CHUNK < track.tail() { continue; }
            if (0..=4).all(|i| (track.at((c as f32 + i as f32 * 0.25) * CHUNK).p - car).length() > NEAR) { continue; }
            if left == 0 { return false; }
            left = left.saturating_sub(2);
            let b = self.chunk(track, c);
            self.chunks.insert(c, b);
            self.added.push(Key::Chunk(c));
        }
        // Fine tiles hug the visible road, nearest first.
        let mut want: Vec<((i32, i32), f32)> = vec![];
        let mut seen = std::collections::HashSet::new();
        // Steps are pinned to the road, not to the car: otherwise tiles at the rim would come and go.
        let mut a = ((s - 130.0).max(track.tail()) / 24.0).ceil() * 24.0;
        while a < s + AHEAD {
            let q = track.at(a);
            let (cx, cz) = ((q.p.x / TILE).floor() as i32, (q.p.z / TILE).floor() as i32);
            for i in -4i32..=4 { for j in -4i32..=4 {
                let k = (cx + i, cz + j);
                let d = ((k.0 as f32 + 0.5) * TILE - q.p.x).hypot((k.1 as f32 + 0.5) * TILE - q.p.z);
                if d < MELT.1 + 74.0 && (self.tiles.contains_key(&k) || ((k.0 as f32 + 0.5) * TILE - car.x).hypot((k.1 as f32 + 0.5) * TILE - car.z) < NEAR) && seen.insert(k) { want.push((k, (a - s).abs() + d * 0.5)); }
            } }
            a += 24.0;
        }
        let old: Vec<(i32, i32)> = self.tiles.keys().copied().filter(|k| !seen.contains(k)).collect();
        for k in old { self.tiles.remove(&k); self.lawns.remove(&k); self.removed.push(Key::Tile(k.0, k.1)); if self.meadows.remove(&k).is_some() { self.removed.push(Key::Meadow(k.0, k.1)); } }
        want.retain(|(k, _)| !self.tiles.contains_key(k));
        want.sort_by(|a, b| a.1.total_cmp(&b.1));
        for (k, _) in want {
            if left == 0 { return false; }
            left -= 1;
            let (b, lawn) = self.tile(track, k);
            self.lawns.insert(k, lawn);
            self.tiles.insert(k, b);
            self.added.push(Key::Tile(k.0, k.1));
        }
        if !self.lawn(track, s, &mut left) { return false; }
        self.distance(track, s, &mut left)
    }

    /// Grass around the car: verge strips by arc length, meadows by tile.
    fn lawn(&mut self, track: &Track, s: f32, left: &mut usize) -> bool {
        let (v0, v1) = (((s - 60.0) / VERGE).floor() as i32, ((s + 190.0) / VERGE).floor() as i32);
        let old: Vec<i32> = self.verges.keys().copied().filter(|c| *c < v0 || *c > v1).collect();
        for c in old { self.verges.remove(&c); self.removed.push(Key::Verge(c)); }
        for c in v0..=v1 {
            if self.verges.contains_key(&c) || (c as f32) * VERGE < track.tail() { continue; }
            if *left == 0 { return false; }
            *left -= 1;
            let b = self.verge(track, c);
            self.verges.insert(c, b);
            self.added.push(Key::Verge(c));
        }
        let p = track.at(s + 40.0).p;
        let near = |k: &(i32, i32)| ((k.0 as f32 + 0.5) * TILE - p.x).hypot((k.1 as f32 + 0.5) * TILE - p.z);
        let old: Vec<(i32, i32)> = self.meadows.keys().copied().filter(|k| near(k) > 210.0).collect();
        for k in old { self.meadows.remove(&k); self.removed.push(Key::Meadow(k.0, k.1)); }
        let mut want: Vec<((i32, i32), f32)> = self.lawns.keys().filter(|k| !self.meadows.contains_key(k)).map(|k| (*k, near(k))).filter(|k| k.1 < 180.0).collect();
        want.sort_by(|a, b| a.1.total_cmp(&b.1));
        for (k, _) in want {
            if *left == 0 { return false; }
            *left -= 1;
            let b = self.meadow(k);
            self.meadows.insert(k, b);
            self.added.push(Key::Meadow(k.0, k.1));
        }
        true
    }

    /// The coarse landscape and the road drawn on it, out to the haze.
    fn distance(&mut self, track: &Track, s: f32, left: &mut usize) -> bool {
        let car = track.at(s).p;
        let (r0, r1) = (((s - 300.0).max(track.tail()) / FAR_ROAD).ceil() as i32, ((track.head() - 20.0) / FAR_ROAD).floor() as i32 - 1);
        let old: Vec<i32> = self.roads.keys().copied().filter(|c| *c < r0 - 1).collect();
        for c in old { self.roads.remove(&c); self.removed.push(Key::Road(c)); }
        for c in r0..=r1 {
            if self.roads.contains_key(&c) { continue; }
            if *left == 0 { return false; }
            *left -= 1;
            let b = self.far_road(track, c);
            self.roads.insert(c, b);
            self.added.push(Key::Road(c));
        }
        // A coarse tile is far too much work for one frame, so it is assembled in slices.
        if let Some(mut f) = self.building.take() {
            while !self.far_step(&mut f) { *left = left.saturating_sub(1); if *left == 0 { self.building = Some(f); return false; } }
            self.added.push(Key::Far(f.k.0, f.k.1));
            self.far.insert(f.k, (f.b, f.f.near));
            *left = left.saturating_sub(1);
        }
        let head = track.samples.back().unwrap().p;
        let (i0, i1) = (((car.x - 520.0) / FAR_TILE).floor() as i32, ((car.x + FAR_AHEAD) / FAR_TILE).floor() as i32);
        let old: Vec<(i32, i32)> = self.far.keys().copied().filter(|k| k.0 < i0).collect();
        for k in old { self.far.remove(&k); self.removed.push(Key::Far(k.0, k.1)); }
        for i in i0..=i1 {
            let cx = (i as f32 + 0.5) * FAR_TILE;
            let (mut lo, mut hi) = (f32::MAX, f32::MIN);
            for q in track.samples.iter().step_by(8) { if (q.p.x - cx).abs() < FAR_TILE * 1.2 { lo = lo.min(q.p.z); hi = hi.max(q.p.z); } }
            if lo > hi { continue; }
            for j in ((lo - FAR_REACH) / FAR_TILE).floor() as i32..=((hi + FAR_REACH) / FAR_TILE).floor() as i32 {
                if self.far.contains_key(&(i, j)) { continue; }
                let cz = (j as f32 + 0.5) * FAR_TILE;
                if (cx - car.x).hypot(cz - car.z) > FAR_AHEAD + 280.0 || head.x - cx < 260.0 { continue; }
                if *left == 0 { return false; }
                let mut f = FarBuild::new(track, (i, j));
                if !settled(track, cx, cz, FAR_TILE * 0.5, f.f.near) { continue; }
                while !self.far_step(&mut f) { *left = left.saturating_sub(1); if *left == 0 { self.building = Some(f); return false; } }
                self.far.insert((i, j), (f.b, f.f.near));
                self.added.push(Key::Far(i, j));
            }
        }
        true
    }

    /// Whatever grows in one cell of the planting grid.
    fn plant(&self, f: &Field, cx: i32, cz: i32) -> Option<Plant> {
        let mut r = Rng::from2(self.seed ^ 0x7EE5, cx, cz);
        let (x, z) = ((cx as f32 + r.f()) * GROVE, (cz as f32 + r.f()) * GROVE);
        let (p, q, yaw, u) = (r.f(), r.f(), r.f() * 6.28, r.f());
        let g = f.at(x, z, true);
        if g.a < 4.5 || g.y < 1.2 || (g.smp.tunnel && g.a < 14.0) { return None; }
        let grove = fbm(x * 0.012 + 7.0, z * 0.012, 3);
        let mut pick = q * (g.w[0] + g.w[1] + g.w[2] + g.w[3]);
        let mut reg = 0;
        while reg < 3 && pick > g.w[reg] { pick -= g.w[reg]; reg += 1; }
        const W: [u8; 3] = [255, 255, 255];
        let (kind, scale, tint, dens) = match reg {
            0 => {
                let left = g.side < 0.0 || g.a > 300.0;
                let dens = if left { 0.05 + 0.75 * smooth(0.44, 0.60, grove) } else { 0.22 } * smooth(3.0, 16.0, g.a + 2.0);
                let t = [(214.0 + 40.0 * u) as u8, (225.0 + 30.0 * u) as u8, 190];
                if u < if left { 0.58 } else { 0.2 } { (if yaw > 3.14 { Kind::PineA } else { Kind::PineB }, 0.72 + 0.5 * r.f(), t, dens) }
                else if u < if left { 0.72 } else { 0.3 } { (Kind::Cypress, 0.75 + 0.5 * r.f(), W, dens) }
                else { (if yaw > 3.14 { Kind::BushA } else { Kind::BushB }, 0.8 + 1.1 * r.f(), [205, 205, 150], dens + 0.10) }
            }
            1 => {
                let hue = fbm(x * 0.017, z * 0.017 + 31.0, 2) + r.range(-0.13, 0.13);
                let v = r.range(0.82, 1.0);
                let t = if hue < 0.36 { [148.0, 152.0, 74.0] } else if hue < 0.47 { [226.0, 172.0, 62.0] } else if hue < 0.58 { [226.0, 122.0, 50.0] } else { [196.0, 62.0, 42.0] };
                let t = t.map(|c: f32| (c * v) as u8);
                let dark = smooth(0.50, 0.56, fbm(x * 0.0065 + 90.0, z * 0.0065, 2));
                let dens = if g.a < 9.0 { 0.42 } else { 0.90 };
                if u < 0.78 * dark { (Kind::Cedar, 0.8 + 0.6 * r.f(), [225, 235, 205], dens) }
                else if u < 0.86 { (if yaw > 3.14 { Kind::MapleA } else { Kind::MapleB }, 0.75 + 0.6 * r.f(), t, dens) }
                else if u < 0.90 { (Kind::PineB, 0.8 + 0.4 * r.f(), W, dens) }
                else { (if yaw > 3.14 { Kind::BushA } else { Kind::BushB }, 0.8 + 1.0 * r.f(), [225, 215, 160], dens) }
            }
            _ => { if g.a < 760.0 || g.y < 12.0 { return None; } (if u < 0.7 { Kind::Cedar } else { Kind::MapleB }, 0.9 + 0.5 * r.f(), if u < 0.7 { [220, 230, 200] } else { [118, 132, 66] }, 0.8) }
        };
        if p > dens { return None; }
        let steep = (f.at(x + 2.0, z, true).y - g.y).hypot(f.at(x, z + 2.0, true).y - g.y) / 2.0;
        if steep > 1.25 { return None; }
        Some(Plant { kind, p: Vec3::new(x, g.y - 0.12 - steep * 0.25, z), yaw, scale, tint })
    }

    fn tile(&self, track: &Track, (ix, iz): (i32, i32)) -> (Block, Vec<[f32; 3]>) {
        let o = Vec3::new(ix as f32 * TILE, 0.0, iz as f32 * TILE);
        let mid = o + Vec3::new(TILE * 0.5, 0.0, TILE * 0.5);
        let f = Field::new(track, mid.x, mid.z, TILE * 0.5);
        let step = TILE / CELLS as f32;
        let w = CELLS + 3;
        let mut g: Vec<Ground> = (0..w * w).map(|i| f.at(o.x + ((i % w) as f32 - 1.0) * step, o.z + ((i / w) as f32 - 1.0) * step, true)).collect();
        // Settle onto the coarse landscape's own triangles, so the two surfaces meet without a seam.
        const CN: usize = (TILE / FAR_CELL) as usize + 3;
        if g.iter().any(|q| q.a > MELT.0) {
            let c: Vec<f32> = (0..CN * CN).map(|i| f.at(o.x + ((i % CN) as f32 - 1.0) * FAR_CELL, o.z + ((i / CN) as f32 - 1.0) * FAR_CELL, true).y).collect();
            for (i, q) in g.iter_mut().enumerate() {
                let k = smooth(MELT.0, MELT.1, q.a);
                if k <= 0.0 { continue; }
                let (u, v) = ((((i % w) as f32 - 1.0) * step / FAR_CELL + 1.0), (((i / w) as f32 - 1.0) * step / FAR_CELL + 1.0));
                let (iu, iv) = ((u as usize).min(CN - 2), (v as usize).min(CN - 2));
                let (fu, fv) = (u - iu as f32, v - iv as f32);
                let h = |a: usize, b: usize| c[(iv + b) * CN + iu + a];
                let y = if fu + fv <= 1.0 { h(0, 0) + fu * (h(1, 0) - h(0, 0)) + fv * (h(0, 1) - h(0, 0)) } else { h(1, 1) + (1.0 - fu) * (h(0, 1) - h(1, 1)) + (1.0 - fv) * (h(1, 0) - h(1, 1)) };
                q.y = lerp(q.y, y, k);
            }
        }
        let mut b = Block { origin: o, ..Default::default() };
        let (mut lo, mut hi) = (f32::MAX, f32::MIN);
        for j in 1..w - 1 { for i in 1..w - 1 {
            let q = &g[j * w + i];
            let n = Vec3::new(g[j * w + i - 1].y - g[j * w + i + 1].y, 2.0 * step, g[(j - 1) * w + i].y - g[(j + 1) * w + i].y).normalize();
            lo = lo.min(q.y); hi = hi.max(q.y);
            let p = Vec3::new((i - 1) as f32 * step, q.y, (j - 1) as f32 * step);
            b.mesh.v.push(vert(p, n, 1.0, Vec3::new(q.w[0], q.w[1], 0.0), [1.0, q.w[2], 0.0], mat::TERRAIN, Vec2::new(p.x, p.z)));
        } }
        let k = CELLS as u32 + 1;
        // Skip tiles that are entirely sea bed.
        if hi > -3.5 { grid(&mut b.mesh, CELLS as u32, k); } else { b.mesh.v.clear(); }
        b.centre = mid + Vec3::Y * (lo + hi) * 0.5;
        b.radius = TILE * 0.71 + (hi - lo) * 0.5 + 2.0;
        self.scatter(&mut b, &f, &g, ix, iz);
        // Height, distance from the road and dryness, kept for planting grass later. Negative dryness: nothing grows.
        let lawn = g.iter().map(|q| [q.y, q.a, if q.smp.tunnel || q.w[0] + q.w[1] < 0.3 { -1.0 } else { q.w[0] }]).collect();
        (b, lawn)
    }

    fn scatter(&self, b: &mut Block, f: &Field, g: &[Ground], ix: i32, iz: i32) {
        let mut r = Rng::from2(self.seed ^ 0x5CA7, ix, iz);
        let o = b.origin;
        let green = |q: &Ground| q.w[0] + q.w[1] > 0.3;
        if !g.iter().any(green) { return; }
        let n = (TILE / GROVE) as i32;
        for j in 0..n { for i in 0..n {
            if let Some(q) = self.plant(f, ix * n + i, iz * n + j) { b.props.push(Prop { kind: q.kind, p: q.p, yaw: q.yaw, scale: q.scale, tint: [q.tint[0], q.tint[1], q.tint[2], 255], glow: 0.0 }); }
        } }
        for _ in 0..14 {
            let (x, z) = (o.x + r.f() * TILE, o.z + r.f() * TILE);
            let q = f.at(x, z, true);
            if q.a < 3.0 || q.y < -5.0 || q.a > MELT.0 + 10.0 || q.w[0] + q.w[1] < 0.6 { continue; }
            let k = [Kind::RockA, Kind::RockB, Kind::RockC][r.below(3)];
            let big = if q.y < 2.5 { 3.4 } else { 1.0 };
            let c = if q.w[1] > 0.5 { [214, 216, 208, 255] } else { [255, 246, 232, 255] };
            b.props.push(Prop { kind: k, p: Vec3::new(x, q.y - 0.30 * big, z), yaw: r.f() * 6.28, scale: r.range(0.5, 1.5) * big, tint: c, glow: 0.0 });
        }
    }

    fn meadow(&self, (ix, iz): (i32, i32)) -> Block {
        let g = &self.lawns[&(ix, iz)];
        let mut r = Rng::from2(self.seed ^ 0x6EAD, ix, iz);
        let o = Vec3::new(ix as f32 * TILE, 0.0, iz as f32 * TILE);
        let mut b = Block { origin: o, centre: o + Vec3::new(TILE * 0.5, g[g.len() / 2][0], TILE * 0.5), radius: TILE * 0.9, ..Default::default() };
        let w = CELLS + 3;
        let step = TILE / CELLS as f32;
        for _ in 0..1100 {
            let (u, v) = (r.f() * CELLS as f32, r.f() * CELLS as f32);
            let (iu, iv) = (u as usize, v as usize);
            let (fu, fv) = (u - iu as f32, v - iv as f32);
            let c = g[(iv + 1) * w + iu + 1];
            let e = g[(iv + 2) * w + iu + 2];
            if c[1] < 5.0 || c[1] > 62.0 || c[0] < 1.2 || c[2] < 0.0 { continue; }
            // Bare rock faces stay bare; on steep earth only low tufts hold on.
            let grade = (g[(iv + 1) * w + iu + 2][0] - c[0]).hypot(g[(iv + 2) * w + iu + 1][0] - c[0]) / step;
            if grade > 0.50 || (grade > 0.30 && r.chance(0.6)) { continue; }
            let (x, z) = (o.x + u * step, o.z + v * step);
            // Tufts gather where soil does: thick in patches, thinning out up steep ground.
            if fbm(x * 0.09, z * 0.09, 3) < 0.36 + c[1] * 0.002 + grade * 0.10 { continue; }
            let y = lerp(lerp(c[0], g[(iv + 1) * w + iu + 2][0], fu), lerp(g[(iv + 2) * w + iu + 1][0], e[0], fu), fv);
            let tall = r.range(0.8, 1.35) * (1.0 - 0.55 * smooth(0.25, 0.6, grade));
            let (l, gw, gh, col) = grass(&mut r, c[2] > 0.5 || grade > 0.26, tall);
            tuft(&mut b.cards, Vec3::new(u * step, y - 0.04, v * step), l, gw * tall, gh, r.f() * 3.14, col);
        }
        b
    }

    /// Dense grass right behind the barriers, where the eye is at speed.
    fn verge(&self, track: &Track, id: i32) -> Block {
        let s0 = id as f32 * VERGE;
        let mid = track.at(s0 + VERGE * 0.5).p;
        let o = Vec3::new(mid.x.floor(), 0.0, mid.z.floor());
        let mut b = Block { origin: o, centre: mid, radius: VERGE * 0.5 + 18.0, ..Default::default() };
        let mut r = Rng::from2(self.seed ^ 0x9A55, id, 3);
        if track.at(s0).tunnel && track.at(s0 + VERGE).tunnel { return b; }
        let f = Field::new(track, mid.x, mid.z, VERGE * 0.5 + 12.0);
        for _ in 0..720 {
            let q = track.at(s0 + r.f() * VERGE);
            let (sg, e) = (if r.chance(0.5) { -1.0 } else { 1.0 }, r.f());
            if q.tunnel || !matches!(q.region(), Region::Coast | Region::Pass) { continue; }
            let p = q.at(sg * (q.hw + 0.85 + 7.5 * e * e), 0.0);
            if fbm(p.x * 0.31, p.z * 0.31, 2) < 0.24 + 0.05 * e { continue; }
            let g = f.at(p.x, p.z, true);
            if g.a < 0.75 { continue; }
            // Cut rock beside the road stays rock; growth keeps to the foot of it.
            if g.y - q.p.y > 0.7 + 0.12 * g.a { continue; }
            let tall = r.range(0.75, 1.3) * (0.62 + 0.5 * smooth(0.8, 3.5, g.a));
            let (l, w, h, c) = grass(&mut r, q.region() == Region::Coast, tall);
            tuft(&mut b.cards, Vec3::new(p.x, g.y - 0.05, p.z) - o, l, w * tall, h, r.f() * 3.14, c);
        }
        b
    }

    /// One slice of a coarse tile: ground first, then a few rows of forest at a time, then landmarks. True when finished.
    fn far_step(&self, f: &mut FarBuild) -> bool {
        const N: usize = (FAR_TILE / FAR_CELL) as usize;
        const W: usize = N + 3;
        const ROWS: usize = 4;
        let (ix, iz) = f.k;
        let o = f.b.origin;
        if f.g.len() < W * W {
            for _ in 0..W * 7 {
                let i = f.g.len();
                if i == W * W { break; }
                f.g.push(f.f.at(o.x + ((i % W) as f32 - 1.0) * FAR_CELL, o.z + ((i / W) as f32 - 1.0) * FAR_CELL, false));
            }
            if f.g.len() < W * W { return false; }
            let (g, b) = (&f.g, &mut f.b);
            let (mut lo, mut hi) = (f32::MAX, f32::MIN);
            for j in 1..W - 1 { for i in 1..W - 1 {
                let q = &g[j * W + i];
                let n = Vec3::new(g[j * W + i - 1].y - g[j * W + i + 1].y, 2.0 * FAR_CELL, g[(j - 1) * W + i].y - g[(j + 1) * W + i].y).normalize();
                // Under the fine tiles this surface ducks out of the way while the camera is near.
                let duck = if q.smp.tunnel { 0.95 } else { 0.14 } * (1.0 - smooth(MELT.1 + 2.0, MELT.1 + 18.0, q.a));
                let y = if q.a < 14.0 && !q.smp.tunnel { q.y.min(q.road_y - 1.3) } else { q.y };
                lo = lo.min(y); hi = hi.max(y);
                let p = Vec3::new((i - 1) as f32 * FAR_CELL, y, (j - 1) as f32 * FAR_CELL);
                b.mesh.v.push(vert(p, n, 1.0, Vec3::new(q.w[0], q.w[1], duck), [0.0, q.w[2] * (1.0 - smooth(720.0, 860.0, q.a)), 1.0], mat::TERRAIN, Vec2::new(p.x, p.z)));
            } }
            if hi > -3.5 { grid(&mut b.mesh, N as u32, N as u32 + 1); } else { b.mesh.v.clear(); }
            b.centre = o + Vec3::new(FAR_TILE * 0.5, (lo + hi) * 0.5, FAR_TILE * 0.5);
            b.radius = FAR_TILE * 0.71 + (hi - lo) * 0.5 + 20.0;
            if hi < 1.0 { f.row = usize::MAX; }
            return false;
        }
        let n = (FAR_TILE / GROVE) as usize;
        if f.row < n {
            for j in f.row..(f.row + ROWS).min(n) { for i in 0..n {
                // Skip cells that lie under water.
                let c = (j / 2 + 1) * W + i / 2 + 1;
                if [c, c + 1, c + W, c + W + 1].iter().all(|c| f.g[*c].y < -1.0) { continue; }
                if let Some(q) = self.plant(&f.f, ix * n as i32 + i as i32, iz * n as i32 + j as i32) {
                    let (l, size) = far_card(q.kind);
                    let c = q.tint.map(|c| (c as f32 / 255.0).powi(2));
                    let s = size * q.scale;
                    let v = |x: f32, y: f32| vert(q.p - o, Vec3::Y, 1.0, Vec3::from(c), [0.6, l as f32 / 255.0, if q.yaw > 3.14 { 1.0 } else { 0.0 }], mat::FAR_TREE, Vec2::new(x * s, y * s));
                    quad(&mut f.b.cards, [v(-0.5, 0.0), v(0.5, 0.0), v(-0.5, 1.0), v(0.5, 1.0)]);
                }
            } }
            f.row += ROWS;
            return false;
        }
        let FarBuild { b, f, .. } = f;
        self.landmarks(b, f, ix, iz);
        true
    }

    fn landmarks(&self, b: &mut Block, f: &Field, ix: i32, iz: i32) {
        let mut r = Rng::from2(self.seed ^ 0x1A9D, ix, iz);
        let o = b.origin;
        const W: [u8; 4] = [255; 4];
        let c4 = |c: [u8; 3]| [c[0], c[1], c[2], 255];
        for j in 0..16 { for i in 0..16 {
            let (x, z) = (o.x + 12.0 + i as f32 * 24.0, o.z + 12.0 + j as f32 * 24.0);
            let q = f.at(x, z, true);
            let (p, u, yaw) = (r.f(), r.f(), r.f() * 6.28);
            let mut put = |kind, p: Vec3, yaw, scale, tint, glow| b.props.push(Prop { kind, p, yaw, scale, tint, glow });
            let city = q.w[2] > 0.5 || (q.w[3] > 0.5 && q.a > 720.0);
            if city {
                if q.a < if q.smp.river != 0 { 62.0 } else { 33.0 } || q.a > 1050.0 || q.smp.tunnel || q.y < 1.0 || canal(x, z) || canal(x + 9.0, z) || canal(x - 9.0, z) { continue; }
                let deep = q.a > 210.0;
                if deep && (i + j * 3) % 4 != 0 { continue; }
                if p > if deep { 0.8 } else { 0.86 } { continue; }
                let ks = if q.a < 60.0 { [Kind::Tower0, Kind::Tower3, Kind::Tower5, Kind::Tower1] } else { [Kind::Tower1, Kind::Tower2, Kind::Tower4, Kind::Tower2] };
                let k = ks[r.below(4)];
                put(k, Vec3::new(x, q.y - 0.2, z), 1.5708 * r.below(4) as f32, if deep { r.range(1.0, 1.8) } else { r.range(0.72, 0.95) }, c4(NEON[r.below(5)]), r.range(0.6, 1.3));
                continue;
            }
            if q.w[0] + q.w[1] < 0.6 || q.smp.tunnel { 
                if q.w[3] > 0.6 && q.side.abs() > 0.0 && q.a > 80.0 && q.a < 420.0 && p < 0.014 { put(if u < 0.6 { Kind::Ship } else { Kind::Crane }, Vec3::new(x, 0.0, z), q.smp.h + r.range(-0.6, 0.6), 1.0, W, 1.0); }
                continue;
            }
            let coast = q.w[0] > q.w[1];
            let steep = (f.at(x + 4.0, z, true).y - q.y).hypot(f.at(x, z + 4.0, true).y - q.y) / 4.0;
            if coast && q.y < -1.5 {
                if q.a > 45.0 && q.a < 700.0 && p < 0.018 { put(Kind::Sailboat, Vec3::new(x, 0.0, z), yaw, r.range(0.9, 1.3), W, 0.0); }
                else if q.a > 40.0 && q.a < 260.0 && p > 0.982 { put(Kind::Stack, Vec3::new(x, -4.0, z), yaw, r.range(0.7, 1.7), [255, 240, 222, 255], 0.0); }
            } else if q.y > 2.0 && q.a > 14.0 && q.a < 420.0 && steep < 0.45 && p < 0.035 {
                if coast { put(if u < 0.5 { Kind::Villa0 } else { Kind::Villa1 }, Vec3::new(x, q.y - 0.8, z), q.smp.h + 1.57 * r.below(4) as f32, 1.0, W, 1.0); }
                else if u < 0.5 { put(Kind::Pavilion, Vec3::new(x, q.y - 0.3, z), q.smp.h + r.range(-0.4, 0.4), 1.0, W, 1.0); }
            } else if q.a > 9.0 && q.y > -2.0 && p < (steep - 0.35) * 0.5 {
                // Outcrops break through where the ground is steep, facing the road.
                let c = if coast { [240, 222, 205, 255] } else { [176, 178, 172, 255] };
                put(if u < 0.5 { Kind::CliffA } else { Kind::CliffB }, Vec3::new(x, q.y - 1.6, z), q.smp.h + r.range(-0.5, 0.5) + if q.side > 0.0 { 3.14 } else { 0.0 }, r.range(0.6, 1.25), c, 0.0);
            }
        } }
    }

    /// The road as seen from afar: a plain ribbon under the detailed one.
    fn far_road(&self, track: &Track, id: i32) -> Block {
        let s0 = id as f32 * FAR_ROAD;
        const STEP: f32 = 8.0;
        let n = (FAR_ROAD / STEP) as u32;
        let mid = track.at(s0 + FAR_ROAD * 0.5).p;
        let o = Vec3::new(mid.x.floor(), 0.0, mid.z.floor());
        let mut b = Block { origin: o, centre: mid, radius: FAR_ROAD * 0.5 + 20.0, ..Default::default() };
        const L: [f32; 5] = [-1.0, -0.5, 0.0, 0.5, 1.0];
        for i in 0..=n {
            let q = track.at(s0 + i as f32 * STEP);
            let urban = q.weight(Region::City) + q.weight(Region::Bridge);
            for f in L {
                let w = f * (q.hw + 0.7);
                let mut v = vert(q.at(w, -0.05) - o, Vec3::Y, 1.0, Vec3::ONE, [0.0, if q.tunnel { 0.0 } else { 1.0 }, q.hw / 16.0], mat::ASPHALT, Vec2::new(w, q.s.rem_euclid(640.0)));
                v.c[3] = if q.weight(Region::City) > 0.5 { 3 } else if urban > 0.5 { 2 } else { 0 };
                b.mesh.v.push(v);
            }
        }
        // Arc length wraps every 640 m; the strip that crosses the wrap gets an end of its own, so the markings do not smear.
        for i in 0..n { for j in 0..4u32 {
            let a = i * 5 + j;
            let mut e = a + 5;
            if b.mesh.v[e as usize].uv[1] < b.mesh.v[a as usize].uv[1] {
                let ends = [e, e + 1].map(|k| { let mut v = b.mesh.v[k as usize]; v.uv[1] += 640.0; v });
                e = b.mesh.v.len() as u32;
                b.mesh.v.extend(ends);
            }
            b.mesh.i.extend([a, a + 1, e, a + 1, e + 1, e]);
        } }
        b
    }

    /// One stretch of Tokyo street: rows of narrow buildings wall to wall, alleys, crossings, and everything that stands on the pavement.
    fn street(&self, track: &Track, id: i32, road: &[Sample], b: &mut Block) {
        use std::f32::consts::PI;
        if road.iter().all(|q| q.region() != Region::City || q.tunnel) { return; }
        const W: [u8; 4] = [255; 4];
        const SHOPS: [(Kind, f32, [f32; 3]); 10] = [
            (Kind::Shop0, 8.0, [1.0, 0.82, 0.60]), (Kind::Shop1, 6.0, [1.0, 0.45, 0.16]), (Kind::Shop2, 11.0, [0.86, 0.95, 1.0]), (Kind::Shop3, 13.0, [1.0, 0.50, 0.72]), (Kind::Shop4, 6.4, [1.0, 0.36, 0.12]),
            (Kind::Shop5, 9.0, [1.0, 0.70, 0.42]), (Kind::Shop6, 9.0, [0.72, 0.42, 1.0]), (Kind::Shop7, 6.6, [1.0, 0.78, 0.55]), (Kind::Shop8, 14.0, [0.95, 0.40, 0.85]), (Kind::Shop9, 10.0, [0.90, 0.97, 1.0]),
        ];
        const HUE: [[u8; 4]; 6] = [[255, 255, 255, 255], [255, 244, 228, 255], [226, 236, 248, 255], [238, 226, 214, 255], [214, 222, 216, 255], [248, 232, 236, 255]];
        let s0 = id as f32 * CHUNK;
        let ok = |q: &Sample| q.region() == Region::City && !q.tunnel;
        for sg in [-1.0f32, 1.0] {
            let mut r = Rng::from2(self.seed ^ 0x70C0, id, sg as i32);
            let yaw = |h: f32| if sg < 0.0 { h } else { h + PI };
            let mut last = 99;
            // Rows on this side of the street, then across the river where there is one.
            for far in [false, true] {
                let mut t = s0 + if id.rem_euclid(2) == 0 && !far { 10.0 } else { 0.0 };
                while t < s0 + CHUNK - 5.0 {
                    let q0 = track.at(t);
                    let river = q0.river as f32 == sg;
                    if !ok(&q0) || river != far { t += 2.0; continue; }
                    let lat = sg * (q0.hw + if far { RIVER + 5.0 } else { WALK });
                    let mut k = r.below(10);
                    if k == last { k = (k + 1 + r.below(8)) % 10; }
                    // Fronts touch along the building line, which is longer or shorter than the road itself in a bend.
                    let along = |w: f32| { let c = track.at(t + w * 0.5); w / (1.0 - lat * c.k).clamp(0.4, 2.5) };
                    let left = s0 + CHUNK - t;
                    if along(SHOPS[k].1) > left { match (0..10).filter(|i| along(SHOPS[*i].1) <= left + 0.4).max_by(|a, b| SHOPS[*a].1.total_cmp(&SHOPS[*b].1)) { Some(i) => k = i, None => break } }
                    let (kind, w, col) = SHOPS[k];
                    let ds = along(w);
                    let q = track.at(t + ds * 0.5);
                    let e = track.at(t + ds);
                    if !ok(&e) || (e.river as f32 == sg) != river { t += 2.0; continue; }
                    last = k;
                    // Follow the chord across the front, so neighbours meet corner to corner.
                    let (p0, p1) = (q0.at(lat, 0.18), e.at(lat, 0.18));
                    let h = (p1.z - p0.z).atan2(p1.x - p0.x);
                    let p = (p0 + p1) * 0.5;
                    let out = q.right() * -sg;
                    b.props.push(Prop { kind, p, yaw: yaw(h), scale: 1.0, tint: HUE[r.below(6)], glow: r.range(0.85, 1.15) });
                    let c = Vec3::from(col);
                    if !far { b.lights.push(Light { p: p + out * 1.5 + Vec3::Y * 2.3, color: c * c * 17.0, radius: 9.5, always: true, down: false }); }
                    if r.chance(0.75) { b.lights.push(Light { p: p + out * 2.0 + Vec3::Y * 7.5, color: lin(NEON[r.below(7)]) * 30.0, radius: 17.0, always: true, down: false }); }
                    if !far {
                        let x = |f: f32, d: f32| { let m = track.at(t + ds * f); m.at(lat - sg * d, 0.18) };
                        let m = r.f();
                        if m < 0.34 { let v = x(0.86, 0.95); b.props.push(Prop { kind: Kind::Vend, p: v, yaw: yaw(q.h), scale: 1.0, tint: W, glow: 1.0 }); b.lights.push(Light { p: v + out * 1.0 + Vec3::Y * 1.3, color: Vec3::new(0.75, 0.9, 1.0) * 6.0, radius: 5.0, always: true, down: false }); }
                        else if m < 0.50 { b.props.push(Prop { kind: Kind::Bikes, p: x(0.8, 0.9), yaw: yaw(q.h), scale: 1.0, tint: W, glow: 1.0 }); }
                        else if m < 0.66 { b.props.push(Prop { kind: Kind::Planter, p: x(0.12, 0.35), yaw: yaw(q.h), scale: 1.0, tint: W, glow: 1.0 }); }
                        if r.chance(0.55) { b.props.push(Prop { kind: Kind::Stand, p: x(0.2, 1.3), yaw: yaw(q.h) + PI * 0.5 + r.range(-0.25, 0.25), scale: 1.0, tint: W, glow: 1.0 }); }
                    }
                    t += ds + if r.chance(0.16) { r.range(1.3, 2.6) } else { 0.0 };
                }
            }
        }
        let mut wires = Mesh::default();
        let o = b.origin;
        for q in road.iter().take(road.len() - 1) {
            if !ok(q) { continue; }
            let cell = (q.s / DS).round() as i32;
            let mut put = |kind, p: Vec3, yaw, scale, glow| b.props.push(Prop { kind, p, yaw, scale, tint: W, glow });
            for sg in [-1.0f32, 1.0] { if q.s.rem_euclid(160.0) > 5.0 { put(Kind::GPost, q.at(sg * (q.hw + 0.39), 0.15), q.h, 1.0, 0.0); } }
            if cell % 80 == 77 { put(Kind::Signal, q.at(-q.hw - 0.75, 0.16), q.h, 1.0, 1.0); }
            // Every third crossing starts a shopping street behind a neon arch.
            if cell % 240 == 8 { put(Kind::Gate, q.p, q.h, 1.0, 1.0); for l in [-5.0, 0.0, 5.0] { b.lights.push(Light { p: q.at(l, 6.2), color: Vec3::new(1.0, 0.22, 0.14) * 34.0, radius: 15.0, always: true, down: false }); } }
            let mut put = |kind, p: Vec3, yaw, scale, glow| b.props.push(Prop { kind, p, yaw, scale, tint: W, glow });
            if (8..80).contains(&(cell.rem_euclid(240))) && cell % 9 == 4 && q.river == 0 { put(Kind::Garland, q.at(0.0, 7.4), q.h, 1.36, 1.0); }
            if cell % 16 == 0 {
                let sg = if cell % 32 == 0 { 1.0 } else { -1.0 };
                put(Kind::LampC, q.at(sg * (q.hw + 0.85), 0.16), if sg < 0.0 { q.h } else { q.h + PI }, 1.0, 1.0);
                b.lights.push(Light { p: q.at(sg * (q.hw - 1.05), 6.5), color: Vec3::new(1.0, 0.80, 0.56) * 26.0, radius: 16.0, always: false, down: false });
            }
            if cell % 16 == 7 {
                b.props.push(Prop { kind: Kind::Pole, p: q.at(-q.hw - 0.95, 0.16), yaw: q.h, scale: 1.0, tint: W, glow: 1.0 });
                let e = track.at(q.s + 16.0 * DS);
                if ok(&e) {
                    for (y, off) in [(7.36, -0.85), (7.36, 0.45), (8.16, -0.45), (8.16, 0.85), (8.96, -0.85), (8.96, 0.0), (8.96, 0.85), (6.0, 0.05), (5.7, 0.0)] {
                        sag(&mut wires, q.at(-q.hw - 0.95 + off, 0.16 + y) - o, e.at(-e.hw - 0.95 + off, 0.16 + y) - o, 0.55 + y * 0.02 + off * 0.08, if y < 7.0 { 0.030 } else { 0.016 });
                    }
                }
                // Service lines to the houses across the street.
                for (ds, y) in [(5.0, 7.2), (-4.0, 8.0)] { let e = track.at(q.s + ds); if e.river <= 0 { sag(&mut wires, q.at(-q.hw - 0.95, 8.2) - o, e.at(e.hw + WALK, y) - o, 0.5, 0.014); } }
            }
        }
        let n = b.mesh.v.len() as u32;
        b.mesh.v.append(&mut wires.v);
        b.mesh.i.extend(wires.i.iter().map(|i| i + n));
    }

    fn chunk(&self, track: &Track, id: i32) -> Block {
        let s0 = id as f32 * CHUNK;
        let n = (CHUNK / DS) as usize;
        let road: Vec<Sample> = (0..=n).map(|i| track.at(s0 + i as f32 * DS)).collect();
        let mid = road[n / 2].p;
        let o = Vec3::new(mid.x.floor(), 0.0, mid.z.floor());
        let mut b = Block { origin: o, centre: mid, radius: CHUNK * 0.5 + 70.0, ..Default::default() };
        let zone = *track.zone(s0 + CHUNK * 0.5);
        let zseed = (zone.s0 as i32).unsigned_abs() as usize;
        let neon = [NEON[zseed % 5], NEON[(zseed / 7 + 1 + zseed % 5) % 5]];
        let c3 = |c: [u8; 3]| [c[0], c[1], c[2], 255];
        let mut mesh = Mesh::default();
        let mut sw = Sweep { m: &mut mesh, o };

        // Road surface: lateral uv in metres, arc length along.
        let urban = road[n / 2].weight(Region::City) + road[n / 2].weight(Region::Bridge);
        let base = sw.m.v.len() as u32;
        const L: [f32; 9] = [-1.0, -0.8, -0.5, -0.25, 0.0, 0.25, 0.5, 0.8, 1.0];
        for q in &road {
            for f in L {
                let w = f * (q.hw + 0.5);
                let crown = q.crown(w);
                let nn = (Vec3::Y + q.right() * f * 0.014).normalize();
                sw.m.v.push(vert(q.at(w, crown) - o, nn, if q.tunnel { 0.9 } else { 1.0 }, Vec3::new(0.05, 0.05, 0.053), [0.7, if q.tunnel { 0.0 } else { 1.0 }, q.hw / 16.0], mat::ASPHALT, Vec2::new(w, along(q, &road))));
                // Marking style: country roads or multi-lane expressway.
                sw.m.v.last_mut().unwrap().c[3] = if q.weight(Region::City) > 0.5 { 3 } else if urban > 0.5 { 2 } else { 0 };
            }
        }
        let k = L.len() as u32;
        for i in 0..n as u32 { for j in 0..k - 1 {
            let a = base + i * k + j;
            sw.m.i.extend([a, a + 1, a + k, a + 1, a + k + 1, a + k]);
        } }

        // Furniture is swept over runs of samples that share a style.
        let style = |q: &Sample| if q.tunnel { 9u8 } else if q.region() == Region::City { [4, 2, 5][(q.river + 1) as usize] } else { q.region() as u8 };
        let mut i0 = 0;
        while i0 < n {
            let st = style(&road[i0]);
            let mut i1 = i0 + 1;
            while i1 < n && style(&road[i1]) == st { i1 += 1; }
            let run = &road[i0..=i1];
            let v = Vec2::new;
            let steel = Vec3::new(0.42, 0.42, 0.44);
            let conc = Vec3::new(0.30, 0.295, 0.285);
            for sg in [-1.0f32, 1.0] {
                let f = sg < 0.0;
                match st {
                    0 | 1 if sg > 0.0 || (st == 0 && (id / 3) % 4 == 1) => {
                        // W-beam guard rail with a gravel shoulder.
                        sw.run(run, |q| vec![v(sg * (q.hw + 0.45), 0.0), v(sg * (q.hw + 2.6), -0.35)], !f, Vec3::new(0.21, 0.165, 0.115), [0.95, 9.0 / 255.0, 0.0], mat::ROCK, |_| 0.9);
                        let w = [(0.0, 0.44), (0.05, 0.49), (0.05, 0.55), (0.0, 0.60), (0.05, 0.65), (0.05, 0.71), (0.0, 0.76)];
                        sw.run(run, |q| w.iter().map(|p| v(sg * (q.hw + 0.12 - p.0), p.1)).collect(), f, steel, [0.38, 0.9, 0.0], mat::STD, |_| 1.0);
                        sw.run(run, |q| vec![v(sg * (q.hw + 0.13), 0.76), v(sg * (q.hw + 0.13), 0.44)], f, steel, [0.45, 0.9, 0.0], mat::STD, |_| 0.8);
                    }
                    0 | 1 => {
                        // Low dry-stone wall.
                        let (h, c) = if st == 0 { (0.55, Vec3::new(0.36, 0.29, 0.22)) } else { (0.75, Vec3::new(0.17, 0.18, 0.15)) };
                        sw.run(run, |q| vec![v(sg * (q.hw + 0.05), -0.05), v(sg * (q.hw + 0.10), h), v(sg * (q.hw + 0.55), h), v(sg * (q.hw + 0.60), -0.4)], f, c, [0.92, 8.0 / 255.0, 0.0], mat::ROCK, |i| if i == 0 { 0.45 } else { 1.0 });
                    }
                    2 | 4 | 5 => {
                        // Kerb, paved footway with a tactile strip, guard pipes.
                        let pave = Vec3::new(0.27, 0.262, 0.25);
                        let river = (st == 4 && f) || (st == 5 && !f);
                        sw.run(run, |q| vec![v(sg * (q.hw + 0.30), -0.02), v(sg * (q.hw + 0.32), 0.14), v(sg * (q.hw + 0.50), 0.16)], f, conc, [0.8, 0.0, 0.0], mat::CONCRETE, |i| if i == 0 { 0.6 } else { 1.0 });
                        sw.run(run, |q| vec![v(sg * (q.hw + 0.50), 0.16), v(sg * (q.hw + WALK + 0.35), 0.18)], f, pave, [0.7, 1.0, 0.0], mat::CONCRETE, |i| if i == 0 { 1.0 } else { 0.55 });
                        sw.run(run, |q| vec![v(sg * (q.hw + 1.75), 0.176), v(sg * (q.hw + 2.05), 0.177)], f, Vec3::new(0.52, 0.34, 0.03), [0.6, 0.0, 0.0], mat::STD, |_| 1.0);
                        let open: Vec<Sample> = run.iter().copied().filter(|q| q.s.rem_euclid(160.0) > 5.0).collect();
                        for y in [0.42, 0.74] { sw.run(&open, |q| vec![v(sg * (q.hw + 0.36), y), v(sg * (q.hw + 0.36), y + 0.06), v(sg * (q.hw + 0.42), y + 0.06), v(sg * (q.hw + 0.42), y), v(sg * (q.hw + 0.36), y)], f, Vec3::new(0.62, 0.63, 0.62), [0.4, 0.0, 0.0], mat::STD, |_| 1.0); }
                        if river {
                            // Quay parapet, river wall, and the far bank with its own footway.
                            sw.run(run, |q| vec![v(sg * (q.hw + WALK), 0.17), v(sg * (q.hw + WALK), 1.05), v(sg * (q.hw + WALK + 0.35), 1.05), v(sg * (q.hw + WALK + 0.35), -9.0)], f, conc, [0.8, 0.0, 0.0], mat::CONCRETE, |i| if i == 0 { 0.6 } else { 1.0 });
                            sw.run(run, |q| vec![v(sg * (q.hw + RIVER), -9.0), v(sg * (q.hw + RIVER), 0.17), v(sg * (q.hw + RIVER + 12.0), 0.18)], f, pave, [0.8, 1.0, 0.0], mat::CONCRETE, |_| 1.0);
                        }
                    }
                    3 => {
                        let drop = 2.6;
                        let top = 0.62;
                        sw.run(run, |q| vec![v(sg * (q.hw + 0.02), 0.0), v(sg * (q.hw + 0.08), 0.28), v(sg * (q.hw + 0.25), top), v(sg * (q.hw + 0.55), top), v(sg * (q.hw + 0.60), -drop), v(0.0, -drop - 0.3)], f, conc, [0.8, 0.0, 0.0], mat::CONCRETE, |i| if i == 0 { 0.5 } else { 1.0 });
                        let c = lin(neon[(sg > 0.0) as usize]);
                        sw.run(run, |q| vec![v(sg * (q.hw + 0.13), 0.50), v(sg * (q.hw + 0.17), 0.60)], f, c, [0.4, 0.0, 1.0], mat::NEON, |_| 1.0);
                        if st == 3 {
                            for y in [0.95, 1.30] { sw.run(run, |q| vec![v(sg * (q.hw + 0.36), y), v(sg * (q.hw + 0.36), y + 0.08), v(sg * (q.hw + 0.44), y + 0.08), v(sg * (q.hw + 0.44), y)], f, steel, [0.35, 0.9, 0.0], mat::STD, |_| 1.0); }
                        }
                    }
                    _ => {}
                }
            }
            if st == 9 {
                // Bore: vault of precast rings; on each side a kerb with a service walkway, tiled wall, steel ledge with a light line under it, handrail, cable tray.
                const ARC: usize = 26;
                sw.shell(run, |q| {
                    let mut u = 0.0;
                    let mut last = vault(q, std::f32::consts::PI).0;
                    (0..=ARC).map(|i| {
                        let (p, n) = vault(q, std::f32::consts::PI * (1.0 - i as f32 / ARC as f32));
                        u += (p - last).length(); last = p;
                        (p, n, u, if i == 0 || i == ARC { 0.6 } else { 0.95 })
                    }).collect()
                }, Vec3::new(0.30, 0.292, 0.28), [0.8, 0.0, 0.0], mat::TILE);
                let warm = Vec3::new(1.0, 0.58, 0.25);
                let alu = Vec3::new(0.50, 0.50, 0.51);
                for sg in [-1.0f32, 1.0] {
                    let f = sg < 0.0;
                    sw.run(run, |q| vec![v(sg * (q.hw + 0.02), -0.03), v(sg * (q.hw + 0.05), 0.19), v(sg * (q.hw + 0.09), 0.23), v(sg * (q.hw + BORE), 0.25)], f, conc, [0.8, 0.0, 0.0], mat::CONCRETE, |i| if i == 0 || i == 3 { 0.5 } else { 1.0 });
                    // The section coordinate of the wall is its height above the walkway: every course of tiles follows the road.
                    let wall = |q: &Sample| { let w = q.hw + BORE; let n = v(-sg, 0.0); let mut p = vec![(v(sg * w, 0.25), n, 0.0, 0.45), (v(sg * w, 0.75), n, 0.5, 0.9), (v(sg * w, 2.7), n, 2.45, 1.0), (v(sg * w, SPRING), n, SPRING - 0.25, 0.75)]; if !f { p.reverse(); } p };
                    sw.shell(run, wall, Vec3::new(0.60, 0.57, 0.50), [0.2, 1.0 / 255.0, 0.0], mat::TILE);
                    // Ledge: underside with a recessed lens, lip, top.
                    let l = |q: &Sample, d: f32, y: f32| v(sg * (q.hw + BORE - d), y);
                    sw.run(run, |q| vec![l(q, 0.0, 3.10), l(q, 0.04, 3.10), l(q, 0.045, 3.125)], f, alu, [0.35, 0.9, 0.0], mat::STD, |_| 0.8);
                    sw.run(run, |q| vec![l(q, 0.045, 3.122), l(q, 0.115, 3.122)], f, warm, [0.4, 1.0, 0.62], mat::LIT, |_| 1.0);
                    sw.run(run, |q| vec![l(q, 0.115, 3.125), l(q, 0.12, 3.085), l(q, 0.15, 3.085), l(q, 0.15, 3.20), l(q, 0.0, 3.22)], f, alu, [0.35, 0.9, 0.0], mat::STD, |_| 1.0);
                    sw.pipe(run, |q| l(q, 0.10, 1.22), 0.024, 6, alu, [0.3, 0.95, 0.0], mat::STD);
                    // Tray on the vault above the ledge, three cables in it.
                    let tray = std::f32::consts::FRAC_PI_2 - sg * 1.30;
                    let t = |q: &Sample, out: f32, along: f32| { let (p, n) = vault(q, tray); p + n * out + v(-n.y, n.x) * along * sg };
                    sw.run(run, |q| vec![t(q, 0.16, 0.0), t(q, 0.05, 0.0), t(q, 0.05, -0.34), t(q, 0.16, -0.34)], f, alu * 0.8, [0.5, 0.8, 0.0], mat::STD, |_| 0.8);
                    sw.run(run, |q| vec![t(q, 0.16, -0.34), t(q, 0.045, -0.34), t(q, 0.045, 0.0), t(q, 0.16, 0.0)], f, alu * 0.8, [0.5, 0.8, 0.0], mat::STD, |_| 0.8);
                    for (a, r) in [(-0.07, 0.036), (-0.16, 0.028), (-0.245, 0.040)] { sw.pipe(run, |q| t(q, 0.085 + r * 0.4, a), r, 6, Vec3::splat(0.016), [0.55, 0.0, 0.0], mat::STD); }
                }
                // The hill goes on over the bore, joined to the land on both sides.
                let f = Field::new(track, mid.x, mid.z, CHUNK * 0.5 + 12.0);
                const K: usize = 9;
                let lat = |i: usize| (i as f32 / (K - 1) as f32 * 2.0 - 1.0) * 13.0;
                let base = sw.m.v.len() as u32;
                for (i, q) in run.iter().enumerate() { for j in 0..K {
                    let p = q.at(lat(j), 0.0);
                    let h = |x: f32, z: f32| f.at(x, z, false);
                    let g = h(p.x, p.z);
                    let sunk = if j == 0 || j == K - 1 { 0.6 } else { 0.0 } + if i == 0 && i0 > 0 || i + 1 == run.len() && i1 < n { 0.3 } else { 0.0 };
                    let nn = Vec3::new(h(p.x - 1.5, p.z).y - h(p.x + 1.5, p.z).y, 3.0, h(p.x, p.z - 1.5).y - h(p.x, p.z + 1.5).y).normalize();
                    let y = if g.smp.tunnel { g.y } else { q.p.y + MOUTH - 0.9 };
                    sw.m.v.push(vert(Vec3::new(p.x, y - sunk, p.z) - o, nn, 1.0, Vec3::new(g.w[0], g.w[1], 0.0), [1.0, g.w[2] * 0.0, 0.0], mat::TERRAIN, Vec2::new(p.x, p.z)));
                } }
                for i in 0..run.len() as u32 - 1 { for j in 0..K as u32 - 1 { let a = base + i * K as u32 + j; sw.m.i.extend([a, a + 1, a + K as u32, a + 1, a + K as u32 + 1, a + K as u32]); } }
                // Roof slab closes the trench seen from above and keeps sunlight out.
                sw.run(run, |_| vec![v(-11.5, 9.0), v(11.5, 9.0)], false, conc, [0.9, 0.0, 0.0], mat::ROCK, |_| 1.0);
            }
            i0 = i1;
        }
        b.mesh = mesh;

        // --- point furniture ---
        let mut put = |kind, p: Vec3, yaw, scale, tint: [u8; 4], glow| b.props.push(Prop { kind, p, yaw, scale, tint, glow });
        for (i, q) in road.iter().take(n).enumerate() {
            let s = q.s;
            let reg = q.region();
            let yaw = q.h;
            let cell = (s / DS).round() as i32;
            if q.tunnel {
                let half = std::f32::consts::FRAC_PI_2;
                for sg in [-1.0f32, 1.0] {
                    let turn = if sg < 0.0 { yaw } else { yaw + std::f32::consts::PI };
                    if cell % 5 == 0 {
                        let (p, n) = vault(q, half - sg * 0.60);
                        put(Kind::TLamp, q.at(p.x, p.y), turn, 1.0, [255, 178, 96, 255], 2.6);
                        b.lights.push(Light { p: q.at(p.x + n.x * 0.42, p.y + n.y * 0.42), color: Vec3::new(1.0, 0.56, 0.23) * 40.0, radius: 15.0, always: true, down: true });
                    }
                    if cell % 3 == 0 { put(Kind::Stud, q.at(sg * (q.hw + 0.10), 0.23), yaw, 1.0, [255; 4], 1.0); }
                }
                if cell % 32 == 12 { put(Kind::JetFan, q.at(0.0, SPRING + RISE), yaw, 1.0, [255; 4], 1.0); }
                if cell % 28 == 6 { put(Kind::Sos, q.at(q.hw + BORE, 0.25), yaw, 1.0, [255; 4], 1.0); b.lights.push(Light { p: q.at(q.hw + BORE - 0.9, 2.5), color: Vec3::new(1.0, 0.10, 0.05) * 3.0, radius: 6.0, always: true, down: false }); }
                if cell % 28 == 20 { put(Kind::ExitSign, q.at(-q.hw - BORE, 2.55), yaw + std::f32::consts::PI, 1.0, [255; 4], 1.0); b.lights.push(Light { p: q.at(-q.hw - BORE + 0.62, 2.0), color: Vec3::new(0.05, 1.0, 0.45) * 2.0, radius: 5.0, always: true, down: false }); }
            } else { match reg {
                Region::Coast | Region::Pass => {
                    put(Kind::RailPost, q.at(q.hw + 0.22, 0.0), yaw, 1.0, [255; 4], 0.0);
                    if reg == Region::Coast && (id / 3) % 4 == 1 { put(Kind::RailPost, q.at(-q.hw - 0.22, 0.0), yaw, 1.0, [255; 4], 0.0); }
                    if reg == Region::Pass && cell % 11 == 0 {
                        let sg = if (cell / 11) % 2 == 0 { -1.0 } else { 1.0 };
                        let p = q.at(sg * (q.hw + 1.25), -0.05);
                        put(Kind::Lantern, p, yaw, 1.0, [255; 4], 1.0);
                        b.lights.push(Light { p: p + Vec3::Y * 1.5, color: Vec3::new(1.0, 0.50, 0.17) * 13.0, radius: 11.0, always: false, down: false });
                    }
                    if reg == Region::Coast && cell % 24 == 0 {
                        let p = q.at(-q.hw - 1.0, 0.0);
                        put(Kind::Lamp, p, yaw, 1.0, [255; 4], 1.0);
                        b.lights.push(Light { p: q.at(-q.hw + 0.4, 6.0), color: Vec3::new(1.0, 0.62, 0.30) * 42.0, radius: 19.0, always: false, down: false });
                    }
                }
                Region::City => {}
                Region::Bridge => {
                    if cell % 2 == 0 { for sg in [-1.0, 1.0] { put(Kind::RailPost, q.at(sg * (q.hw + 0.4), 0.62), yaw, 1.0, [255; 4], 0.0); } }
                    if cell % 16 == 0 {
                        let sg = if (cell / 16) % 2 == 0 { -1.0 } else { 1.0 };
                        put(Kind::Lamp, q.at(sg * (q.hw + 0.3), 0.6), yaw + if sg > 0.0 { std::f32::consts::PI } else { 0.0 }, 1.0, [255; 4], 1.0);
                        b.lights.push(Light { p: q.at(sg * (q.hw - 1.0), 6.6), color: Vec3::new(1.0, 0.66, 0.38) * 40.0, radius: 19.0, always: true, down: false });
                    }
                }
            } }
            // Portals where the tunnel state flips.
            let nx = &road[i + 1];
            if q.tunnel != nx.tunnel {
                let (e, y) = if nx.tunnel { (nx, nx.h) } else { (q, q.h + std::f32::consts::PI) };
                put(Kind::Portal, e.p, y, 1.0, [255; 4], 1.0);
                for l in [-6.2, 6.2] { let d = Vec3::new(y.cos(), 0.0, y.sin()); b.lights.push(Light { p: e.at(l, 8.4) - d * 1.6, color: Vec3::new(1.0, 0.72, 0.44) * 30.0, radius: 15.0, always: false, down: true }); }
            }
        }
        self.street(track, id, &road, &mut b);
        let mut put = |kind, p: Vec3, yaw, scale, tint: [u8; 4], glow| b.props.push(Prop { kind, p, yaw, scale, tint, glow });
        // Chevron boards on the outside of tight corners.
        for c in &track.corners {
            if c.angle < 0.95 { continue; }
            let mut s = c.s0 + (c.s1 - c.s0) * 0.25;
            while s < c.s1 - (c.s1 - c.s0) * 0.2 {
                if s >= s0 && s < s0 + CHUNK {
                    let q = track.at(s);
                    if !q.tunnel { put(Kind::Chevron, q.at(-c.dir * (q.hw + 0.75), if matches!(q.region(), Region::City) { 0.5 } else { 0.0 }), q.h + c.dir * 0.35, if c.dir > 0.0 { 1.0 } else { -1.0 }, [255, 190, 70, 255], 1.0); }
                }
                s += 11.0;
            }
        }
        // Cable-stayed spans every 260 m of bridge.
        let q = road[n / 2];
        if q.region() == Region::Bridge && id.rem_euclid(3) == 0 && !q.tunnel {
            put(Kind::Pylon, q.p, q.h, 1.0, [255; 4], 1.0);
            put(Kind::PylonGlow, q.p, q.h, 1.0, c3(neon[0]), 1.0);
            // Floodlights at the feet wash the steel from below.
            for sg in [-1.0f32, 1.0] { b.lights.push(Light { p: q.at(sg * 9.4, 2.0) - Vec3::new(q.h.cos(), 0.0, q.h.sin()) * 4.0, color: Vec3::new(1.0, 0.80, 0.58) * 46.0, radius: 24.0, always: false, down: false }); }
            let mut sw = Sweep { m: &mut b.mesh, o };
            for sg in [-1.0f32, 1.0] { for j in 1..=9 { for fwd in [-1.0f32, 1.0] {
                let e = track.at(q.s + fwd * j as f32 * 11.0);
                if e.region() != Region::Bridge { continue; }
                let h = 34.0 + j as f32 * 3.1;
                let (a, bb) = (q.at(sg * ((8.2 - (h - 30.0) * 0.2016).max(1.65) + 0.12), h) + Vec3::new(q.h.cos(), 0.0, q.h.sin()) * fwd * 2.0, e.at(sg * (e.hw + 0.4), 0.6));
                cable(sw.m, a - o, bb - o, 0.055);
            } } }
            let _ = &mut sw;
        }
        b
    }
}

/// Two triangles per cell; the diagonal runs from (1,0) to (0,1) at every scale.
fn grid(m: &mut Mesh, n: u32, k: u32) {
    for j in 0..n { for i in 0..n {
        let a = j * k + i;
        m.i.extend([a, a + k, a + 1, a + 1, a + k, a + k + 1]);
    } }
}

/// A wire hanging between two points.
fn sag(m: &mut Mesh, a: Vec3, b: Vec3, drop: f32, r: f32) {
    const N: usize = 7;
    let w = (b - a).cross(Vec3::Y).normalize_or_zero();
    let base = m.v.len() as u32;
    for i in 0..=N {
        let t = i as f32 / N as f32;
        let p = a.lerp(b, t) - Vec3::Y * drop * 4.0 * t * (1.0 - t);
        for n in [w, Vec3::Y, -w, -Vec3::Y] { m.v.push(vert(p + n * r, n, 1.0, Vec3::splat(0.012), [0.6, 0.0, 0.0], mat::STD, Vec2::ZERO)); }
    }
    for i in 0..N as u32 { for j in 0..4 { let (a, b) = (base + i * 4 + j, base + i * 4 + (j + 1) % 4); m.i.extend([a, b, a + 4, b, b + 4, a + 4]); } }
}

fn cable(m: &mut Mesh, a: Vec3, b: Vec3, r: f32) {
    let d = (b - a).normalize();
    let u = d.cross(Vec3::Y).normalize_or_zero();
    let w = d.cross(u);
    let base = m.v.len() as u32;
    for p in [a, b] { for i in 0..4 {
        let t = i as f32 * std::f32::consts::FRAC_PI_2;
        let n = u * t.cos() + w * t.sin();
        m.v.push(vert(p + n * r, n, 1.0, Vec3::splat(0.5), [0.45, 0.7, 0.0], mat::STD, Vec2::ZERO));
    } }
    for i in 0..4u32 { let j = (i + 1) % 4; m.i.extend([base + i, base + j, base + 4 + i, base + j, base + 4 + j, base + 4 + i]); }
}
