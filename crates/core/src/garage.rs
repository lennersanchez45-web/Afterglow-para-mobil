//! The garage: a hall high above the bay where all the cars stand in a row, nose to a glass front that faces the sunset. Built like a piece of
//! road, so the renderer lights it with everything it has.
use crate::geo::{mat, vert, Mesh, Vertex};
use crate::math::Rng;
use crate::meta::CARS;
use crate::world::{Block, Key, Kind, Light, Prop, World, NEON};
use glam::{Vec2, Vec3};

/// Height of the floor above the sea, distance between two cars, and the hall: back wall, glass front, half its length, ceiling.
pub const FLOOR: f32 = 44.0;
pub const BAY: f32 = 8.5;
pub const BACK: f32 = -6.6;
pub const FRONT: f32 = 8.8;
pub const HALF: f32 = CARS.len() as f32 * BAY * 0.5 + 1.0;
pub const TOP: f32 = 4.8;
/// Height of the ring light over each car.
pub const RING: f32 = 3.35;

/// Where car `i` stands; fractions lie between two bays. All of them face +X, and seen from the front the row runs left to right, as in the menu.
pub fn spot(i: f32) -> Vec3 { Vec3::new(0.0, FLOOR, ((CARS.len() as f32 - 1.0) * 0.5 - i) * BAY) }

/// Four corners and what lies on them. `uv` runs along the two edges.
struct Face { at: Vec3, u: Vec3, v: Vec3, n: Vec3, c: Vec3, m: [f32; 3], id: u8, uv: [Vec2; 3], ao: [f32; 4] }
fn face(m: &mut Mesh, f: Face) {
    let b = m.v.len() as u32;
    let k = |p: Vec3, uv: Vec2, ao: f32| -> Vertex { vert(p, f.n, ao, f.c, f.m, f.id, uv) };
    m.v.extend([k(f.at, f.uv[0], f.ao[0]), k(f.at + f.u, f.uv[0] + f.uv[1], f.ao[1]), k(f.at + f.v, f.uv[0] + f.uv[2], f.ao[2]), k(f.at + f.u + f.v, f.uv[0] + f.uv[1] + f.uv[2], f.ao[3])]);
    m.i.extend([b, b + 1, b + 2, b + 2, b + 1, b + 3]);
}
/// A plain bar between two corners.
fn bar(m: &mut Mesh, a: Vec3, b: Vec3, c: Vec3, k: [f32; 3], id: u8) {
    let d = b - a;
    let (x, y, z) = (Vec3::X * d.x, Vec3::Y * d.y, Vec3::Z * d.z);
    for (at, u, v, n) in [(a, y, z, -Vec3::X), (a + x, y, z, Vec3::X), (a, x, z, -Vec3::Y), (a + y, x, z, Vec3::Y), (a, x, y, -Vec3::Z), (a + z, x, y, Vec3::Z)] {
        face(m, Face { at, u, v, n, c, m: k, id, uv: [Vec2::ZERO, Vec2::X * u.length(), Vec2::Y * v.length()], ao: [1.0; 4] });
    }
}

/// The hall as a world of its own: one block for the room, one for the bay and the city across the water.
pub fn hall() -> World {
    let mut w = World::new(1);
    let mut b = Block { origin: Vec3::new(0.0, FLOOR, 0.0), centre: Vec3::new(1.0, FLOOR + 2.0, 0.0), radius: HALF + 8.0, ..Default::default() };
    // The floor is a block of its own: ground takes shadows but casts none.
    let mut ground = Block { origin: b.origin, centre: b.centre, radius: b.radius, ..Default::default() };
    let m = &mut b.mesh;
    let (len, deep) = (2.0 * HALF, FRONT - BACK);
    let steel = Vec3::new(0.045, 0.047, 0.052);
    // Floor and walls are cut into pieces: light and shade inside a piece can only change evenly.
    let n = CARS.len() * 2;
    for i in 0..n {
        let (z, dz) = (-HALF + len * i as f32 / n as f32, len / n as f32);
        for (x0, x1) in [(BACK, BACK + 1.2), (BACK + 1.2, FRONT + 1.6)] {
            let dark = if x0 == BACK { 0.55 } else { 1.0 };
            face(&mut ground.mesh, Face { at: Vec3::new(x0, 0.0, z), u: Vec3::X * (x1 - x0), v: Vec3::Z * dz, n: Vec3::Y, c: Vec3::new(0.062, 0.060, 0.058), m: [0.12, 0.0, 0.0], id: mat::POLISHED, uv: [Vec2::new(x0, z), Vec2::X * (x1 - x0), Vec2::Y * dz], ao: [dark, 1.0, dark, 1.0] });
        }
        let wall = |m: &mut Mesh, y0: f32, y1: f32, c: Vec3, k: [f32; 3], a: [f32; 2]| face(m, Face { at: Vec3::new(BACK, y0, z), u: Vec3::Y * (y1 - y0), v: Vec3::Z * dz, n: Vec3::X, c, m: k, id: mat::TILE, uv: [Vec2::new(y0, z), Vec2::X * (y1 - y0), Vec2::Y * dz], ao: [a[0], a[1], a[0], a[1]] });
        let tiles = Vec3::new(0.24, 0.235, 0.225);
        wall(m, 0.0, 0.5, tiles, [0.2, 1.0 / 255.0, 0.0], [0.5, 1.0]);
        wall(m, 0.5, 2.80, tiles, [0.2, 1.0 / 255.0, 0.0], [1.0, 1.0]);
        wall(m, 2.80, TOP, Vec3::new(0.11, 0.108, 0.105), [0.8, 0.0, 0.0], [1.0, 0.6]);
        face(m, Face { at: Vec3::new(BACK, TOP, z), u: Vec3::X * (deep + 0.6), v: Vec3::Z * dz, n: -Vec3::Y, c: Vec3::new(0.075, 0.074, 0.073), m: [0.8, 0.0, 0.0], id: mat::TILE, uv: [Vec2::new(BACK, z), Vec2::X * (deep + 0.6), Vec2::Y * dz], ao: [0.6, 0.9, 0.6, 0.9] });
        // roof slab above, so nothing leaks in between
        face(m, Face { at: Vec3::new(BACK - 0.4, TOP + 0.35, z), u: Vec3::X * (deep + 1.6), v: Vec3::Z * dz, n: Vec3::Y, c: Vec3::splat(0.12), m: [0.9, 0.0, 0.0], id: mat::TILE, uv: [Vec2::new(0.0, z), Vec2::X * deep, Vec2::Y * dz], ao: [1.0; 4] });
    }
    for sg in [-1.0f32, 1.0] {
        for (y0, y1, c, k) in [(0.0, 2.80, Vec3::new(0.24, 0.235, 0.225), [0.2, 1.0 / 255.0, 0.0]), (2.80, TOP, Vec3::new(0.11, 0.108, 0.105), [0.8, 0.0, 0.0])] {
            face(m, Face { at: Vec3::new(BACK, y0, sg * HALF), u: Vec3::Y * (y1 - y0), v: Vec3::X * deep, n: Vec3::Z * -sg, c, m: k, id: mat::TILE, uv: [Vec2::new(y0, 0.0), Vec2::X * (y1 - y0), Vec2::Y * deep], ao: [0.7, 1.0, 0.7, 1.0] });
        }
    }
    // The trim where tiles end, and the line of light that sits on it.
    bar(m, Vec3::new(BACK, 2.80, -HALF), Vec3::new(BACK + 0.10, 2.86, HALF), Vec3::splat(0.5), [0.35, 0.9, 0.0], mat::STD);
    // Beams across the hall between the bays, a duct and pipes along it.
    for i in 0..=CARS.len() {
        let z = -HALF + 1.0 + i as f32 * BAY;
        for (y0, y1, h) in [(TOP - 0.34, TOP - 0.32, 0.11), (TOP - 0.02, TOP, 0.11), (TOP - 0.32, TOP - 0.02, 0.008)] {
            bar(m, Vec3::new(BACK, y0, z - h), Vec3::new(FRONT, y1, z + h), steel, [0.5, 0.5, 0.0], mat::STD);
        }
    }
    bar(m, Vec3::new(BACK + 0.5, TOP - 0.95, -HALF), Vec3::new(BACK + 1.15, TOP - 0.45, HALF), Vec3::new(0.30, 0.31, 0.32), [0.36, 0.85, 0.0], mat::STD);
    for (x, r, c) in [(1.35, 0.05, Vec3::new(0.32, 0.05, 0.03)), (1.52, 0.035, Vec3::splat(0.25)), (1.66, 0.035, Vec3::splat(0.25))] {
        bar(m, Vec3::new(BACK + x - r, TOP - 0.62 - r, -HALF), Vec3::new(BACK + x + r, TOP - 0.62 + r, HALF), c, [0.4, 0.3, 0.0], mat::STD);
    }
    bar(m, Vec3::new(BACK - 0.4, -0.9, -HALF - 0.4), Vec3::new(FRONT + 1.6, -0.40, HALF + 0.4), Vec3::splat(0.12), [0.9, 0.0, 0.0], mat::CONCRETE);
    for i in 0..CARS.len() {
        let z = spot(i as f32).z;
        // The ring over each car shines down from three places along it, so the light wraps round the body.
        for x in [-1.9f32, 0.0, 1.9] { b.lights.push(Light { p: Vec3::new(x, FLOOR + RING - 0.05, z), color: Vec3::new(1.0, 0.95, 0.88) * 9.0, radius: 7.5, always: true, down: true }); }
    }
    let mut front = Block { origin: b.origin, centre: b.centre, radius: b.radius, ..Default::default() };
    // Glass front, a block of its own because it is too thin for the picture mirrors are fed from: slender posts, a rail at hip height and one above head height, a sill, the edge of the terrace.
    let posts = CARS.len() * 3;
    for i in 0..=posts {
        let z = -HALF + len * i as f32 / posts as f32;
        bar(&mut front.mesh, Vec3::new(FRONT - 0.09, 0.0, z - 0.035), Vec3::new(FRONT + 0.09, TOP, z + 0.035), steel * 0.7, [0.42, 0.6, 0.0], mat::STD);
    }
    for (y0, y1, d) in [(0.0, 0.16, 0.11), (3.55, 3.62, 0.08), (TOP - 0.20, TOP, 0.12)] {
        bar(&mut front.mesh, Vec3::new(FRONT - d, y0, -HALF), Vec3::new(FRONT + d, y1, HALF), steel * 0.7, [0.42, 0.6, 0.0], mat::STD);
    }
    w.chunks.insert(0, b);
    w.chunks.insert(1, front);
    w.tiles.insert((0, 0), ground);
    w.added.extend([Key::Chunk(0), Key::Chunk(1), Key::Tile(0, 0)]);

    // Across the water: a harbour city on both sides of where the sun goes down, ships in between.
    let mut far = Block { origin: Vec3::ZERO, centre: Vec3::new(620.0, 40.0, 0.0), radius: 900.0, ..Default::default() };
    let mut r = Rng::new(20);
    for (side, x0, x1, z0, z1) in [(-1.0f32, 330.0f32, 980.0f32, 70.0f32, 620.0f32), (1.0, 300.0, 980.0, 190.0, 700.0)] {
        let (a, c) = (Vec3::new(x0 - 40.0, -6.0, side * z0), Vec3::new(x1 + 60.0, 2.4, side * z1));
        bar(&mut far.mesh, a.min(c), a.max(c), Vec3::splat(0.07), [0.9, 0.0, 0.0], mat::CONCRETE);
        let (mut x, mut row) = (x0, 0);
        while x < x1 {
            let mut z = z0 + 24.0 + 22.0 * (row % 2) as f32;
            while z < z1 - 20.0 {
                let kind = if row == 0 { [Kind::Tower0, Kind::Tower3, Kind::Tower5][r.below(3)] } else { [Kind::Tower1, Kind::Tower2, Kind::Tower4, Kind::Tower2][r.below(4)] };
                let n = NEON[r.below(5)];
                let mut put = |kind, p, yaw, scale, tint, glow| far.props.push(Prop { kind, p, yaw, scale, tint, glow });
                if r.f() < 0.84 { let (p, yaw, k, glow) = (Vec3::new(x + r.range(-9.0, 9.0), 2.2, side * (z + r.range(-7.0, 7.0))), 1.5708 * r.below(4) as f32, r.range(0.75, 1.15), r.range(0.7, 1.3)); put(kind, p, yaw, k, [n[0], n[1], n[2], 255], glow); }
                z += 46.0;
            }
            x += 62.0; row += 1;
        }
    }
    for (kind, x, z, yaw, k) in [(Kind::Ship, 420.0, 96.0, 1.9, 1.0), (Kind::Ship, 700.0, 20.0, 1.2, 1.0), (Kind::Sailboat, 170.0, -26.0, 0.6, 1.2), (Kind::Sailboat, 230.0, 60.0, 2.2, 1.1), (Kind::Sailboat, 300.0, -48.0, 1.1, 1.2), (Kind::Crane, 300.0, 214.0, 0.3, 1.0), (Kind::Crane, 300.0, 268.0, 0.3, 1.0)] {
        far.props.push(Prop { kind, p: Vec3::new(x, if kind == Kind::Crane { 2.2 } else { 0.0 }, z), yaw, scale: k, tint: [255; 4], glow: 1.0 });
    }
    w.far.insert((0, 0), (far, 0.0));
    w.added.push(Key::Far(0, 0));
    w
}
