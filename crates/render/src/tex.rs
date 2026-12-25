//! Scanned materials: decodes assets/tex.agt (see tools/blender/textures.py) into mip-mapped texture arrays.
use crate::gpu::*;
use wgpu::*;
use zune_jpeg::JpegDecoder;

struct Layer<'a> { kind: u32, size: usize, jpg: [&'a [u8]; 3] }
fn parse(b: &[u8]) -> Vec<Layer<'_>> {
    assert_eq!(&b[..4], b"AGT1", "texture pack version");
    let u = |o: usize| u32::from_le_bytes(b[o..o + 4].try_into().unwrap()) as usize;
    let n = u(4);
    let mut at = 8 + n * 20;
    (0..n).map(|i| {
        let h = 8 + i * 20;
        let jpg = [0, 1, 2].map(|k| { let l = u(h + 8 + k * 4); at += l; &b[at - l..at] });
        Layer { kind: u(h) as u32, size: u(h + 4), jpg }
    }).collect()
}
fn jpeg(b: &[u8]) -> Vec<u8> {
    let o = zune_jpeg::zune_core::options::DecoderOptions::default().jpeg_set_out_colorspace(zune_jpeg::zune_core::colorspace::ColorSpace::RGB);
    JpegDecoder::new_with_options(zune_jpeg::zune_core::bytestream::ZCursor::new(b), o).decode().expect("jpeg")
}
fn half(s: &[u8], w: usize) -> Vec<u8> {
    let h = w / 2;
    let mut o = vec![0u8; h * h * 4];
    for y in 0..h {
        let (a, b) = (&s[y * 2 * w * 4..(y * 2 + 1) * w * 4], &s[(y * 2 + 1) * w * 4..(y * 2 + 2) * w * 4]);
        for x in 0..h { for c in 0..4 {
            let i = x * 8 + c;
            o[(y * h + x) * 4 + c] = ((a[i] as u32 + a[i + 4] as u32 + b[i] as u32 + b[i + 4] as u32 + 2) / 4) as u8;
        } }
    }
    o
}
fn cover(s: &[u8], k: f32) -> f32 { s.chunks_exact(4).filter(|p| p[3] as f32 * k > 127.5).count() as f32 / (s.len() / 4) as f32 }

pub struct Materials { pub alb: Tex, pub nrm: Tex, pub fol: Tex, pub fol_n: Tex, /// Signs, posters, shop interiors, screens.
    pub city: Tex }
/// `drop` skips that many of the finest mips, for devices short on memory.
pub fn load(d: &Device, q: &Queue, pack: &[u8], drop: usize) -> Materials {
    let layers = parse(pack);
    let make = |kind: u32, label: &str| {
        let l: Vec<&Layer> = layers.iter().filter(|l| l.kind == kind).collect();
        let size = l[0].size >> drop;
        let mips = size.ilog2() - 1;
        let mk = |n: &str| tex(d, &format!("{label} {n}"), size as u32, size as u32, l.len() as u32, mips, TextureDimension::D2, TextureViewDimension::D2Array, TextureFormat::Rgba8Unorm, TextureUsages::TEXTURE_BINDING | TextureUsages::COPY_DST);
        let (a, b) = (mk("albedo"), mk("normal"));
        for (i, l) in l.iter().enumerate() {
            let n = l.size;
            let (c, m) = (jpeg(l.jpg[0]), jpeg(l.jpg[1]));
            let h = if kind == 0 { jpeg(l.jpg[2]) } else { vec![] };
            let px = |f: &dyn Fn(usize) -> [u8; 4]| -> Vec<u8> { (0..n * n).flat_map(f).collect() };
            // Surface: colour + height, normal + roughness + occlusion. Foliage: colour + cut-out, normal.
            let (mut x, mut y) = if kind == 0 {
                (px(&|p| [c[p * 3], c[p * 3 + 1], c[p * 3 + 2], h[p * 3]]), px(&|p| [m[p * 3], m[p * 3 + 1], m[p * 3 + 2], h[p * 3 + 1]]))
            } else {
                (px(&|p| [c[p * 3], c[p * 3 + 1], c[p * 3 + 2], m[p * 3 + 2]]), px(&|p| [m[p * 3], m[p * 3 + 1], 255, 255]))
            };
            let want = if kind == 1 { cover(&x, 1.0) } else { 0.0 };
            let mut w = n;
            for mip in 0..mips as usize + drop {
                if mip >= drop {
                    // Averaging thins leaves out; scale the cut-out so every mip keeps the same coverage.
                    let mut up = None;
                    if kind == 1 && mip > 0 {
                        let (mut lo, mut hi) = (0.5f32, 6.0f32);
                        for _ in 0..9 { let k = (lo + hi) * 0.5; if cover(&x, k) < want { lo = k; } else { hi = k; } }
                        up = Some(x.chunks_exact(4).flat_map(|p| [p[0], p[1], p[2], (p[3] as f32 * hi).min(255.0) as u8]).collect::<Vec<u8>>());
                    }
                    for (t, v) in [(&a.t, up.as_ref().unwrap_or(&x)), (&b.t, &y)] {
                        q.write_texture(TexelCopyTextureInfo { texture: t, mip_level: (mip - drop) as u32, origin: Origin3d { x: 0, y: 0, z: i as u32 }, aspect: TextureAspect::All }, v, TexelCopyBufferLayout { offset: 0, bytes_per_row: Some(w as u32 * 4), rows_per_image: None }, Extent3d { width: w as u32, height: w as u32, depth_or_array_layers: 1 });
                    }
                }
                x = half(&x, w); y = half(&y, w);
                w /= 2;
            }
        }
        (a, b)
    };
    let ((alb, nrm), (fol, fol_n)) = (make(0, "surface"), make(1, "foliage"));
    let pages: Vec<&Layer> = layers.iter().filter(|l| l.kind == 2).collect();
    let size = pages[0].size >> drop;
    let mips = size.ilog2() - 2;
    let city = tex(d, "city pages", size as u32, size as u32, pages.len() as u32, mips, TextureDimension::D2, TextureViewDimension::D2Array, TextureFormat::Rgba8Unorm, TextureUsages::TEXTURE_BINDING | TextureUsages::COPY_DST);
    for (i, l) in pages.iter().enumerate() {
        let mut x: Vec<u8> = jpeg(l.jpg[0]).chunks_exact(3).flat_map(|p| [p[0], p[1], p[2], 255]).collect();
        let mut w = l.size;
        for mip in 0..mips as usize + drop {
            if mip >= drop { q.write_texture(TexelCopyTextureInfo { texture: &city.t, mip_level: (mip - drop) as u32, origin: Origin3d { x: 0, y: 0, z: i as u32 }, aspect: TextureAspect::All }, &x, TexelCopyBufferLayout { offset: 0, bytes_per_row: Some(w as u32 * 4), rows_per_image: None }, Extent3d { width: w as u32, height: w as u32, depth_or_array_layers: 1 }); }
            x = half(&x, w);
            w /= 2;
        }
    }
    Materials { alb, nrm, fol, fol_n, city }
}
