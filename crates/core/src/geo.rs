//! Engine-neutral mesh building blocks shared by world generation and renderers.
use bytemuck::{Pod, Zeroable};
use glam::{Vec2, Vec3};

#[repr(C)]
#[derive(Clone, Copy, Pod, Zeroable, Debug, Default)]
pub struct Vertex {
    pub p: [f32; 3],
    /// Normal, plus ambient occlusion in w.
    pub n: [i8; 4],
    /// Square-root encoded linear colour.
    pub c: [u8; 4],
    /// Roughness, metalness, emissive, material id.
    pub m: [u8; 4],
    pub uv: [f32; 2],
}
/// Material ids understood by the shaders.
pub mod mat {
    pub const STD: u8 = 0;
    pub const ASPHALT: u8 = 1;
    pub const TERRAIN: u8 = 2;
    pub const WATER: u8 = 6;
    pub const CONCRETE: u8 = 7;
    pub const ROCK: u8 = 8;
    pub const NEON: u8 = 10;
    pub const LIT: u8 = 15;
    pub const TILE: u8 = 18;
    /// Polished concrete floor of the garage, with painted bays.
    pub const POLISHED: u8 = 24;
    /// Card that turns to face the camera; takes over from tree meshes in the distance.
    pub const FAR_TREE: u8 = 19;
    /// Upright grass card, direction in the normal.
    pub const TUFT: u8 = 20;
}
pub fn vert(p: Vec3, n: Vec3, ao: f32, c: Vec3, m: [f32; 3], id: u8, uv: Vec2) -> Vertex {
    let b = |x: f32| (x.clamp(0.0, 1.0) * 255.0 + 0.5) as u8;
    let s = |x: f32| (x.clamp(-1.0, 1.0) * 127.0).round() as i8;
    Vertex { p: p.into(), n: [s(n.x), s(n.y), s(n.z), s(ao)], c: [b(c.x.max(0.0).sqrt()), b(c.y.max(0.0).sqrt()), b(c.z.max(0.0).sqrt()), 255], m: [b(m[0]), b(m[1]), b(m[2]), id], uv: uv.into() }
}
#[derive(Clone, Default, Debug)]
pub struct Mesh {
    pub v: Vec<Vertex>,
    pub i: Vec<u32>,
}
