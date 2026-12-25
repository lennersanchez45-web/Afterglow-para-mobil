//! A skilled driver for demo films. It plays with the same pedals and wheel as anyone else, but looks before it leaps:
//! a beam search over short moves, each tried out in the real game, keeps the runs that link clean slides and touch nothing.
use afterglow_core::car::Input;
use afterglow_core::game::*;
use afterglow_core::math::*;
use std::sync::Arc;

/// Game steps per move.
const MOVE: usize = 24;
/// Slide angles to hold (signed like `Car::slip`); 0 grips.
const SLIDES: [f32; 9] = [-0.72, -0.56, -0.42, -0.28, 0.0, 0.28, 0.42, 0.56, 0.72];
/// Where on the road to be while gripping, as a share of its half width.
const LINES: [f32; 3] = [-0.42, 0.0, 0.42];

#[derive(Clone, Copy, PartialEq, Debug)]
struct Move { slide: f32, line: f32, nitro: bool }

struct Link { inputs: [Input; MOVE], before: Option<Arc<Link>> }
struct Node { g: Game, worth: f32, last: Move, trail: Option<Arc<Link>> }

/// Hands and feet: turns the chosen move into what is pressed right now.
fn hands(g: &Game, m: Move) -> Input {
    let (c, v) = (&g.car, g.car.speed);
    if c.drifting {
        let e = m.slide - c.aim;
        let gas = if m.slide == 0.0 && c.aim.abs() < 0.3 { 0.35 } else if c.aim.abs() > m.slide.abs() + 0.3 { 0.5 } else { 1.0 };
        let lean = if m.slide != 0.0 { c.aim.signum() * 0.12 } else { 0.0 };
        return Input { gas, steer: (e * 3.2 - c.aim_v * 0.50 - lean).clamp(-1.0, 1.0), nitro: m.nitro, ..Default::default() };
    }
    if m.slide != 0.0 { return Input { gas: 1.0, steer: m.slide.signum(), kick: v > 13.5, ..Default::default() }; }
    let q = g.track.at(c.s + v * 0.7);
    let herr = wrap_angle(g.track.at(c.s + v * 0.3).h - c.vdir);
    let ask = q.k + herr * 0.050 - (c.lat - m.line * q.hw) * 0.0022;
    Input { gas: 1.0, steer: (ask * v * v / c.tuning.grip).clamp(-1.0, 1.0), nitro: m.nitro, ..Default::default() }
}

/// What a watcher would think of the last moment: long calm slides are good, touching anything is not.
fn worth(e: &Event) -> f32 {
    match e {
        Event::Crash(_) | Event::Contact { .. } | Event::Smash { .. } | Event::Spin => -80.0,
        Event::LightOut => -300.0,
        Event::Scrape(_) => -30.0,
        Event::Knock { .. } => -25.0,
        Event::Slip => -20.0,
        Event::ChainLost(_) => -20.0,
        Event::Bank { .. } => -12.0,
        Event::DriftEnd { seconds } => if *seconds < 1.0 { -6.0 } else { -1.5 },
        Event::Boost(_) => -9.0,
        Event::Clip { .. } => 4.0,
        Event::Switch { .. } => 2.0,
        Event::NearMiss { .. } => 3.0,
        Event::Threaded { .. } => 2.0,
        Event::CleanCorner { .. } => 1.0,
        _ => 0.0,
    }
}

fn attempt(n: &Node, m: Move) -> Node {
    let mut g = n.g.clone();
    let mut inputs = [Input::default(); MOVE];
    let mut w = n.worth - (m.slide - n.last.slide).abs() * 0.9 - if m.line != n.last.line { 0.25 } else { 0.0 };
    for (i, inp) in inputs.iter_mut().enumerate() {
        *inp = hands(&g, m);
        g.tick(*inp);
        for e in g.events.drain(..) { w += worth(&e); }
        if i % 4 != 3 { continue; }
        let (c, dt) = (&g.car, STEP * 4.0);
        let slip = c.slip.abs();
        // A deep, steady slide; the balance point, not the edge of a spin.
        w += dt * if c.drifting { 8.0 * smooth(0.16, 0.62, slip) * (1.0 - smooth(0.80, 1.0, slip)) } else { -2.0 };
        w -= dt * 0.45 * c.aim_v * c.aim_v * if c.drifting { 1.0 } else { 0.0 };
        w += dt * (6.0 * c.burn + 0.10 * (c.speed - g.target_speed).clamp(-14.0, 14.0));
        // Room to the barriers, measured from the corners of the car.
        let q = g.track.at(c.s);
        let room = q.hw - c.lat.abs() - 0.95 * slip.cos() - 2.18 * slip.sin();
        w -= dt * 14.0 * (0.8 - room).max(0.0);
        // ... and to everything standing or driving.
        let me = c.rigid();
        for b in g.hazards.bodies.iter().filter(|b| !b.item.flat() && !b.loose && (b.s - c.s).abs() < 6.0) { w -= dt * 20.0 * (0.45 - afterglow_core::solid::gap(&me, &b.body)).max(0.0); }
        for t in g.traffic.iter().filter(|t| (t.s - c.s).abs() < 12.0) { w -= dt * 25.0 * (0.55 - afterglow_core::solid::gap(&me, &t.rigid())).max(0.0); }
        if let Some(r) = &g.rival { w -= dt * 25.0 * (0.8 - afterglow_core::solid::gap(&me, &r.car.rigid())).max(0.0); }
    }
    Node { g, worth: w, last: m, trail: Some(Arc::new(Link { inputs, before: n.trail.clone() })) }
}

/// Input for every step of the first `secs` seconds of `g`. `keep` is how many runs stay in play.
pub fn plan(g: &Game, secs: f32, keep: usize) -> Vec<Input> {
    let mut beam = vec![Node { g: g.clone(), worth: 0.0, last: Move { slide: 0.0, line: 0.0, nitro: false }, trail: None }];
    beam[0].g.events.clear();
    let moves = (secs / STEP / MOVE as f32).ceil() as usize;
    let crew = std::thread::available_parallelism().map_or(4, |n| (n.get() / 2).max(2));
    for _ in 0..moves {
        let share = beam.len().div_ceil(crew);
        let mut next: Vec<Node> = std::thread::scope(|sc| {
            let jobs: Vec<_> = beam.chunks(share).map(|part| sc.spawn(move || {
                let mut out = vec![];
                for n in part {
                    let c = &n.g.car;
                    let burning = c.burn > 0.3 && c.nitro > 0.0;
                    for slide in SLIDES {
                        // Nobody jumps from one lock to the other's shallow end, or doubts a slide that has just begun.
                        for line in LINES {
                            if slide != 0.0 && line != 0.0 { continue; }
                            for nitro in [false, true] {
                                if nitro && !(burning || c.nitro > 0.97) || slide.abs() > 0.5 && nitro { continue; }
                                out.push(attempt(n, Move { slide, line, nitro }));
                            }
                        }
                    }
                }
                out
            })).collect();
            jobs.into_iter().flat_map(|j| j.join().unwrap()).collect()
        });
        next.sort_by(|a, b| b.worth.total_cmp(&a.worth));
        // Keep the runs apart, or they all end up as one and the same.
        let mut seen = std::collections::HashMap::new();
        next.retain(|n| { let c = &n.g.car; let k = seen.entry(((c.lat * 1.4).round() as i32, (c.slip * 6.0).round() as i32, (c.aim_v * 0.8).round() as i32, c.drifting, c.burn > 0.3)).or_insert(0); *k += 1; *k <= 2 });
        next.truncate(keep);
        beam = next;
    }
    let mut out = vec![];
    let mut at = beam[0].trail.clone();
    while let Some(l) = at { out.push(l.inputs); at = l.before.clone(); }
    out.into_iter().rev().flatten().collect()
}

/// A plan as bytes, and back.
pub fn pack(p: &[Input]) -> Vec<u8> { p.iter().flat_map(|i| [i.steer, i.gas, i.brake, i.kick as u8 as f32, i.nitro as u8 as f32]).flat_map(f32::to_le_bytes).collect() }
pub fn unpack(b: &[u8]) -> Vec<Input> {
    let f: Vec<f32> = b.chunks_exact(4).map(|c| f32::from_le_bytes(c.try_into().unwrap())).collect();
    f.chunks_exact(5).map(|x| Input { steer: x[0], gas: x[1], brake: x[2], kick: x[3] > 0.5, nitro: x[4] > 0.5 }).collect()
}
