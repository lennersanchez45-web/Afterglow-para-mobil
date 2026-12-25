//! sound <out.wav> [region] [seconds] [seed] [car]: plays a run with the autopilot and writes only what it sounds like.
//! SOLO=music|car|world keeps one part, LEVEL=0..1 holds the energy, WEATHER as in `shot`.
use afterglow_audio::*;
use afterglow_shot::wav;
use afterglow_core::meta::CARS;
use afterglow_core::*;

/// Loudness in ten octaves, dB, so parts can be weighed against each other without ears.
fn bands(d: &[[f32; 2]], sr: f32) -> String {
    let mut o = String::new(); let mut f = 31.25; while f < 17000.0 { let mut s = [dsp::Svf::new(f, 1.0, sr); 2]; let mut e = 0.0f64; for x in d { let m = (x[0] + x[1]) * 0.5; let y = s[0].bp(m); let y = s[1].bp(y); e += (y * y) as f64; } o += &format!("{:.0}:{:.0} ", f, 10.0 * (e / d.len() as f64).max(1e-12).log10()); f *= 2.0; } o
}
fn main() {
    let a: Vec<String> = std::env::args().collect(); let arg = |i: usize, d: &str| a.get(i).cloned().unwrap_or(d.into()); let env = |k: &str| std::env::var(k).ok();
    let region = match arg(2, "coast").as_str() { "pass" => Region::Pass, "city" => Region::City, "bridge" => Region::Bridge, _ => Region::Coast };
    let secs: f32 = arg(3, "30").parse().unwrap(); let seed: u64 = arg(4, "1").parse().unwrap(); let car: usize = arg(5, "0").parse().unwrap(); let sr = 48000.0;
    let mut g = Game::with(Mode::Journey(region), seed, CARS[car].tuning, false);
    if let Some(w) = env("WEATHER") { g.climate.set(match w.as_str() { "rain" => Front::Rain, "storm" => Front::Storm, "mist" => Front::Mist, _ => Front::Clear }, 1e9); g.climate.settle(); }
    let t = std::time::Instant::now(); let mut s = Audio::new(sr); println!("ready in {:.0} ms", t.elapsed().as_secs_f32() * 1000.0); s.begin(seed as u32, region as usize);
    match env("SOLO").as_deref() { Some("music") => s.vol = [1.0, 0.0, 1.0], Some("fx") => s.vol = [0.0, 1.0, 1.0], _ => {} }
    // FIX=2=0.8,4=0:1 holds fields of the state at a value, or moves them from one to another
    if let Ok(f) = std::env::var("FIX") {
        let set: Vec<(usize, f32, f32)> = f.split(',').filter_map(|x| { let (i, v) = x.split_once('=')?; let (a, b) = v.split_once(':').unwrap_or((v, v)); Some((i.parse().ok()?, a.parse().ok()?, b.parse().ok()?)) }).collect();
        let mut base = [0.0; FIELDS]; base[2] = 0.14; base[3] = 1.0; base[17] = 999.0; base[22] = 1.0; base[23] = CARS[car].tuning.voice as u8 as f32; base[16] = region as u8 as f32;
        let (mut l, mut r) = ([0.0; BLOCK], [0.0; BLOCK]); let mut out = vec![]; s.vol = if env("SOLO").as_deref() == Some("music") { [1.0, 0.0, 1.0] } else { [0.0, 1.0, 1.0] };
        let hits: Vec<(f32, u32, f32)> = env("HIT").map(|h| h.split(',').filter_map(|x| { let v: Vec<f32> = x.split(':').filter_map(|y| y.parse().ok()).collect(); Some((*v.first()?, *v.get(1)? as u32, *v.get(2)?)) }).collect()).unwrap_or_default(); let mut done = 0;
        while (out.len() as f32) < secs * sr { let k = out.len() as f32 / sr; let mut a = base; for (i, x, y) in &set { a[*i] = x + (y - x) * k / secs; } s.state = State::from(&a); while done < hits.len() && hits[done].0 <= k { s.event(hits[done].1, hits[done].2, 0.0); done += 1; } s.render(&mut l, &mut r); out.extend(l.iter().zip(&r).map(|(a, b)| [*a, *b])); }
        let cut = &out[(sr * 0.3) as usize..]; let rms = (cut.iter().map(|x| (x[0] * x[0] + x[1] * x[1]) as f64 * 0.5).sum::<f64>() / cut.len() as f64).sqrt(); println!("{:14} rms {:.1} dB peak {:.2}  {}", env("NAME").unwrap_or_default(), 20.0 * rms.log10(), cut.iter().flatten().fold(0.0f32, |a, b| a.max(b.abs())), bands(cut, sr)); wav(&arg(1, "sound.wav"), sr as u32, &out); return;
    }
    if let Some(i) = env("PART").and_then(|x| x.parse::<usize>().ok()) { s.music.trim = [0.0; 8]; s.music.trim[i] = 1.0; }
    let hold: Option<f32> = env("LEVEL").and_then(|x| x.parse().ok()); let menu = env("MENU").is_some(); let log = env("EVENTS").is_some();
    let mut out: Vec<[f32; 2]> = vec![]; let (mut l, mut r) = ([0.0; BLOCK], [0.0; BLOCK]); let mut spent = 0.0; let mut worst = 0.0f32;
    for i in 0..(secs * 60.0) as usize {
        let mut inp = g.bot(); if env("NITRO").is_some() { let t = i as f32 / 60.0 % 8.0; inp.nitro = t > 4.0 && t < 6.5; if t < 0.1 { g.car.nitro = 1.0; } }
        g.update(1.0 / 60.0, inp); for e in std::mem::take(&mut g.events) { let c = cue::code(&e); if log && !matches!(e, Event::Scrape(_)) { println!("{:.2} {e:?}", i as f32 / 60.0); } s.event(c[0] as u32, c[1], c[2]); }
        let mut st = State::from(&cue::sound(&g, 1.0, !menu as u8)); if let Some(h) = hold { st.energy = h; } if env("DUSK").is_some() { s.music.dusk(true); } s.state = st; if log && i % 15 == 0 { println!("   t{:.2} rpm {:.2} gear {} thr {:.2} kmh {:.0} drift {} slide {:.1} heat {:.2} front {:.1} slip {:.2} e {:.2}", i as f32 / 60.0, st.rpm, st.gear, st.throttle, st.speed * 3.6, st.sliding, st.slide, st.heat, st.front_slide, st.slip, st.energy); }
        while out.len() < ((i + 1) as f32 / 60.0 * sr) as usize { let t = std::time::Instant::now(); s.render(&mut l, &mut r); let e = t.elapsed().as_secs_f32(); spent += e; worst = worst.max(e); out.extend(l.iter().zip(&r).map(|(a, b)| [*a, *b])); }
    }
    let peak = out.iter().flatten().fold(0.0f32, |a, b| a.max(b.abs())); let bad = out.iter().flatten().any(|x| !x.is_finite());
    println!("{:.1} s, peak {peak:.3}, bad {bad}, {:.2}% of one core, slowest block {:.0} us of {:.0}, level {} key {} mult {:.1}", secs, spent / secs * 100.0, worst * 1e6, BLOCK as f32 / sr * 1e6, s.music.level, s.music.key, g.mult);
    println!("{}", bands(&out[(sr * 8.0) as usize % out.len()..], sr));
    wav(&arg(1, "sound.wav"), sr as u32, &out);
}
