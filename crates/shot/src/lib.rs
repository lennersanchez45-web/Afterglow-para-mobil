//! Shared by the capture tools.
pub mod ace;
pub use afterglow_render::film as cam;

/// Writes 16-bit stereo sound.
pub fn wav(path: &str, sr: u32, d: &[[f32; 2]]) {
    let n = d.len() as u32 * 4; let mut o = Vec::with_capacity(n as usize + 44);
    o.extend(b"RIFF"); o.extend((36 + n).to_le_bytes()); o.extend(b"WAVEfmt "); o.extend(16u32.to_le_bytes()); o.extend(1u16.to_le_bytes()); o.extend(2u16.to_le_bytes()); o.extend(sr.to_le_bytes()); o.extend((sr * 4).to_le_bytes()); o.extend(4u16.to_le_bytes()); o.extend(16u16.to_le_bytes()); o.extend(b"data"); o.extend(n.to_le_bytes());
    for s in d { for x in s { o.extend(((x.clamp(-1.0, 1.0) * 32767.0) as i16).to_le_bytes()); } }
    std::fs::write(path, o).unwrap();
}
