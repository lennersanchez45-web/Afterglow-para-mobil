// Image-based lighting: each level of the live HDR environment is the sharper one convolved with the reflection lobe
// (GGX) that takes it to its own roughness, so rough and polished materials all see a correctly blurred sky.
@group(0) @binding(0) var t: texture_2d<f32>;
@group(0) @binding(1) var s: sampler;
@group(0) @binding(2) var o: texture_storage_2d<rgba16float, write>;
fn radical(i: u32) -> f32 { return f32(reverseBits(i)) * 2.3283064365386963e-10; }
/// Lobe width still missing between two levels whose roughness is `m / k`.
fn step_alpha(m: f32, k: f32) -> f32 { let a = sq(min(m / k, 1.)); let b = sq(min((m - 1.) / k, 1.)); return sqrt(max(a * a - b * b, 1e-5)); }
fn lobe(i: u32, n: u32, a: f32, b: mat3x3f, d: vec3f) -> vec4f { let u = (f32(i) + .5) / f32(n); let ph = radical(i) * 2. * PI; let c = sqrt((1. - u) / (1. + (a * a - 1.) * u)); let q = sqrt(max(1. - c * c, 0.)); let h = b * vec3f(cos(ph) * q, sin(ph) * q, c); let l = 2. * dot(d, h) * h - d; return vec4f(l, sat(dot(l, d))); }
@compute @workgroup_size(8, 8) fn main(@builtin(global_invocation_id) id: vec3u) { if (all(id.xy < textureDimensions(o))) { textureStore(o, id.xy, level(vec2f(id.xy) + .5)); } }
fn level(p: vec2f) -> vec4f {
  let sz = vec2f(textureDimensions(t)); let out = max(floor(sz * .5), vec2f(1.)); let m = log2(1024. / sz.x) + 1.; let d = pano_dir(p / out); let b = basis(d); let a = step_alpha(m, 6.5); let N = select(24u, 40u, m > 2.5); var c = vec3f(0.); var w = 0.;
  for (var i = 0u; i < N; i++) { let l = lobe(i, N, a, b, d); if (l.w > 0.) { var u = pano_uv(l.xyz); u.y = clamp(u.y, .5 / sz.y, 1. - .5 / sz.y); c += min(textureSampleLevel(t, s, u, 0.).rgb, vec3f(60.)) * l.w; w += l.w; } } return vec4f(c / max(w, 1e-4), 1.);
}
