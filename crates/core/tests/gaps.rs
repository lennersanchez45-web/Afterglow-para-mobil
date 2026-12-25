use afterglow_core::*;
/// How long the road leaves between one bend and the next, at the pace the run is going.
#[test]
fn time_between_corners() {
    for band in 0..4 {
        let (mut v, mut drift) = (vec![], vec![]);
        for seed in 0..10u64 {
            let mut t = Track::new(seed, Region::ALL[seed as usize % 4], false);
            let (mut s, mut last) = (0.0f32, 0u32);
            let mut end = 0.0f32;
            while s < 8000.0 {
                t.advance(s);
                for c in t.corners.iter().filter(|c| c.id > last).copied().collect::<Vec<_>>() {
                    if c.s0 > 100.0 && (c.s0 / 2000.0) as i32 == band { let p = track::design_speed(c.s0) + 2.0; v.push((c.s0 - end).max(0.0) / p); drift.push((c.s1 - c.s0) / p); }
                    end = c.s1; last = c.id;
                }
                s += 60.0;
            }
        }
        v.sort_by(f32::total_cmp); drift.sort_by(f32::total_cmp);
        let q = |v: &Vec<f32>, k: f32| v[(v.len() as f32 * k) as usize];
        let within = |x: f32| 100 * v.iter().filter(|g| **g < x).count() / v.len();
        println!("{}-{} km: gap s median {:.1} p80 {:.1} p95 {:.1}; bends last {:.1}; linkable within 1.4s {}% 2.0s {}% 2.6s {}% 3.2s {}%", band * 2, band * 2 + 2, q(&v, 0.5), q(&v, 0.8), q(&v, 0.95), q(&drift, 0.5), within(1.4), within(2.0), within(2.6), within(3.2));
    }
}
