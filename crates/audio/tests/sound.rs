use afterglow_audio::*;
const SR: f32 = 48000.0;
fn play(a: &mut Audio, secs: f32) -> Vec<f32> { let (mut l, mut r) = ([0.0; BLOCK], [0.0; BLOCK]); let mut o = vec![]; while (o.len() as f32) < secs * SR { a.render(&mut l, &mut r); for (x, y) in l.iter().zip(&r) { assert!(x.is_finite() && y.is_finite()); assert!(x.abs() <= 0.8901 && y.abs() <= 0.8901, "past the limit: {x} {y}"); o.push((x + y) * 0.5); } } o }
fn rms(v: &[f32]) -> f32 { (v.iter().map(|x| x * x).sum::<f32>() / v.len() as f32).sqrt() }

/// The engine's note has to be the one its cylinders make at that speed.
#[test]
fn engines_sing_at_the_right_pitch() {
    let red = car::RED;
    for (v, red) in red.iter().enumerate() { for rev in [0.45f32, 0.7, 0.95] {
        let mut a = Audio::new(SR); a.vol = [0.0, 1.0, 1.0]; a.state = State { rpm: rev, throttle: 1.0, voice: v as f32, region: 2.0, ..State::default() }; play(&mut a, 1.0); let x = play(&mut a, 0.5);
        let cycle = SR * 120.0 / (red * car::pitch(rev)); // samples per four-stroke cycle
        let at = |lag: f32| { let n = lag as usize; let f = lag - n as f32; (0..12000).map(|i| x[i] * (x[i + n] * (1.0 - f) + x[i + n + 1] * f)).sum::<f32>() / (0..12000).map(|i| x[i] * x[i]).sum::<f32>() };
        let (on, off) = (at(cycle), at(cycle * 1.06)); assert!(on > 0.5 && on > off + 0.1, "engine {v} at {rev}: {on:.2} on the note, {off:.2} beside it");
    } }
}
/// Whatever the game throws at it, in every place, at every volume: no overload, no nonsense numbers.
#[test]
fn survives_everything_at_once() {
    let mut a = Audio::new(SR); for k in 0..60 { let f = |i: usize| ((k * 7 + i * 13) % 17) as f32 / 16.0; let s: Vec<f32> = (0..FIELDS).map(|i| f(i) * [2.0, 70.0, 1.05, 6.0, 1.0, 1.2, 1.0, 30.0, 8.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 3.0, 60.0, 50.0, 1.0, 1.0, 1.0, 1.0, 5.0, 0.0, 1.0][i]).collect(); a.state = State::from(&s); for e in 0..40 { if (e + k) % 5 == 0 { a.event(e as u32, f(e), f(e + 3) * 8.0); } } if k % 13 == 0 { a.begin(k as u32, k % 4); } play(&mut a, 0.15); }
}
/// The tune, chords and bass stay in the key of the run.
#[test]
fn plays_in_key() {
    for area in 0..4 { for seed in [1, 9] {
        let mut a = Audio::new(SR); a.begin(seed, area); let key = a.music.key; a.music.log = Some(vec![]); a.state = State { mode: 1.0, energy: 1.0, region: area as f32, ..State::default() };
        for i in 0..8 { a.event(4, i as f32, 0.0); a.event(8, 3.0, 0.0); a.event(12, 100.0, 4.0); play(&mut a, 3.0); }
        let log = a.music.log.take().unwrap(); assert!(log.len() > 300, "only {} notes", log.len()); for k in 0..6 { assert!(log.iter().any(|x| x.0 == k), "area {area}: instrument {k} never played"); }
        let outside = log.iter().filter(|(_, n)| ![0, 2, 4, 5, 7, 9, 11].contains(&((*n as i32 - key).rem_euclid(12)))).count() as f32 / log.len() as f32; assert!(outside < 0.10, "area {area}: {:.0}% of notes outside the key", outside * 100.0);
        for (i, n) in &log { let (lo, hi) = [(28, 100), (55, 112), (55, 112), (50, 110), (58, 96), (28, 52)][*i as usize]; assert!((lo..=hi).contains(&(*n as i32)), "instrument {i} plays {n}"); }
    } }
}
/// More driving means more music, and at the right tempo.
#[test]
fn grows_with_the_driving() {
    let mut was = 0.0; for e in [0.25, 0.5, 0.7, 1.0] { let mut a = Audio::new(SR); a.vol = [1.0, 0.0, 1.0]; a.begin(4, 0); a.state = State { mode: 1.0, energy: e, ..State::default() }; play(&mut a, 11.0); let x = rms(&play(&mut a, 11.1)); assert!(x > was * 1.08, "energy {e}: {x} after {was}"); was = x; assert!((15..=17).contains(&a.music.bar), "bar {}", a.music.bar); }
}
#[test]
fn volumes_mute() {
    let mut a = Audio::new(SR); a.state = State { mode: 1.0, rpm: 0.9, throttle: 1.0, slide: 14.0, speed: 30.0, energy: 1.0, ..State::default() }; play(&mut a, 1.0); assert!(rms(&play(&mut a, 0.5)) > 0.03); a.vol[2] = 0.0; play(&mut a, 1.0); assert!(rms(&play(&mut a, 0.3)) < 1e-4);
}
/// The run ends: the music slows to a stop, then the menu's calm version takes over.
#[test]
fn winds_down_at_the_end() {
    let mut a = Audio::new(SR); a.vol = [1.0, 0.0, 1.0]; a.begin(2, 1); a.state = State { mode: 1.0, energy: 1.0, ..State::default() }; play(&mut a, 8.0); let loud = rms(&play(&mut a, 1.0)); a.event(16, 0.0, 0.0); a.state.mode = 2.0; play(&mut a, 1.9); a.state.mode = 0.0; play(&mut a, 6.0); let calm = rms(&play(&mut a, 2.0)); assert!(calm < loud * 0.7 && calm > loud * 0.05, "{loud} then {calm}");
}
