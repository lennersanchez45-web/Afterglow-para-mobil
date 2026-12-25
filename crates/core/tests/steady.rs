//! Scenery must never pop: a tree keeps its place, kind and height whichever level of detail draws it, and new land only ever arrives inside the haze.
use afterglow_core::*;
use std::collections::HashMap;
use world::{Key, World, FAR_TILE};

type Cell = (i32, i32);
/// Trees by the spot they stand on, in centimetres.
fn cards(b: &world::Block) -> HashMap<Cell, (f32, u32)> {
    b.cards.v.chunks(4).map(|q| { let p = glam::Vec3::from(q[0].p) + b.origin; (((p.x * 10.0).round() as i32, (p.z * 10.0).round() as i32), (p.y, (q[3].uv[1] * 100.0) as u32)) }).collect()
}
#[test]
fn trees_stay_put() {
    let runs: Vec<_> = (0..8u64).map(|seed| std::thread::spawn(move || {
        let mut t = track::Track::new(seed, track::Region::ALL[seed as usize % 2], false);
        let mut w = World::new(seed);
        while !w.update(&t, 0.0, 4000) {}
        w.added.clear();
        let (mut lone, mut moved, mut same, mut worst) = (0, 0, 0, 0.0f32);
        let (mut born, mut redone, mut changed) = (vec![], vec![], 0);
        let (mut close, mut gone, mut again) = (vec![], std::collections::HashSet::new(), 0);
        let mut land: HashMap<Cell, HashMap<Cell, (f32, u32)>> = w.keys().iter().filter_map(|k| if let Key::Far(x, z) = k { Some(((*x, *z), cards(w.block(*k).unwrap()))) } else { None }).collect();
        let mut s = 0.0;
        while s < 6000.0 {
            s += 0.8; t.advance(s); w.update(&t, s, 3); for k in std::mem::take(&mut w.removed) { if matches!(k, Key::Chunk(_) | Key::Tile(..)) { gone.insert(k); } }
            let car = t.at(s).p;
            for k in std::mem::take(&mut w.added) {
                let Some(b) = w.block(k) else { continue };
                if gone.contains(&k) { again += 1; }
                if matches!(k, Key::Chunk(_) | Key::Tile(..)) { close.push((b.centre - car).length() - b.radius); }
                match k {
                    Key::Far(x, z) => {
                        let now = cards(b);
                        let near = ((car.x - (x as f32 + 0.5) * FAR_TILE).abs() - FAR_TILE * 0.5).max(0.0).hypot(((car.z - (z as f32 + 0.5) * FAR_TILE).abs() - FAR_TILE * 0.5).max(0.0));
                        if let Some(old) = land.get(&(x, z)) { redone.push(near); changed += old.iter().filter(|(k, v)| now.get(k).is_none_or(|n| (n.0 - v.0).abs() > 0.3 || n.1 != v.1)).count(); } else { born.push(near); }
                        land.insert((x, z), now);
                    }
                    Key::Tile(..) => for p in b.props.iter().filter(|p| p.kind.name().ends_with('*')) {
                        let c = ((p.p.x / FAR_TILE).floor() as i32, (p.p.z / FAR_TILE).floor() as i32);
                        let Some(l) = land.get(&c) else { lone += 1; continue };
                        let q = ((p.p.x * 10.0).round() as i32, (p.p.z * 10.0).round() as i32);
                        let hit = (-1..=1).flat_map(|i| (-1..=1).map(move |j| (i, j))).find_map(|(i, j)| l.get(&(q.0 + i, q.1 + j)));
                        match hit { None => lone += 1, Some(v) => { let d = (v.0 - p.p.y).abs(); worst = worst.max(d); if d > 0.25 { moved += 1 } else { same += 1 } } }
                    },
                    _ => {}
                }
            }
        }
        born.sort_by(f32::total_cmp); redone.sort_by(f32::total_cmp); close.sort_by(f32::total_cmp);
        let q = |v: &Vec<f32>, k: f32| if v.is_empty() { -1.0 } else { v[((v.len() - 1) as f32 * k) as usize] };
        println!("seed {seed}: same {same}, other height {moved} (worst {worst:.2} m), no distant twin {lone}; new land at {:.0}/{:.0}/{:.0} m (nearest/5%/median, {}), rebuilt {} at {:.0} m, {changed} trees changed; near land from {:.0}/{:.0} m, {again} came back", q(&born, 0.0), q(&born, 0.05), q(&born, 0.5), born.len(), redone.len(), q(&redone, 0.0), q(&close, 0.0), q(&close, 0.05));
        (lone, moved, changed + again, q(&born, 0.0), q(&close, 0.0))
    })).collect();
    for r in runs {
        let (lone, moved, changed, far, near) = r.join().unwrap();
        assert!(lone + moved + changed == 0, "levels of detail disagree about where things stand");
        assert!(far > 2330.0 && near > 620.0, "land appears in plain sight: coarse {far:.0} m, fine {near:.0} m");
    }
}
