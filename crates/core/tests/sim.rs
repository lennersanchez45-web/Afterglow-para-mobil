use afterglow_core::*;
use afterglow_core::car::Tuning;
use afterglow_core::meta::*;

fn run(mode: Mode, seed: u64, secs: f32, f: impl Fn(&Game) -> Input) -> Game {
    let mut g = Game::with(mode, seed, Tuning::default(), seed == 0);
    while g.time < secs && g.phase != Phase::Over { let i = f(&g); g.update(1.0 / 60.0, i); if g.phase != Phase::Over { g.events.clear(); } }
    g
}

#[test]
fn road_never_turns_back_and_is_smooth() {
    for seed in 0..12 {
        let mut t = Track::new(seed, Region::Coast, false);
        let mut s = 0.0;
        while s < 15000.0 {
            t.advance(s);
            for w in t.samples.make_contiguous().windows(2) {
                assert!(w[1].h.abs() < 1.35, "heading {}", w[1].h);
                assert!(w[1].p.x > w[0].p.x, "road must keep progressing");
                assert!((w[1].k - w[0].k).abs() < 0.012, "curvature jump");
                assert!(w[1].p.y > 2.2 && (w[1].p.y - w[0].p.y).abs() < 0.2);
            }
            s += 700.0;
        }
    }
}
#[test]
fn deterministic() {
    let a = run(Mode::Daily(5), 1, 40.0, |g| g.bot());
    let b = run(Mode::Daily(5), 99, 40.0, |g| g.bot());
    assert_eq!(a.score, b.score);
    assert_eq!(a.car.pos, b.car.pos);
}
fn route(seed: u64) -> String {
    let g = Game::with(Mode::Journey(Region::Coast), seed, Tuning::default(), seed == 0);
    let mut t = g.track;
    let mut out: Vec<String> = vec![];
    let mut s = 0.0;
    while s < 9000.0 { t.advance(s); let z = t.zone(s); let n = format!("{:?}/{:?}{}", z.region, z.weather, if z.tunnel.is_some() { "+tunnel" } else { "" }); if out.last() != Some(&n) { out.push(n); } s += 50.0; }
    out.join(" > ")
}
#[test]
fn runs_differ() {
    let r: std::collections::HashSet<String> = (1..13).map(route).collect();
    assert!(r.len() >= 11, "only {} distinct routes in 12 runs", r.len());
}
#[test]
fn balance() {
    let (mut t_bot, mut t_idle) = (0.0, 0.0);
    for seed in 0..8 {
        let g = run(Mode::Journey(Region::Coast), seed, 600.0, |g| g.bot());
        println!("bot  seed {seed}: {:.0}s {:.0}m score {:.0} chain {:.0} x{:.1} drift {:.0}m clips {} sw {} near {} crash {} streak {} glow {:.0}s thread {} knock {} save {} regions {} tandem {:.0}s rivals {} {:?}/{:?} route {}", g.time, g.stats.distance, g.score, g.stats.best_chain, g.stats.best_mult, g.stats.drift_metres, g.stats.clips, g.stats.switches, g.stats.near, g.stats.crashes, g.stats.best_streak, g.stats.afterglow_time, g.stats.threaded, g.stats.knocked, g.stats.saves, g.stats.regions, g.stats.tandem, g.stats.rivals, g.mood, g.twist, route(seed));
        t_bot += g.time / 8.0;
        let i = run(Mode::Journey(Region::Coast), seed, 600.0, |_| Input::default());
        t_idle += i.time / 8.0;
    }
    println!("bot {t_bot:.0}s idle {t_idle:.0}s");
    for r in Region::ALL { let g = run(Mode::Stage(r), 0, 600.0, |g| g.bot()); println!("stage {r:?}: {:.0}s {:.0}m score {:.0} medal {}", g.time, g.stats.distance, g.score, g.medal); }
    // Someone still learning: holds the gas, steers along the road, hardly ever slides and hits things now and then.
    let mut short = f32::MAX;
    for seed in 0..8 {
        let g = run(Mode::Journey(Region::Coast), seed, 600.0, |g| Input { gas: 1.0, steer: g.bot().steer, ..Default::default() });
        println!("learner seed {seed}: {:.0}s {:.0}m, {} crashes, light lost {:.2?}: {:?}", g.time, g.stats.distance, g.stats.crashes, g.stats.lost, g.verdict());
        short = short.min(g.time);
    }
    assert!(short > 32.0, "a learner's run ended after {short:.0} s");
    assert!(t_idle < 60.0, "doing nothing must still end the run");
    assert!(t_bot > 75.0, "a decent driver should get a real run");
}
#[test]
fn profile_round_trip() {
    let mut p = Profile::default();
    let g = run(Mode::Journey(Region::Coast), 3, 600.0, |g| g.bot());
    let r = p.finish(&g);
    assert!(r.best && r.embers > 0);
    p.reach(Region::City);
    assert_eq!(p.save(), Profile::load(&p.save()).save());
    assert_eq!(Profile::load("garbage\n=\nbest=abc").best, 0);
}

fn wide_road() -> Track {
    let mut t = Track::new(1, Region::Bridge, true);
    // A dead straight, very wide road isolates the car from path assistance.
    for q in t.samples.iter_mut() { q.p = glam::Vec3::new(q.s, 20.0, 0.0); q.h = 0.0; q.k = 0.0; q.hw = 400.0; }
    t
}
fn at_speed(t: &Track, tuning: afterglow_core::car::Tuning) -> Car {
    let mut c = Car::new(t, 0.0);
    c.tuning = tuning;
    c.tuning.assist = tuning.assist;
    for _ in 0..240 { c.step(1.0 / 120.0, Input { gas: 1.0, ..Default::default() }, t, 33.0); }
    c
}
/// Presses arrow keys the way a person does: sees the car a fifth of a second late, and has only left, right and nothing.
struct Keys { seen: std::collections::VecDeque<(f32, f32)>, key: f32, next: f32, t: f32 }
impl Keys {
    fn new() -> Self { Keys { seen: Default::default(), key: 0.0, next: 0.0, t: 0.0 } }
    fn press(&mut self, slip: f32, want: f32, dt: f32) -> f32 {
        self.t += dt;
        self.seen.push_back((slip, want));
        while self.seen.len() as f32 * dt > 0.20 { self.seen.pop_front(); }
        if self.t >= self.next {
            let (old, w) = self.seen[0];
            let (new, _) = self.seen[(0.07 / dt) as usize % self.seen.len()];
            let rate = (new - old) / 0.07;
            let e = w - (old + rate * 0.22);
            self.key = if e > 0.10 { 1.0 } else if e < -0.10 { -1.0 } else { 0.0 };
            self.next = self.t + 0.08;
        }
        self.key
    }
}
/// The pedals do what pedals do, and the wheel turns the car.
#[test]
fn pedals_and_wheel() {
    use afterglow_core::meta::CARS;
    let t = wide_road();
    let dt = 1.0 / 120.0;
    for spec in &CARS {
        let mut c = at_speed(&t, spec.tuning);
        let v0 = c.speed;
        for _ in 0..240 { c.step(dt, Input::default(), &t, 33.0); }
        let coast = v0 - c.speed;
        let mut c = at_speed(&t, spec.tuning);
        let mut stop = 0.0;
        while c.speed > 0.05 && stop < 9.0 { c.step(dt, Input { brake: 1.0, ..Default::default() }, &t, 33.0); stop += dt; }
        for _ in 0..240 { c.step(dt, Input::default(), &t, 33.0); }
        assert!(c.speed < 0.01 && c.slide < 0.1, "{}: stays stopped", spec.name);
        let mut go = 0.0;
        while c.speed < 27.8 && go < 20.0 { c.step(dt, Input { gas: 1.0, ..Default::default() }, &t, 33.0); go += dt; }
        // A hard turn at full pace: how far round after half a second and a second, and does it hold on.
        let mut c = at_speed(&t, spec.tuning);
        let (h0, mut turned, mut slip) = (c.vdir, [0.0f32; 2], 0.0f32);
        for i in 0..120 { c.step(dt, Input { steer: 1.0, gas: 1.0, ..Default::default() }, &t, 33.0); if i == 59 { turned[0] = c.vdir - h0; } slip = slip.max(c.slip.abs()); }
        turned[1] = c.vdir - h0;
        let tap = { let mut c = at_speed(&t, spec.tuning); for i in 0..120 { c.step(dt, Input { steer: if i < 10 { 1.0 } else { 0.0 }, gas: 1.0, ..Default::default() }, &t, 33.0); } (c.vdir).to_degrees() };
        println!("{:10} coasting 2 s loses {coast:.1} m/s, stops in {stop:.1} s, 0-100 km/h {go:.1} s | full lock turns {:.0} deg in .5 s, {:.0} in 1 s (slip {slip:.2}), a tap {tap:.1} deg", spec.name, turned[0].to_degrees(), turned[1].to_degrees());
        assert!((3.0..9.0).contains(&coast) && (1.4..3.2).contains(&stop) && (2.0..6.5).contains(&go));
        assert!(turned[0] > 0.17 && turned[1] > 0.45 && !c.drifting, "{}: the arrows must turn the car", spec.name);
    }
}
/// A tap of the arrow in a slide is a small correction, a longer press a bigger one, in proportion.
#[test]
fn corrections_are_fine() {
    use afterglow_core::meta::CARS;
    let t = wide_road();
    let dt = 1.0 / 120.0;
    for spec in &CARS {
        let go = |press: f32| {
            let mut c = at_speed(&t, spec.tuning);
            for i in 0..78 { let time = i as f32 * dt; c.step(dt, Input { steer: if time < 0.25 { 1.0 } else { 0.0 }, kick: time < 0.05, gas: 1.0, ..Default::default() }, &t, 33.0); }
            for i in 0..60 { c.step(dt, Input { steer: if (i as f32 * dt) < press { -1.0 } else { 0.0 }, gas: 1.0, ..Default::default() }, &t, 33.0); }
            c.slip.to_degrees()
        };
        let base = go(0.0);
        let d: Vec<f32> = [0.05, 0.10, 0.20, 0.35].iter().map(|p| base - go(*p)).collect();
        println!("{:10} pressing for .05 .10 .20 .35 s takes off {:.1} {:.1} {:.1} {:.1} degrees", spec.name, d[0], d[1], d[2], d[3]);
        assert!(d[0] > 0.3 && d[0] < 4.0 && d[1] < 9.0 && d[1] > d[0] && d[2] > d[1] * 1.6 && d[3] > d[2] * 1.4, "{}: corrections must scale", spec.name);
    }
}
/// A tap starts a slide and nothing more. What happens next is up to the wheel.
#[test]
fn a_drift_is_a_balance() {
    use afterglow_core::meta::CARS;
    let t = wide_road();
    let dt = 1.0 / 120.0;
    for spec in &CARS {
        // steer(time since the tap, slip) -> wheel
        let go = |f: &dyn Fn(f32, f32) -> f32| {
            let mut c = at_speed(&t, spec.tuning);
            let (mut log, mut spun, mut grip, mut jerk, mut last) = (vec![], None, None, 0.0f32, 0.0f32);
            for i in 0..480 {
                let time = i as f32 * dt;
                c.step(dt, Input { steer: f(time, c.slip), kick: time < 0.05, gas: 1.0, ..Default::default() }, &t, 33.0);
                if c.spun_out && spun.is_none() { spun = Some(time); }
                if time > 0.3 && !c.drifting && !c.spun && grip.is_none() { grip = Some(time); }
                if !c.spun { jerk = jerk.max((c.yaw_rate - last).abs() / dt); }
                last = c.yaw_rate;
                log.push(c.slip);
            }
            (log, spun, grip, jerk)
        };
        let lets_go = go(&|t, _| if t < 0.25 { 1.0 } else { 0.0 });
        let forgets = go(&|_, _| 1.0);
        let overdoes = go(&|t, _| if t < 0.25 { 1.0 } else if t < 0.66 { -1.0 } else { 0.0 });
        let throws = go(&|t, _| if t < 0.45 { 1.0 } else { -1.0 });
        let keys = std::cell::RefCell::new(Keys::new());
        let holds = go(&|t, slip| if t < 0.2 { 1.0 } else { keys.borrow_mut().press(slip, 0.55, dt) });
        let at = |l: &Vec<f32>, s: f32| l[(s / dt) as usize];
        let held = &holds.0[(1.0 / dt) as usize..];
        let (lo, hi) = held.iter().fold((9.0f32, 0.0f32), |a, x| (a.0.min(*x), a.1.max(*x)));
        println!("{:10} tap: {:.0} deg at .3s, {:.0} at .6s | hands off: spin {:?} grip {:?} | wheel kept in: spin {:?} | counter: grip {:?} | thrown across: {:.0} deg at 1.4s spin {:?} | keys hold {:.0}..{:.0} deg, spin {:?} | jerk {:.0}", spec.name, at(&lets_go.0, 0.3).to_degrees(), at(&lets_go.0, 0.6).to_degrees(), lets_go.1, lets_go.2, forgets.1, overdoes.2, at(&throws.0, 1.4).to_degrees(), throws.1, lo.to_degrees(), hi.to_degrees(), holds.1, holds.3);
        assert!((0.24..0.70).contains(&at(&lets_go.0, 0.35)), "{}: a tap opens a moderate angle", spec.name);
        assert!(lets_go.1.or(lets_go.2).is_some_and(|x| (0.7..2.2).contains(&x)), "{}: left alone it is soon lost", spec.name);
        assert!(forgets.1.is_some_and(|x| (0.75..2.6).contains(&x)), "{}: never countering ends in a spin, with time to react first", spec.name);
        assert!(overdoes.2.is_some() && overdoes.1.is_none(), "{}: countering too much straightens it out", spec.name);
        assert!(at(&throws.0, 1.4) < -0.25, "{}: holding the counter throws it the other way", spec.name);
        assert!(holds.1.is_none() && holds.2.is_none() && lo > 0.12 && hi < 0.95, "{}: a person with arrow keys can hold it", spec.name);
    }
}
/// A brake kick does what a real one does: held on, it opens the slide further and scrubs off speed.
#[test]
fn brake_kick_behaves_like_one() {
    use afterglow_core::meta::CARS;
    let t = wide_road();
    let dt = 1.0 / 120.0;
    for spec in &CARS {
        let go = |hold: f32| {
            let mut c = at_speed(&t, spec.tuning);
            let (v0, mut at, mut spun) = (c.speed, [0.0f32; 2], None);
            let mut turned = [0.0f32; 2];
            for i in 0..600 {
                let time = i as f32 * dt;
                c.step(dt, Input { steer: if time < 0.3 { 0.6 } else { 0.0 }, kick: time < hold, gas: 1.0, ..Default::default() }, &t, 33.0);
                if c.spun_out { spun = Some(time); }
                // While it is held the rear wheels stand still and the fronts roll; let go and they spin up again.
                if hold > 0.45 && time > 0.32 && time < hold.min(0.6) && !c.spun { turned[0] = turned[0].max(c.spin); }
                if hold > 0.4 && hold < 1.0 && (time - hold - 0.40).abs() < 0.005 { turned[1] = if c.spun { 1.0 } else { c.spin / c.speed }; }
                if (time - 0.5).abs() < 0.005 { at = [c.slip, v0 - c.speed]; }
            }
            if hold > 0.4 && hold < 1.0 { assert!(turned[0] == 0.0 && turned[1] > 0.7, "{}: rear wheels lock and come back: {turned:?}", spec.name); }
            (at, spun, c)
        };
        let (tap, half, long) = (go(0.04), go(0.5), go(3.0));
        println!("{:10} tap: {:.0} deg, lost {:.1} m/s | held .5 s: {:.0} deg, lost {:.1} | held on: spins at {:?}, ends at {:.2} rad {:.0} m/s", spec.name, tap.0[0].to_degrees(), tap.0[1], half.0[0].to_degrees(), half.0[1], long.1, long.2.slip, long.2.speed);
        assert!(half.0[0] > tap.0[0] + 0.08 && half.0[1] > tap.0[1] + 1.2, "{}: holding goes wider and slower", spec.name);
        assert!(long.1.is_some_and(|x| x > 0.5) && !long.2.spun && long.2.slip.abs() < 0.12, "{}: far too long spins it, then it recovers", spec.name);
    }
}
/// Driving without counter-steering must not work: neither letting the car sort itself out, nor hammering the brake.
#[test]
fn lazy_driving_loses_the_drift() {
    use afterglow_core::meta::CARS;
    use afterglow_core::game::wanted;
    for spec in &CARS {
        // 0 counters like a person, 1 taps and steers in but never counters, 2 taps then lets go, 3 hammers the brake.
        let mut out = vec![];
        for who in 0..4 {
            let (mut time, mut slid, mut score, mut lost) = (0.0f32, 0.0f32, 0.0f32, 0u32);
            for seed in 0..8u64 {
                let mut g = Game::with(Mode::Journey(Region::ALL[seed as usize % 4]), seed, spec.tuning, false);
                let (mut keys, mut n, dt) = (Keys::new(), 0u32, 1.0 / 60.0);
                while g.phase == Phase::Run && g.time < 60.0 {
                    let c = &g.car;
                    let w = wanted(c, &g.track, 1.2, None);
                    n += 1;
                    let straight = { let b = g.bot(); if b.steer.abs() > 0.3 { b.steer.signum() } else { 0.0 } };
                    let inp = match (who, c.drifting, w) {
                        (0, true, _) => Input { steer: keys.press(c.slip, w.unwrap_or(0.0), dt), gas: 1.0, ..Default::default() },
                        (1, true, Some(w)) if w * c.slip > 0.0 && c.slip.abs() < w.abs() => Input { steer: w.signum(), gas: 1.0, ..Default::default() },
                        (1 | 2, true, _) => Input { gas: 1.0, ..Default::default() },
                        (3, true, _) => Input { kick: n % 12 < 4, gas: 1.0, ..Default::default() },
                        (_, false, Some(w)) => Input { steer: w.signum(), kick: n % 12 < 5, gas: 1.0, ..Default::default() },
                        _ => Input { steer: straight, gas: 1.0, ..Default::default() },
                    };
                    let was = g.car.drifting && !g.car.spun;
                    g.update(dt, inp);
                    if was && (!g.car.drifting || g.car.spun) { lost += 1; }
                    time += dt;
                    if g.car.drifting && !g.car.spun { slid += dt; }
                }
                score += g.score / 8.0;
            }
            out.push((score, slid / time, slid / lost.max(1) as f32, time / 8.0));
        }
        print!("{:10}", spec.name);
        for (n, o) in ["counters", "steers in only", "lets go", "hammers"].iter().zip(&out) { print!(" | {n}: score {:.0} sliding {:.0}% for {:.1} s at a time, run {:.0} s", o.0, o.1 * 100.0, o.2, o.3); }
        println!();
        for o in &out[1..] { assert!(o.0 < out[0].0 * 0.4 && o.2 < 2.2, "{}: lazy driving pays", spec.name); }
    }
}
/// The same person on real roads: every car must be good fun with three keys.
#[test]
fn a_person_can_play_it() {
    use afterglow_core::meta::CARS;
    use afterglow_core::game::wanted;
    for spec in &CARS {
        let (mut time, mut slid, mut spins, mut crashes, mut mult, mut score) = (0.0f32, 0.0f32, 0u32, 0u32, 0.0f32, 0.0f32);
        for seed in 0..6u64 {
            let mut g = Game::with(Mode::Journey(Region::ALL[seed as usize % 4]), seed, spec.tuning, false);
            let (mut keys, mut tap, dt) = (Keys::new(), 0.0f32, 1.0 / 60.0);
            while g.phase == Phase::Run && g.time < 90.0 {
                let c = &g.car;
                let w = wanted(c, &g.track, 1.2, g.clear_line());
                let inp = if c.drifting { tap = 0.0; Input { steer: keys.press(c.slip, w.unwrap_or(0.0), dt), gas: 1.0, ..Default::default() } }
                    else if let Some(w) = w { tap += dt; Input { steer: w.signum(), kick: tap > 0.1 && tap < 0.2, gas: 1.0, ..Default::default() } }
                    else { tap = 0.0; let b = g.bot(); Input { steer: if b.steer.abs() > 0.3 { b.steer.signum() } else { 0.0 }, gas: 1.0, ..Default::default() } };
                if tap > 0.6 { tap = 0.0; }
                g.update(dt, inp);
                for e in std::mem::take(&mut g.events) { match e { Event::Spin => spins += 1, Event::Crash(_) => crashes += 1, _ => {} } }
                time += dt;
                if g.car.drifting && !g.car.spun { slid += dt; }
            }
            mult = mult.max(g.stats.best_mult);
            score += g.score / 6.0;
        }
        println!("{:10} runs {:.0} s, sliding {:.0}%, per minute: {:.1} spins {:.1} crashes, best x{mult:.1}, score {score:.0}", spec.name, time / 6.0, 100.0 * slid / time, spins as f32 * 60.0 / time, crashes as f32 * 60.0 / time);
        assert!(slid / time > 0.35 && spins as f32 * 60.0 / time < 6.0, "{} is too hard to hold", spec.name);
    }
}

/// No two cars may feel the same.
#[test]
fn cars_feel_different() {
    use afterglow_core::meta::CARS;
    let t = wide_road();
    let dt = 1.0 / 120.0;
    let mut seen: Vec<[f32; 5]> = vec![];
    for spec in &CARS {
        let mut c = at_speed(&t, spec.tuning);
        let (mut entry, mut cross, mut depth, mut roll, mut slide) = (9.0f32, 9.0f32, 0.0f32, 0.0f32, 0.0f32);
        for i in 0..240 {
            let time = i as f32 * dt;
            c.step(dt, Input { steer: if time < 0.5 { 1.0 } else { -1.0 }, kick: time < 0.05, gas: 1.0, ..Default::default() }, &t, 33.0);
            if cross < 9.0 { continue; }
            if c.slip > 0.35 { entry = entry.min(time); }
            if c.slip < -0.35 { cross = cross.min(time - 0.5); }
            depth = depth.max(c.slip); slide = slide.max(c.slide); roll = roll.max(c.roll.abs());
        }
        println!("{:10} entry {entry:.2}s deepest {depth:.2} rad across in {cross:.2}s roll {:.1} deg slide {slide:.1} m/s", spec.name, roll.to_degrees());
        assert!((0.10..0.5).contains(&entry) && depth < 1.1 && (0.3..1.3).contains(&cross), "{} must stay drivable", spec.name);
        let f = [entry / 0.02, depth / 0.04, cross / 0.05, roll / 0.012, slide / 1.5];
        assert!(seen.iter().all(|g| g.iter().zip(&f).map(|(a, b)| (a - b).powi(2)).sum::<f32>() > 1.0), "{} feels like another car", spec.name);
        seen.push(f);
    }
}

#[test]
fn world_streams() {
    use afterglow_core::world::*;
    let mut t = Track::new(4, Region::Coast, false);
    let mut w = World::new(4);
    let t0 = std::time::Instant::now();
    let mut n = 0;
    let mut kinds = [0; 6];
    let mut s = 0.0;
    while s < 7000.0 {
        t.advance(s);
        while !w.update(&t, s, 1000) {}
        n += w.added.len();
        for k in std::mem::take(&mut w.added) {
            let b = w.block(k).unwrap_or_else(|| panic!("{k:?} announced but missing"));
            for m in [&b.mesh, &b.cards] {
                assert!(m.v.iter().all(|v| v.p.iter().all(|c| c.is_finite())), "{k:?}");
                assert!(m.i.iter().all(|i| (*i as usize) < m.v.len()), "{k:?}");
                // Patterns start over every 640 m; no triangle may hold that jump, or it shows the whole pattern as a smear.
                let jump = m.i.chunks(3).map(|t| { let u = [0, 1, 2].map(|j| m.v[t[j] as usize].uv[1]); u.iter().copied().fold(f32::MIN, f32::max) - u.iter().copied().fold(f32::MAX, f32::min) }).fold(0.0, f32::max);
                assert!(jump < 300.0, "{k:?} at {s:.0} m holds a jump of {jump:.0}");
            }
            kinds[match k { Key::Chunk(_) => 0, Key::Tile(..) => 1, Key::Road(_) => 2, Key::Far(..) => 3, Key::Verge(_) => 4, Key::Meadow(..) => 5 }] += 1;
        }
        if s as i32 % 1000 == 0 { println!("s {s:.0} {:?}: {} chunks {} tiles {} props {} lights {} tris", t.at(s).region(), w.chunks.len(), w.tiles.len(), w.chunks.values().chain(w.tiles.values()).map(|b| b.props.len()).sum::<usize>(), w.chunks.values().map(|b| b.lights.len()).sum::<usize>(), w.chunks.values().chain(w.tiles.values()).map(|b| b.mesh.i.len() / 3).sum::<usize>()); }
        s += 50.0;
    }
    assert!(kinds.iter().all(|k| *k > 0), "every kind of block gets built: {kinds:?}");
    println!("built {n} blocks, {:.2} ms each", t0.elapsed().as_secs_f32() * 1000.0 / n as f32);
}

/// Wherever a run goes, one side stays open and there is time to reach it.
#[test]
fn hazards_are_fair() {
    use afterglow_core::hazard::*;
    let mut count = [0u32; 7];
    for seed in 0..12u64 {
        let mut t = Track::new(seed, Region::Pass, false);
        let mut h = Hazards::new(seed, 1.0, false);
        let mut seen: Vec<Set> = vec![];
        let mut bodies: Vec<Body> = vec![];
        let mut s = 0.0;
        while s < 9000.0 {
            t.advance(s);
            // Every other stretch is soaked, so puddles get their turn.
            h.wet = (s / 1200.0) as i32 % 2 == 1;
            h.populate(&t, s);
            for q in &h.sets { if q.s0 > seen.last().map_or(0.0, |l| l.s0) { seen.push(*q); count[q.kind as usize] += 1; } }
            for b in &h.bodies { if b.id > bodies.last().map_or(0, |l: &Body| l.id) { bodies.push(*b); } }
            s += 40.0;
        }
        for q in &seen {
            // Nothing solid may poke into the open side.
            if q.closed != 0.0 { for b in bodies.iter().filter(|b| b.s >= q.s0 - 3.0 && b.s <= q.s1 + 3.0 && !b.item.flat()) {
                assert!(b.lat * q.closed > OPEN - 0.1, "seed {seed}: {:?} at {:.0} m sits {:.1} m into the open side", b.item, b.s, b.lat);
            } }
        }
        for w in seen.windows(2) {
            let v = afterglow_core::track::design_speed(w[1].s0) + 2.0;
            let time = (w[1].s0 - w[0].s1) / v;
            assert!(time > if w[0].closed * w[1].closed < 0.0 { 1.35 } else { 0.9 }, "seed {seed}: only {time:.2} s between {:?} and {:?} at {:.0} m", w[0].kind, w[1].kind, w[1].s0);
        }
    }
    println!("sets by kind {count:?}");
    assert!(count.iter().all(|c| *c > 0));
}

#[test]
fn weather_changes_smoothly_and_wets_the_road() {
    let mut fronts = std::collections::HashSet::new();
    for seed in 0..10 {
        let mut c = Climate::new(seed, Weather::Clear, false);
        let (mut bolts, mut wettest, mut last) = (0, 0.0f32, (c.rain, c.wet, c.mist));
        for i in 0..60 * 420 {
            let r = Region::ALL[(i / 3600) % 4];
            if c.step(1.0 / 60.0, r, Weather::Clear, 0.0).is_some() { bolts += 1; assert!(c.storm > 0.3, "lightning needs a storm"); }
            assert!((c.rain - last.0).abs() < 0.012 && (c.wet - last.1).abs() < 0.008 && (c.mist - last.2).abs() < 0.008, "weather must never jump");
            assert!((0.80..=1.0).contains(&c.grip(false)) && c.grip(true) == 1.0);
            last = (c.rain, c.wet, c.mist);
            wettest = wettest.max(c.wet);
            fronts.insert(c.front);
        }
        println!("weather seed {seed}: bolts {bolts} wettest {wettest:.2}");
    }
    assert_eq!(fronts.len(), 4, "every kind of weather should turn up");
}

/// Over whole runs, driven well, badly and recklessly, no two solid things ever share the same space.
#[test]
fn nothing_sinks_into_anything() {
    use afterglow_core::solid::{gap, touch};
    let (mut worst, mut wall, mut hits, mut frames, mut deep_frames, mut stuck, mut thrown) = (0.0f32, 0.0f32, 0u32, 0u32, 0u32, 0.0f32, 0u32);
    for seed in 0..8u64 {
        let mut g = Game::new(Mode::Journey(Region::ALL[seed as usize % 4]), seed, Default::default());
        let mut slow = 0.0f32;
        for i in 0..60 * 150 {
            let t = i as f32 / 60.0;
            let inp = match seed % 3 { 0 => g.bot(), 1 => Input { steer: (t * 0.9).sin(), kick: (t * 1.31).sin() > 0.55, gas: 1.0, ..Default::default() }, _ => Input { kick: (t * 2.0).sin() > 0.6, ..afterglow_core::game::autopilot(&g.car, &g.track, 1.6, Some((t * 0.4).sin() * 5.0)) } };
            g.light = g.light.max(0.6);
            g.update(1.0 / 60.0, inp);
            hits += g.events.iter().filter(|e| matches!(e, Event::Contact { .. } | Event::Smash { .. } | Event::Knock { .. })).count() as u32;
            g.events.clear();
            frames += 1;
            let mut all = vec![(g.car.rigid(), false)];
            if let Some(r) = &g.rival { all.push((r.car.rigid(), false)); }
            all.extend(g.traffic.iter().filter(|t| (t.s - g.car.s).abs() < 120.0 && t.p != glam::Vec3::ZERO).map(|t| (t.rigid(), false)));
            all.extend(g.hazards.bodies.iter().filter(|b| !b.item.flat() && (b.s - g.car.s).abs() < 60.0).map(|b| (b.body, !b.loose)));
            let (mut bad, mut deep) = (0.0f32, false);
            for i in 0..all.len() { for j in i + 1..all.len() {
                if (all[i].1 && all[j].1) || touch(&all[i].0, &all[j].0).is_none() { continue; }
                let h = touch(&all[i].0, &all[j].0).unwrap();
                let d = h.depth.min(-gap(&all[i].0, &all[j].0));
                if d > 0.30 && std::env::var("WHY").is_ok() { println!("WHY seed {seed} t {t:.2} {i}/{j}: {:.0}/{:.0} kg depth {d:.2} v {:.1} {:.1} lat {:.1} {:.1} static {} {} ds {:.0}", all[i].0.mass, all[j].0.mass, all[i].0.v.length(), all[j].0.v.length(), g.track.project(all[i].0.c.x, all[i].0.c.z, g.car.s).1, g.track.project(all[j].0.c.x, all[j].0.c.z, g.car.s).1, all[i].1, all[j].1, g.track.project(all[j].0.c.x, all[j].0.c.z, g.car.s).0 - g.car.s); }
                bad = bad.max(d);
                // Outlines of tumbling debris are boxes around round things, so those get a little leeway.
                if d > if all[i].0.planar && all[j].0.planar { 0.10 } else { 0.30 } { deep = true; }
            } }
            worst = worst.max(bad);
            if deep { deep_frames += 1; }

            let q = g.track.at(g.car.s);
            for (x, z) in [(2.18, 0.95), (2.18, -0.95), (-2.18, 0.95), (-2.18, -0.95)] {
                let (sn, cs) = g.car.yaw.sin_cos();
                let p = g.car.pos + glam::Vec3::new(x * cs - z * sn, 0.0, x * sn + z * cs) - q.p;
                wall = wall.max(p.dot(q.right()).abs() - q.hw);
            }
            // Standing on the brake is the driver's own choice; being unable to get going is not.
            slow = if g.car.speed >= 5.0 { 0.0 } else if inp.kick { slow } else { slow + 1.0 / 60.0 };
            if slow > 2.0 && (slow * 60.0) as i32 % 60 == 0 && std::env::var("WHY").is_ok() { println!("WHY slow seed {seed} t {t:.1} v {:.1} lat {:.1} rel {:.2} slip {:.2} steer {:.2}", g.car.speed, g.car.lat, math::wrap_angle(g.car.yaw - q.h), g.car.slip, inp.steer); }
            stuck = stuck.max(slow);
            thrown = thrown.max(g.hazards.bodies.iter().filter(|b| b.loose && !b.asleep).count() as u32);
            assert!(g.car.pos.is_finite() && g.car.yaw_rate.is_finite());
        }
    }
    println!("{hits} hits in {frames} frames: deepest overlap {worst:.3} m, {deep_frames} frames too deep, past the barrier line {wall:.3} m, longest standstill {stuck:.1} s, up to {thrown} things moving");
    assert!(hits > 60);
    assert!(wall < 0.16, "the car pokes through the barrier by {wall}");
    assert!(deep_frames < frames / 500, "{deep_frames} frames with things inside each other");
    assert!(stuck < 3.0, "the road got plugged");
}

/// One tap of the brake with the wheel turned must start a slide on real roads, in any car, dry or wet.
#[test]
fn one_tap_starts_a_slide() {
    use afterglow_core::meta::CARS;
    let mut bad = 0;
    for spec in &CARS {
        let (mut ok, mut all, mut peaks, mut when) = (0, 0, vec![], vec![]);
        for seed in 0..10u64 { for side in [-1.0f32, 1.0] {
            let mut g = Game::with(Mode::Journey(Region::ALL[seed as usize % 4]), seed, spec.tuning, false);
            let t0 = 2.5 + seed as f32 * 0.9;
            // Get there without sliding, then turn the wheel and tap.
            while g.time < t0 { let b = g.bot(); g.light = 0.9; g.update(1.0 / 60.0, Input { kick: false, steer: b.steer * 0.6, gas: 1.0, ..Default::default() }); }
            let (k, lat, v) = (g.track.at(g.car.s + 12.0).k, g.car.lat, g.car.speed);
            // Steering into a barrier the car is already leaning on cannot start anything.
            if g.car.spun || v < 25.0 || lat * side > g.track.at(g.car.s).hw - 4.0 { continue; }
            let (mut peak, mut at, mut hit) = (0.0f32, None, false);
            for i in 0..36 {
                g.events.clear();
                g.update(1.0 / 60.0, Input { kick: i < 4, steer: side, gas: 1.0, ..Default::default() });
                hit |= g.events.iter().any(|e| matches!(e, Event::Scrape(_) | Event::Crash(_) | Event::Contact { .. }));
                peak = peak.max(g.car.slip * side);
                if g.car.slip * side > 0.3 && at.is_none() { at = Some(i as f32 / 60.0); }
            }
            all += 1;
            if peak > 0.3 { ok += 1; when.push(at.unwrap()); } else if std::env::var("WHY").is_ok() { println!("   {} seed {seed} side {side}: peak {peak:.2} k {:.4} lat {lat:.1} v {v:.0} surface {:.2} hit {hit}", spec.name, k * side, g.car.surface); }
            peaks.push(peak);
        } }
        peaks.sort_by(f32::total_cmp); when.sort_by(f32::total_cmp);
        println!("{:10} {ok}/{all} taps slide, median {:.2} rad after {:.2} s", spec.name, peaks[peaks.len() / 2], when.get(when.len() / 2).unwrap_or(&9.0));
        if ok * 100 < all * 90 { bad += 1; }
    }
    assert!(bad == 0, "{bad} cars ignore a tap");
}

/// When the run ends the car rolls to a stop and is truly at rest: nothing left that could smoke, spin or spray.
#[test]
fn the_car_comes_to_rest() {
    for seed in 0..8u64 {
        let mut g = Game::new(Mode::Journey(Region::ALL[seed as usize % 4]), seed, Default::default());
        while g.time < 12.0 + seed as f32 * 1.7 && g.phase == Phase::Run { g.light = g.light.max(0.3); let b = g.bot(); g.update(1.0 / 60.0, b); }
        g.light = 0.0;
        let (mut t, mut stop, mut brake) = (0.0f32, None, 0.0f32);
        let mut last = g.car.speed;
        while t < 9.0 {
            if g.phase == Phase::Run { g.light = 0.0; }
            g.update(1.0 / 60.0, Input::default());
            t += 1.0 / 60.0;
            brake = brake.max((last - g.car.speed) * 60.0);
            last = g.car.speed;
            if g.car.speed <= 0.05 && stop.is_none() { stop = Some(t); }
        }
        let c = &g.car;
        println!("seed {seed}: stopped after {stop:?} s, hardest braking {brake:.0} m/s2, phase {:?}, slide {:.2} spin {:.2} slip {:.2} lat {:.1}", g.phase, c.slide, c.spin, c.slip, c.lat);
        assert!(g.phase == Phase::Over && stop.is_some());
        assert!(c.speed <= 0.05 && c.slide < 0.05 && c.spin < 0.05 && c.front_slide < 0.05, "still moving");
    }
}

/// Sliding fills the bottle; it takes the car well past its usual top speed for as long as it burns, all at once or in stabs.
#[test]
fn nitro_works() {
    use afterglow_core::meta::CARS;
    let t = wide_road();
    let dt = 1.0 / 120.0;
    for spec in &CARS {
        let mut c = at_speed(&t, spec.tuning);
        for _ in 0..600 { c.step(dt, Input { gas: 1.0, nitro: true, ..Default::default() }, &t, 33.0); }
        let top = c.speed;
        assert!(c.nitro == 0.0 && c.burn == 0.0, "nothing to burn");
        c.nitro = 1.0;
        let (mut best, mut secs, mut half) = (0.0f32, 0.0f32, 0.0f32);
        for i in 0..960 { c.step(dt, Input { gas: 1.0, nitro: true, ..Default::default() }, &t, 33.0); best = best.max(c.speed); if c.nitro > 0.0 { secs += dt; } if i == 59 { half = c.speed - top; } }
        let after = c.speed;
        // Three stabs use three small helpings.
        c.nitro = 1.0;
        let mut left = vec![];
        for _ in 0..3 { for i in 0..90 { c.step(dt, Input { gas: 1.0, nitro: i < 36, ..Default::default() }, &t, 33.0); } left.push(c.nitro); }
        println!("{:10} top {:.0} km/h, on nitro {:.0} (+{:.0} in half a second), lasts {secs:.1} s, back to {:.0}; after stabs {left:.2?}", spec.name, top * 3.6, best * 3.6, half * 3.6, after * 3.6);
        assert!(best > top + 9.0 && (2.8..3.6).contains(&secs) && half > 4.0 && after < top + 1.5);
        assert!((left[0] - left[1] - (1.0 - left[0])).abs() < 0.03 && left[2] > 0.6);
    }
    let mut full = vec![];
    for seed in 0..6u64 { let g = run(Mode::Journey(Region::Coast), seed, 200.0, |g| Input { nitro: false, ..g.bot() }); full.push(g.car.nitro); }
    println!("bottle at the end of six runs without using it: {full:.2?}");
}

/// Every press of the nitro is announced once, so the camera, the screen and later the sound can answer it.
#[test]
fn nitro_is_announced() {
    let mut g = Game::new(Mode::Journey(Region::ALL[0]), 9, Default::default());
    for _ in 0..240 { let i = g.bot(); g.update(1.0 / 60.0, i); }
    let mut fired = 0;
    for i in 0..120 {
        g.car.nitro = 1.0;
        let press = i % 60 < 30;
        let inp = Input { nitro: press, brake: 0.0, ..g.bot() };
        g.events.clear();
        g.update(1.0 / 60.0, inp);
        fired += g.events.iter().filter(|e| matches!(e, Event::Boost(_))).count();
    }
    assert_eq!(fired, 2, "two presses, two announcements");
}

/// A run played back from what was pressed is the same run, and its highlights are real moments of it.
#[test]
fn replay_is_the_same_run() {
    use afterglow_core::replay::*;
    for (seed, dts) in [(3u64, [0.0166f32, 0.0166]), (11, [0.0083, 0.021]), (29, [0.0333, 0.009])] {
        let mut g = Game::with(Mode::Journey(Region::Coast), seed, Default::default(), false);
        let mut tape = Tape::new(&g);
        let mut k = 0;
        while g.phase == Phase::Run && g.time < 150.0 { let i = g.bot(); tape.drive(&mut g, dts[k % 2], i); g.events.clear(); k += 1; }
        let t0 = std::time::Instant::now();
        let takes = highlights(&tape, 5);
        println!("seed {seed}: {:.0} s driven, {} takes found in {:.0} ms, game {} samples", g.time, takes.len(), t0.elapsed().as_secs_f32() * 1000.0, g.track.samples.len());
        let mut r = tape.start.clone();
        for i in &tape.steps { r.tick(*i); r.events.clear(); }
        if g.phase == Phase::Run { assert_eq!((r.score, r.car.pos, r.light), (g.score, g.car.pos, g.light)); }
        assert!((r.score - g.score).abs() <= g.score * 1e-6);
        assert!(!takes.is_empty() && takes.iter().filter(|t| t.best).count() == 1);
        for (a, b) in takes.iter().zip(&takes[1..]) { assert!(a.end < b.begin); }
        for t in &takes {
            println!("  {:.1}-{:.1} s peak {:.1}: {:.0} points x{:.1}, {:.0} deg, {:.0} km/h {}", t.begin as f32 * STEP_, t.end as f32 * STEP_, t.peak as f32 * STEP_, t.points, t.mult, t.angle.to_degrees(), t.speed * 3.6, if t.best { "best" } else { "" });
            assert!(t.from <= t.begin && t.begin < t.peak && t.peak < t.end && t.end <= tape.steps.len());
            let mut a = t.game.clone();
            for i in t.from..t.end { a.tick(tape.at(i)); assert!(!a.events.drain(..).any(|e| i >= t.begin && matches!(e, Event::Crash(_) | Event::Spin))); }
        }
    }
}
const STEP_: f32 = afterglow_core::game::STEP;
