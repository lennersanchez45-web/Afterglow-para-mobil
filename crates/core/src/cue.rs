//! What the sound and the meters need to know, as plain numbers, so any shell can pass it on without knowing the game.
use crate::game::{Event, Game, Phase};
use crate::hazard::Item;

/// An event as (number, value, value).
pub fn code(e: &Event) -> [f32; 3] {
    let i = |x: &Item| *x as u8 as f32;
    match e {
        Event::Start => [0.0, 0.0, 0.0], Event::DriftStart => [1.0, 0.0, 0.0], Event::DriftEnd { seconds } => [2.0, *seconds, 0.0], Event::Boost(k) => [3.0, *k, 0.0], Event::NitroFull => [37.0, 0.0, 0.0],
        Event::Clip { combo } => [4.0, *combo as f32, 0.0], Event::Switch { combo } => [5.0, *combo as f32, 0.0], Event::NearMiss { combo } => [6.0, *combo as f32, 0.0],
        Event::Mult(m) => [8.0, *m, 0.0], Event::Scrape(k) => [9.0, *k, 0.0], Event::Crash(k) => [10.0, *k, 0.0], Event::ChainLost(p) => [11.0, *p, 0.0], Event::Bank { points, mult } => [12.0, *points, *mult],
        Event::Region(r) => [13.0, *r as u8 as f32, 0.0], Event::Afterglow(b) => [14.0, *b as u8 as f32, 0.0], Event::CleanCorner { streak } => [15.0, *streak as f32, 0.0], Event::LightOut => [16.0, 0.0, 0.0],
        Event::Backfire(k) => [17.0, *k, 0.0], Event::Feint => [18.0, 0.0, 0.0], Event::RivalAhead => [19.0, 0.0, 0.0], Event::RivalGone { beaten } => [20.0, *beaten as u8 as f32, 0.0], Event::Tandem { seconds } => [21.0, *seconds as f32, 0.0],
        Event::Golden(b) => [38.0, *b as u8 as f32, 0.0],
        Event::Convoy => [22.0, 0.0, 0.0], Event::Fireworks => [24.0, 0.0, 0.0], Event::Finish { medal } => [25.0, *medal as f32, 0.0], Event::Warning { side } => [26.0, *side, 0.0],
        Event::Knock { item, .. } => [27.0, i(item), 0.0], Event::Smash { item, .. } => [28.0, i(item), 0.0], Event::Slip => [29.0, 0.0, 0.0], Event::Splash { .. } => [30.0, 0.0, 0.0], Event::Pool(k) => [41.0, *k, 0.0], Event::Save => [31.0, 0.0, 0.0],
        Event::Threaded { close, combo } => [32.0, *close as u8 as f32, *combo as f32],
        Event::Spin => [36.0, 0.0, 0.0], Event::Front(f) => [33.0, *f as u8 as f32, 0.0], Event::Lightning(b) => [34.0, b.km, 0.0], Event::Contact { hard, .. } => [35.0, *hard, 0.0],
    }
}

/// The state of the car and its surroundings, field for field as `afterglow_audio::State` reads it. `rate` is the speed of time;
/// `scene` 0 is the menu, 1 driving, 2 the car standing behind the result.
pub fn sound(g: &Game, rate: f32, scene: u8) -> [f32; 26] {
    let c = &g.car;
    let b = |x: bool| x as u8 as f32;
    let tunnel = b(g.track.at(c.s).tunnel);
    let (f, v) = (glam::Vec3::new(c.yaw.cos(), 0.0, c.yaw.sin()), glam::Vec3::new(c.vdir.cos(), 0.0, c.vdir.sin()) * c.speed);
    // the nearest other vehicle, how fast it goes past and on which side
    let mut near = (999.0f32, 0.0, 0.0);
    let mut see = |p: glam::Vec3, u: glam::Vec3| { let d = p - c.pos; let l = d.length(); if l < near.0 { near = (l, (v - u).length(), (d.z * f.x - d.x * f.z) / l.max(1.0)); } };
    for t in &g.traffic { see(t.p, glam::Vec3::new(t.yaw.cos(), 0.0, t.yaw.sin()) * t.speed); }
    if let Some(r) = &g.rival { see(r.car.pos, glam::Vec3::new(r.car.vdir.cos(), 0.0, r.car.vdir.sin()) * r.car.speed - v * 0.4); }
    let mode = if scene != 1 { 0.0 } else if g.phase == Phase::Run { 1.0 } else { 2.0 };
    [
        mode, c.speed, c.rpm, c.gear as f32, c.throttle, c.slip, b(c.drifting || c.spun), c.slide, c.front_slide, c.heat, b(c.locked), c.burn, g.climate.wet * (1.0 - tunnel), g.climate.rain, g.climate.storm, tunnel, g.region as u8 as f32,
        near.0, near.1, near.2, g.intensity(), b(g.light < crate::game::AFTERGLOW), rate, c.tuning.voice as u8 as f32, [1.0, 0.0, 0.45][scene as usize % 3], (c.braking * 4.5).min(1.0),
    ]
}
