// Smoke marched once through a 3D billow and stored with the light each point receives from six sides, so the game can light it
// from any direction for the price of a texture lookup. Three ages of smoke, four shapes of each: fat rolling billows,
// the same coming apart, and the torn strands that are left at the end. No two have the same outline, and none is a ball.
@group(0) @binding(0) var t_vol: texture_3d<f32>;
@group(0) @binding(1) var s_rep: sampler;
@group(0) @binding(2) var<uniform> P: vec4f; // shape 0..3, age 0..2
@group(0) @binding(3) var o: texture_storage_2d_array<rgba8unorm, write>;
const SZ = 192.; const LAYERS = 12;
fn rnd(k: f32) -> f32 { return fract(sin(k * 12.9898 + P.x * 78.233 + 1.7) * 43758.5453); }
var<private> LB: array<vec4f, 5>;
fn lobes() { // a few unequal lumps thrown together off centre
  for (var i = 0; i < 5; i++) { let k = f32(i) * 7.; let a = rnd(k) * 6.2832; let d = sqrt(rnd(k + 1.)) * .46; let r = mix(.26, .50, rnd(k + 2.)) * select(1., 1.15, i == 0); LB[i] = vec4f(cos(a) * d, sin(a) * d, (rnd(k + 3.) - .5) * .6, r); }
}
fn dens(q: vec3f) -> f32 {
  let r = length(q); if (r > .98) { return 0.; } let s = P.x * vec3f(.37, .61, .23) + P.y * vec3f(.11, .29, .47);
  let a = textureSampleLevel(t_vol, s_rep, q * .17 + s, 0.); let rim = smoothstep(.98, .78, r);
  if (P.y > 1.5) { // strands: the noise is drawn out along a bent axis and only its ridges are kept
    let w = q + (a.rgb - .5) * vec3f(.9, .5, .7); let e = textureSampleLevel(t_vol, s_rep, w * vec3f(.62, .13, .55) + s.zxy, 0.); let g = textureSampleLevel(t_vol, s_rep, w * vec3f(1.3, .34, 1.2) + s.yzx, 0.);
    let ridge = 1. - abs(e.r * .6 + e.g * .4 + (g.g - .5) * .35 - .52) * 4.6; let hold = smoothstep(.30, .62, a.g * .6 + a.r * .5 - r * .16); return smoothstep(.12, .95, ridge) * hold * rim * .52;
  }
  let b = textureSampleLevel(t_vol, s_rep, q * .43 + s.zxy + a.rgb * .06, 0.); let c = textureSampleLevel(t_vol, s_rep, q * 1.05 + s.yzx, 0.);
  var f = 9.; for (var i = 0; i < 5; i++) { let d = length(q - LB[i].xyz) - LB[i].w; let h = sat1(.5 + .5 * (f - d) / .16); f = mix(f, d, h) - .16 * h * (1. - h); }
  let bil = a.r * .55 + b.g * .62 + c.b * .34; var sh = (bil - .78) * mix(.72, 1.15, P.y) - f * 1.05 - P.y * .10;
  // coming apart: hollows open up right through it
  sh -= P.y * smoothstep(.46, .30, b.r * .6 + a.g * .4) * .5;
  return smoothstep(.0, .20, sh) * rim * (.45 + 1.0 * c.g) * mix(1., .62, P.y);
}
fn sat1(x: f32) -> f32 { return clamp(x, 0., 1.); }
fn thick(q: vec3f, d: vec3f) -> f32 { var t = 0.; for (var i = 0; i < 6; i++) { t += dens(q + d * (.05 + f32(i) * .13)) * .13; } return .70 * exp(-t * 9.) + .30 * exp(-t * 2.); }
@compute @workgroup_size(8, 8) fn main(@builtin(global_invocation_id) id: vec3u) {
  lobes(); let u = (vec2f(id.xy) + .5) / SZ * 2. - 1.; var tr = 1.; var p = vec3f(0.); var n = vec3f(0.); let N = 32;
  if (dot(u, u) < .97) { for (var i = 0; i < N; i++) { let q = vec3f(u.x, -u.y, 1. - 2. * (f32(i) + .5) / f32(N)); let d = dens(q); if (d < .01) { continue; } let k = 1. - exp(-d * 9. * 2. / f32(N)); let w = tr * k; p += w * vec3f(thick(q, vec3f(1., 0., 0.)), thick(q, vec3f(0., 1., 0.)), thick(q, vec3f(0., 0., 1.))); n += w * vec3f(thick(q, vec3f(-1., 0., 0.)), thick(q, vec3f(0., -1., 0.)), thick(q, vec3f(0., 0., -1.))); tr *= 1. - k; if (tr < .01) { break; } } }
  let a = 1. - tr; let l = i32(P.x) + i32(P.y) * 4; textureStore(o, vec2i(id.xy), l, vec4f(p / max(a, 1e-3), a)); textureStore(o, vec2i(id.xy), l + LAYERS, vec4f(n / max(a, 1e-3), a));
}
