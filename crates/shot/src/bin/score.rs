//! score <out.wav> <area 0..3> <seed> <bars> <bar=energy,...>: the game's own music alone, with how lively it is written out bar by bar.
//! In place of a number, `dusk` turns to the late-evening chords and `areaN` moves to another area's sound from that bar on.
use afterglow_audio::music::{Music, BPM};
fn main() {
    let a: Vec<String> = std::env::args().collect();
    let (area, seed, bars): (usize, u32, usize) = (a[2].parse().unwrap(), a[3].parse().unwrap(), a[4].parse().unwrap());
    let marks: Vec<(usize, String)> = a[5].split(',').filter_map(|x| { let (b, v) = x.split_once('=')?; Some((b.parse().ok()?, v.into())) }).collect();
    let sr = 48000.0; let bar = (240.0 / BPM * sr) as f64;
    let mut m = Music::new(sr); m.begin(seed, area); m.energy(0.0);
    let mut out = vec![]; let mut done = 0;
    let n = (bars as f64 * bar) as usize; let mut lv = vec![];
    for i in 0..n {
        // Bars are counted from 1; a mark is heard from its own bar line on.
        while done < marks.len() && i as f64 >= (marks[done].0 as f64 - 1.0) * bar - 2000.0 {
            let v = &marks[done].1; if v == "dusk" { m.dusk(true); } else if let Some(k) = v.strip_prefix("area") { m.area(k.parse().unwrap()); } else { m.energy(v.parse().unwrap()); } done += 1;
        }
        if i % bar as usize == 4000 { lv.push(m.level); }
        let (l, r) = m.next(0.0); out.push([l, r]);
    }
    let peak = out.iter().flatten().fold(0.0f32, |a, b| a.max(b.abs())); for x in &mut out { x[0] *= 0.89 / peak; x[1] *= 0.89 / peak; }
    println!("levels by bar {lv:?}, peak {peak:.2}");
    afterglow_shot::wav(&a[1], sr as u32, &out);
}
