//! Model packs for the road: the same bytes in an order that zips well. `fold` before zipping (tools), `unfold` after unzipping (the browser).
//! What comes out is what went in, bit for bit. "AGP3" keeps the head of "AGP2" (16 bytes, 48 per mesh); then, mesh by mesh, each kind of value of
//! all its corners together, after one byte that names the order, and the triangle list.
/// Where a kind of value sits in the 32 bytes of a corner: place, direction, two sets of four bytes, texture place.
const KINDS: [(usize, usize); 5] = [(0, 12), (12, 4), (16, 4), (20, 4), (24, 8)];
/// As they are; all first bytes, then all second bytes; the same with the change from corner to corner; the change of whole 32-bit numbers.
pub const ORDERS: u8 = 4;

fn u(b: &[u8], o: usize) -> u32 { u32::from_le_bytes(b[o..o + 4].try_into().unwrap()) }
fn zig(d: u32) -> u32 { (d << 1) ^ ((d as i32 >> 31) as u32) }
fn zag(z: u32) -> u32 { (z >> 1) ^ (z & 1).wrapping_neg() }

/// One kind of value (`at`, `len` within the corner) of all corners in `v`, in the given order.
fn lay(v: &[u8], (at, len): (usize, usize), order: u8) -> Vec<u8> {
    let n = v.len() / 32;
    let b = |i: usize, k: usize| v[i * 32 + at + k];
    match order {
        0 => (0..n).flat_map(|i| (0..len).map(move |k| b(i, k))).collect(),
        1 => (0..len).flat_map(|k| (0..n).map(move |i| b(i, k))).collect(),
        2 => (0..len).flat_map(|k| (0..n).map(move |i| b(i, k).wrapping_sub(if i > 0 { b(i - 1, k) } else { 0 }))).collect(),
        _ => {
            let mut o = vec![0; n * len];
            for w in 0..len / 4 { let mut was = 0; for i in 0..n {
                let x = u(v, i * 32 + at + w * 4);
                for (k, y) in zig(x.wrapping_sub(was)).to_le_bytes().into_iter().enumerate() { o[(w * 4 + k) * n + i] = y; }
                was = x;
            } }
            o
        }
    }
}
fn put(v: &mut [u8], (at, len): (usize, usize), order: u8, s: &[u8]) {
    let n = v.len() / 32;
    match order {
        0 => for (c, x) in v.chunks_exact_mut(32).zip(s.chunks_exact(len)) { c[at..at + len].copy_from_slice(x); },
        1 => for k in 0..len { for (c, x) in v.chunks_exact_mut(32).zip(&s[k * n..]) { c[at + k] = *x; } },
        2 => for k in 0..len { let mut was = 0u8; for (c, x) in v.chunks_exact_mut(32).zip(&s[k * n..]) { was = was.wrapping_add(*x); c[at + k] = was; } },
        3 => for w in 0..len / 4 {
            let p = [0, 1, 2, 3].map(|k| &s[(w * 4 + k) * n..(w * 4 + k + 1) * n]);
            let mut was = 0u32;
            for (i, c) in v.chunks_exact_mut(32).enumerate() { was = was.wrapping_add(zag(u32::from_le_bytes([p[0][i], p[1][i], p[2][i], p[3][i]]))); c[at + w * 4..at + w * 4 + 4].copy_from_slice(&was.to_le_bytes()); }
        },
        _ => panic!("model pack order {order}"),
    }
}

/// `cost`: how long some bytes are once zipped; the shortest order wins.
pub fn fold(b: &[u8], cost: &dyn Fn(&[u8]) -> usize) -> Vec<u8> {
    assert_eq!(&b[..4], b"AGP2", "mesh pack version");
    let head = 16 + u(b, 4) as usize * 48;
    let (mut v, mut t) = (head, head + u(b, 8) as usize);
    let mut o = b[..head].to_vec();
    o[3] = b'3';
    for m in (16..head).step_by(48) {
        let (vn, tn) = (u(b, m + 16) as usize * 32, u(b, m + 20) as usize);
        for k in KINDS {
            let (order, best) = (0..ORDERS).map(|q| (q, lay(&b[v..v + vn], k, q))).min_by_key(|(_, x)| cost(x)).unwrap();
            o.push(order); o.extend(best);
        }
        // Corners are mostly numbered in the order they are first used: what is kept is how far behind the next new one each number lies.
        let mut next = 0u32;
        let far: Vec<[u8; 4]> = (0..tn).map(|i| { let x = u(b, t + i * 4); let d = next.wrapping_sub(x); next = next.max(x.wrapping_add(1)); d.to_le_bytes() }).collect();
        for k in 0..4 { o.extend(far.iter().map(|d| d[k])); }
        (v, t) = (v + vn, t + tn * 4);
    }
    assert!(t == b.len() && o.len() == b.len() + u(b, 4) as usize * KINDS.len());
    o
}
pub fn unfold(b: &[u8]) -> Vec<u8> {
    if &b[..4] == b"AGP2" { return b.to_vec(); }
    assert_eq!(&b[..4], b"AGP3", "mesh pack version");
    let n = u(b, 4) as usize;
    let head = 16 + n * 48;
    let (mut s, mut v, mut t) = (head, head, head + u(b, 8) as usize);
    let mut o = vec![0; b.len() - n * KINDS.len()];
    o[..head].copy_from_slice(&b[..head]);
    o[3] = b'2';
    for m in (16..head).step_by(48) {
        let (vn, tn) = (u(b, m + 16) as usize, u(b, m + 20) as usize);
        for k in KINDS { put(&mut o[v..v + vn * 32], k, b[s], &b[s + 1..s + 1 + vn * k.1]); s += 1 + vn * k.1; }
        let p = [0, 1, 2, 3].map(|k| &b[s + k * tn..s + (k + 1) * tn]);
        let mut next = 0u32;
        for (i, c) in o[t..t + tn * 4].chunks_exact_mut(4).enumerate() {
            let x = next.wrapping_sub(u32::from_le_bytes([p[0][i], p[1][i], p[2][i], p[3][i]]));
            next = next.max(x.wrapping_add(1));
            c.copy_from_slice(&x.to_le_bytes());
        }
        (s, v, t) = (s + tn * 4, v + vn * 32, t + tn * 4);
    }
    o
}

#[test]
fn comes_out_as_it_went_in() {
    // Two meshes of noise, corners out of order, the highest number there is, an empty one: nothing a real model has, everything the format allows.
    let mut r = 1u32;
    let mut dice = || { r ^= r << 13; r ^= r >> 17; r ^= r << 5; r };
    let sizes = [(50u32, 90u32), (0, 0), (7, 12)];
    let mut b = b"AGP2".to_vec();
    b.extend([3, 57 * 32, 0].iter().flat_map(|x: &u32| x.to_le_bytes()));
    for (v, t) in sizes { b.extend([65; 16]); b.extend(v.to_le_bytes()); b.extend(t.to_le_bytes()); b.extend([7; 24]); }
    for _ in 0..57 * 8 { b.extend(dice().to_le_bytes()); }
    for (v, t) in sizes { for i in 0..t { b.extend((if i == 5 { u32::MAX } else { dice() % v }).to_le_bytes()); } }
    for want in 0..ORDERS as usize {
        // A cost that makes each order win in turn.
        let turn = std::cell::Cell::new(0);
        let f = fold(&b, &|_| { let k = turn.get(); turn.set(k + 1); (k % ORDERS as usize != want) as usize });
        assert!(f[..4] == *b"AGP3" && f[16 + 3 * 48] as usize == want);
        assert!(unfold(&f) == b, "order {want}");
    }
    assert!(unfold(&b) == b);
}
