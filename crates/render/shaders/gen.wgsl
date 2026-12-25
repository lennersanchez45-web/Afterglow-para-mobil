// Start-up synthesis of the tiling noise every other shader leans on.
@group(0) @binding(2) var o_noise: texture_storage_2d<rgba8unorm, write>;
fn h2(p: vec2i, s: u32) -> vec2f { var x = (u32(p.x) * 1597334677u) ^ (u32(p.y) * 3812015801u) ^ (s * 2798796415u); x = (x ^ (x >> 15u)) * 2246822519u; x ^= x >> 13u; let y = x * 3266489917u; return vec2f(f32(x & 0xffffu), f32((y >> 16u) & 0xffffu)) / 65535.; }
fn wrap(p: vec2i, n: i32) -> vec2i { return ((p % n) + n) % n; }
fn vn(uv: vec2f, n: i32, s: u32) -> f32 { let p = uv * f32(n); let i = vec2i(floor(p)); let f = fract(p); let u = f * f * f * (f * (f * 6. - 15.) + 10.); let a = h2(wrap(i, n), s).x; let b = h2(wrap(i + vec2i(1, 0), n), s).x; let c = h2(wrap(i + vec2i(0, 1), n), s).x; let d = h2(wrap(i + vec2i(1, 1), n), s).x; return mix(mix(a, b, u.x), mix(c, d, u.x), u.y); }
fn fbm(uv: vec2f, n0: i32, oct: i32, s: u32) -> f32 { var a = .5; var r = 0.; var t = 0.; var n = n0; for (var i = 0; i < oct; i++) { r += a * vn(uv, n, s + u32(i)); t += a; a *= .5; n *= 2; } return r / t; }
// nearest, second nearest distance, and cell id
fn vor(uv: vec2f, n: i32, s: u32) -> vec3f { let p = uv * f32(n); let i = vec2i(floor(p)); var d1 = 9.; var d2 = 9.; var id = 0.; for (var y = -1; y <= 1; y++) { for (var x = -1; x <= 1; x++) { let c = i + vec2i(x, y); let q = h2(wrap(c, n), s); let r = vec2f(c) + q - p; let d = dot(r, r); if (d < d1) { d2 = d1; d1 = d; id = h2(wrap(c, n), s + 9u).y; } else if (d < d2) { d2 = d; } } } return vec3f(sqrt(d1), sqrt(d2), id); }
fn sat(x: f32) -> f32 { return clamp(x, 0., 1.); }
@compute @workgroup_size(8, 8) fn noise(@builtin(global_invocation_id) id: vec3u) {
  let uv = (vec2f(id.xy) + .5) / vec2f(textureDimensions(o_noise)); let v = vor(uv, 12, 101u);
  let c = fbm(uv + .05 * vec2f(fbm(uv, 4, 4, 111u), fbm(uv, 4, 4, 113u)), 4, 7, 103u); textureStore(o_noise, id.xy, vec4f(c, fbm(uv, 8, 6, 107u), 1. - sat(v.x), h2(vec2i(id.xy), 5u).x));
}
