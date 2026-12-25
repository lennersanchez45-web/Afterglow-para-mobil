//! bores [seeds] [metres]: which roads lead through a tunnel early on, and between which metres.
use afterglow_core::{track::Track, *};
fn main() {
    let arg = |i: usize, d: f32| std::env::args().nth(i).and_then(|x| x.parse().ok()).unwrap_or(d);
    for r in Region::ALL { for seed in 1..=arg(1, 40.0) as u64 {
        let g = Game::with(Mode::Journey(r), seed, meta::CARS[5].tuning, false); let mut t: Track = g.track; let mut s = 0.0; let mut on = None;
        while s < arg(2, 1200.0) { t.advance(s); let q = t.at(s); match (on, q.tunnel) { (None, true) => on = Some(s), (Some(a), false) => { println!("{r:?} seed {seed}: {a:.0} to {s:.0} m, {:?} to {:?}", t.at(a).region(), q.region()); break } _ => {} } s += 10.0; }
    } }
}
