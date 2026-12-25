// Tileable 3D cloud noise: Perlin-Worley shape in r, finer Worley detail in g, b, a.
@group(0) @binding(0) var o: texture_storage_3d<rgba8unorm, write>;
fn h3(p: vec3i, n: i32, s: u32) -> vec3f { let q = ((p % n) + n) % n; var x = (u32(q.x) * 1597334677u) ^ (u32(q.y) * 3812015801u) ^ (u32(q.z) * 2798796415u) ^ (s * 1103515245u); x = (x ^ (x >> 15u)) * 2246822519u; x ^= x >> 13u; let y = x * 3266489917u; let z = (y ^ (y >> 16u)) * 668265263u; return vec3f(f32(x & 0xffffu), f32((y >> 16u) & 0xffffu), f32((z >> 16u) & 0xffffu)) / 65535.; }
fn worley(p: vec3f, n: i32, s: u32) -> f32 { let q = p * f32(n); let i = vec3i(floor(q)); var d = 9.; for (var z = -1; z <= 1; z++) { for (var y = -1; y <= 1; y++) { for (var x = -1; x <= 1; x++) { let c = i + vec3i(x, y, z); let r = vec3f(c) + h3(c, n, s) - q; d = min(d, dot(r, r)); } } } return clamp(1. - sqrt(d), 0., 1.); }
fn grad(c: vec3i, f: vec3f, n: i32, s: u32) -> f32 { return dot(h3(c, n, s) * 2. - 1., f); }
fn perlin(p: vec3f, n: i32, s: u32) -> f32 { let q = p * f32(n); let i = vec3i(floor(q)); let f = fract(q); let u = f * f * f * (f * (f * 6. - 15.) + 10.); var r = 0.; for (var k = 0; k < 8; k++) { let o = vec3i(k & 1, (k >> 1) & 1, (k >> 2) & 1); let w = mix(1. - u, u, vec3f(o)); r += w.x * w.y * w.z * grad(i + o, f - vec3f(o), n, s); } return r; }
@compute @workgroup_size(4, 4, 4) fn main(@builtin(global_invocation_id) id: vec3u) {
  let p = (vec3f(id) + .5) / vec3f(textureDimensions(o)); var pf = 0.; var a = .5; var n = 4; for (var k = 0; k < 5; k++) { pf += perlin(p, n, u32(k) + 3u) * a; a *= .5; n *= 2; } pf = clamp(pf * 1.1 + .5, 0., 1.);
  let w4 = worley(p, 4, 11u); let w8 = worley(p, 8, 13u); let w16 = worley(p, 16, 17u); let w32 = worley(p, 32, 19u); let wf = w4 * .625 + w8 * .25 + w16 * .125; let pw = clamp((pf - (wf - 1.)) / (2. - wf) , 0., 1.) ; let s = mix(pw, clamp(wf + (pf - .5) * .6, 0., 1.), .5);
  textureStore(o, id, vec4f(s, w8 * .625 + w16 * .25 + w32 * .125, w16 * .7 + w32 * .3, pf));
}
