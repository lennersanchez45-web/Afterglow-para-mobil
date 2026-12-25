//! Standing water on the road. The road shader has the same function word for word, so what splashes is what is seen.
use crate::math::smooth;

// Two layers, both scattered freely within their stretch of road so that no spacing shows: long pools, up to three to every 40 m, and small
// patches, up to three to every 10 m. How many patches there are changes from block to block, which gives dry stretches and clusters.
// Everything repeats with the road's own 640 m texture coordinate.
const TAU: f32 = std::f32::consts::TAU;

fn hash(n: u32) -> u32 {
    let mut h = n.wrapping_mul(0x9E37_79B1);
    h ^= h >> 15;
    h = h.wrapping_mul(0x85EB_CA6B);
    h ^= h >> 13;
    h = h.wrapping_mul(0xC2B2_AE35);
    h ^ (h >> 16)
}

fn bits(h: u32) -> [f32; 4] { [0, 8, 16, 24].map(|k| ((h >> k) & 255) as f32 / 255.0) }

/// Metres (over 1.5) from the rim of one pool with a lobed outline, inside positive. No pool reaches past 1.43 times its longer radius.
fn pool(x: f32, z: f32, rx: f32, rz: f32, turn: f32, h: u32) -> f32 {
    let (sn, cs) = turn.sin_cos();
    let (a, b) = ((x * cs + z * sn) / rx, (z * cs - x * sn) / rz);
    let q = a.hypot(b);
    if q > 1.5 { return -1.0; }
    let (t, w) = (a.atan2(b), bits(h));
    let rim = 1.0 + 0.20 * (2.0 * t + TAU * w[0]).sin() + 0.15 * (3.0 * t + TAU * w[1]).sin() + 0.08 * (5.0 * t + TAU * w[2]).sin();
    (rim - q) * rx.min(rz) / 1.5
}

/// How deep into a pool a spot lies: 0 at the rim or outside, towards 1 in the middle. `fill` is how much water stands on the road.
pub fn depth(lat: f32, s: f32, half: f32, fill: f32) -> f32 {
    if fill <= 0.0 || lat.abs() > half { return 0.0; }
    let s = s.rem_euclid(640.0);
    let mut best = -1.0f32;
    let c = (s / 40.0 - 0.5).floor() as i32;
    for n in 0..6 {
        let i = c + n / 3;
        let h = hash((i.rem_euclid(16) * 3 + n % 3) as u32 + 911);
        let h2 = hash(h);
        let (f, g) = (bits(h), bits(h2));
        if f[0] > 0.84 { continue; }
        let z = s - (i as f32 + f[1]) * 40.0;
        // Along the gutter, where a crowned road drains to, pools are long and thin; out on the lanes they fill dips of any shape.
        let d = if f[2] < 0.42 {
            pool(lat - if f[2] < 0.21 { -half } else { half } * (0.78 + 0.16 * f[3]), z, 0.6 + 1.1 * g[0], 5.0 + 9.0 * g[1], 0.06 * (g[2] - 0.5), h2)
        } else {
            let rx = 0.9 + 2.3 * g[0];
            pool(lat - half * 0.7 * (2.0 * f[3] - 1.0), z, rx, (rx * (1.1 + 2.9 * g[1])).min(13.9), 0.9 * (g[2] - 0.5), h2)
        };
        best = best.max(d);
    }
    let c = (s / 10.0 - 0.5).floor() as i32;
    for i in c..=c + 1 {
        let i10 = i.rem_euclid(64);
        let many = bits(hash((i10 / 4) as u32 + 333))[0];
        for k in 0..3 {
            let h = hash((i10 * 3 + k) as u32 + 2000);
            let h2 = hash(h);
            let (f, g) = (bits(h), bits(h2));
            if f[0] > 0.08 + 0.88 * many * many { continue; }
            let r = 0.42 + 1.48 * f[3] * f[3] * f[3];
            best = best.max(pool(lat - half * 0.95 * (2.0 * f[2] - 1.0), s - (i as f32 + f[1]) * 10.0, r, r * (1.0 + 0.8 * g[3]), TAU * f[3] * 7.0, h2));
        }
    }
    (best.min(1.0) - 0.40 * (1.0 - fill)).max(0.0) * smooth(0.0, 0.2, fill)
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn pools_lie_on_the_road_and_leave_a_way_through() {
        let (mut wet, mut n, mut blocked) = (0, 0, 0);
        for i in 0..1280 {
            let s = i as f32 * 0.5;
            let mut dry = 0;
            for j in -30..=30 {
                let d = depth(j as f32 * 0.25, s, 7.5, 1.0);
                assert!((0.0..=1.0).contains(&d));
                n += 1;
                if d > 0.0 { wet += 1 } else { dry += 1 }
            }
            if dry == 0 { blocked += 1; }
        }
        let share = wet as f32 / n as f32;
        assert!(share > 0.12 && share < 0.40, "{share}");
        assert_eq!(blocked, 0);
        assert_eq!(depth(0.0, 10.0, 7.5, 0.0), 0.0);
        assert!((depth(1.0, 3.0, 7.5, 0.8) - depth(1.0, 643.0, 7.5, 0.8)).abs() < 1e-3);
    }
    /// No even spacing: shifted against itself by any distance the water must not line up, and wet and dry stretches must both occur.
    #[test]
    fn pools_show_no_pattern() {
        let wet: Vec<f32> = (0..1280).map(|i| (-30..=30).filter(|j| depth(*j as f32 * 0.25, i as f32 * 0.5, 7.5, 1.0) > 0.0).count() as f32 / 61.0).collect();
        let mean = wet.iter().sum::<f32>() / 1280.0;
        let like = |k: usize| (0..1280).map(|i| (wet[i] - mean) * (wet[(i + k) % 1280] - mean)).sum::<f32>();
        let worst = (30..640).map(|k| like(k) / like(0)).fold(0.0f32, f32::max);
        let per: Vec<f32> = wet.chunks(40).map(|c| c.iter().sum::<f32>() / 40.0).collect();
        println!("share {mean:.3}, likeness {worst:.2}, 20 m stretches {:?}", per.iter().map(|x| (x * 100.0) as i32).collect::<Vec<_>>());
        assert!(worst < 0.45, "{worst}");
        assert!(per.iter().filter(|x| **x < 0.06).count() >= 3 && per.iter().any(|x| *x > 0.3));
    }
}
