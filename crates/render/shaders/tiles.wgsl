// Which lamps really reach the surfaces in each small tile of the picture. The processor only knows where a lamp's sphere falls on
// the screen; here the box around everything visible in the tile is measured, and lamps that end short of it are struck off.
@group(0) @binding(0) var<uniform> F: Frame;
@group(0) @binding(1) var t_half: texture_2d<f32>;
struct Lamp { p: vec4f, c: vec4f }
@group(0) @binding(2) var<storage, read> L: array<Lamp>;
@group(0) @binding(3) var<storage, read> LT: array<vec2u>;
@group(0) @binding(4) var<storage, read_write> O: array<vec2u>;
fn near_at(uv: vec2f) -> vec3f { let q = F.inv_vp * vec4f(uv * vec2f(2., -2.) + vec2f(-1., 1.), 1., 1.); return q.xyz / q.w - F.cam.xyz; }
@compute @workgroup_size(8, 8) fn main(@builtin(global_invocation_id) id: vec3u) {
  if (any(id.xy >= FINE)) { return; } let sz = vec2f(textureDimensions(t_half)); let u0 = vec2f(id.xy) / vec2f(FINE); let u1 = vec2f(id.xy + 1u) / vec2f(FINE); let m = vec2i(sz) - 1;
  let at = id.y * FINE.x + id.x;
  let mid = (vec2f(id.xy) + .5) / vec2f(FINE); let e = .5 / vec2f(FINE);
  // The coarse tiles do not line up with the small ones, so look at all four corners.
  let src = LT[tile_at(mid - e)] | LT[tile_at(mid + e * .999)] | LT[tile_at(mid + vec2f(e.x, -e.y) * .999)] | LT[tile_at(mid + vec2f(-e.x, e.y) * .999)];
  if (all(src == vec2u(0u))) { O[at] = vec2u(0u); return; }
  // Every half-size pixel counts, and one more all round for the pixels between them.
  let a = clamp(vec2i(floor(u0 * sz)) - 1, vec2i(0), m); let b = clamp(vec2i(ceil(u1 * sz)) + 1, vec2i(0), m); var lo = 1e9; var hi = 0.;
  for (var y = a.y; y <= b.y; y++) { for (var x = a.x; x <= b.x; x++) { let z = textureLoad(t_half, vec2i(x, y), 0).r; if (z > 0.) { lo = min(lo, z); hi = max(hi, z); } } }
  if (hi <= 0.) { O[at] = vec2u(0u); return; }
  // Slivers thinner than two pixels can fall between the samples: leave some room in depth.
  lo *= .97; hi *= 1.03; var mn = vec3f(1e9); var mx = vec3f(-1e9);
  for (var i = 0; i < 4; i++) { let d = near_at(mix(u0, u1, vec2f(f32(i & 1), f32(i >> 1u)))); for (var k = 0; k < 2; k++) { let p = F.cam.xyz + d / select(lo, hi, k == 1); mn = min(mn, p); mx = max(mx, p); } }
  var r = vec2u(0u); for (var h = 0u; h < 2u; h++) { var bits = src[h]; while (bits != 0u) { let k = firstTrailingBit(bits); bits &= bits - 1u; let l = L[h * 32u + k].p; let q = clamp(l.xyz, mn, mx) - l.xyz; if (dot(q, q) < l.w * l.w) { r[h] |= 1u << k; } } }
  O[at] = r;
}
