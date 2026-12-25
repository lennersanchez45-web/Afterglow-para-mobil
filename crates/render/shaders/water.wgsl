@group(0) @binding(0) var<uniform> F: Frame;
@group(0) @binding(3) var t_noise: texture_2d<f32>;
@group(0) @binding(4) var s_rep: sampler;
// A wedge of rings around the eye, finer nearby. It is moved by the longest waves for real; the rest live in the normals.
const NR = 170u; const NS = 72u;
struct VO { @builtin(position) pos: vec4f, @location(0) p: vec3f, @location(1) cur: vec3f, @location(2) prv: vec3f, @location(3) q: vec2f }
struct G { @location(0) a: vec4f, @location(1) n: vec4f, @location(2) m: vec4f, @location(3) v: vec2f }
// Bearing off the wind, wavelength, share of the height. Lengths and angles are chosen so the sum does not repeat in view.
const N = 12;
const WAVES = array<vec3f, 12>(vec3f(.10, 41., .30), vec3f(-.34, 27.3, .24), vec3f(.52, 18.1, .19), vec3f(-.12, 12.7, .130), vec3f(.83, 8.9, .092), vec3f(-.71, 6.1, .066), vec3f(.31, 4.35, .047), vec3f(-1.12, 3.05, .033), vec3f(1.24, 2.13, .023), vec3f(-.44, 1.47, .0155), vec3f(.67, 1.02, .0108), vec3f(-1.53, .71, .0072));
const WIND = .62;
fn sea() -> f32 { return F.cube_at[0].w; }
/// Waves come in sets: patches of stronger and weaker sea wander across the bay.
fn sets(q: vec2f, t: f32) -> vec4f { return textureSampleLevel(t_noise, s_rep, q / 410. + vec2f(t * .0021, -t * .0014), 1.) ; }
fn ray(uv: vec2f) -> vec3f { let q = F.inv_vp * vec4f(uv, .5, 1.); return normalize(q.xyz / q.w - F.cam.xyz); }
fn moved(q: vec2f, d: f32) -> vec3f {
  let t = F.cam.w; let g = sets(q, t); let S = sea(); var W = WAVES; var o = vec3f(0.); let far = 1. - smoothstep(160., 520., d);
  if (far > 0.) { for (var i = 0; i < 6; i++) { let w = W[i]; let a = WIND + w.x; let dr = vec2f(cos(a), sin(a)); let k = 2. * PI / w.y; let am = w.z * S * mix(.45, 1.45, g[i & 3]) * far; let ph = k * dot(dr, q) - sqrt(9.81 * k) * t + g[(i + 1) & 3] * 9.; o += vec3f(-dr.x * sin(ph) * .8, cos(ph), -dr.y * sin(ph) * .8) * am; } }
  return o;
}
@vertex fn vs(@builtin(vertex_index) i: u32) -> VO {
  let c = array<vec2u, 6>(vec2u(0u, 0u), vec2u(1u, 0u), vec2u(0u, 1u), vec2u(0u, 1u), vec2u(1u, 0u), vec2u(1u, 1u))[i % 6u]; let b = i / 6u; let ring = b / NS + c.y; let sec = b % NS + c.x;
  let l = ray(vec2f(-1., -1.)).xz; let r = ray(vec2f(1., -1.)).xz; let l2 = ray(vec2f(-1., 1.)).xz; let r2 = ray(vec2f(1., 1.)).xz; let f = normalize(normalize(l) + normalize(r) + normalize(l2) + normalize(r2)); let half = min(acos(clamp(min(min(dot(f, normalize(l)), dot(f, normalize(r))), min(dot(f, normalize(l2)), dot(f, normalize(r2)))), -1., 1.)) + .14, PI);
  let a = atan2(f.y, f.x) + (f32(sec) / f32(NS) * 2. - 1.) * half; let d = 1.2 * pow(6500. / 1.2, f32(ring) / f32(NR)); let q = F.cam.xz + vec2f(cos(a), sin(a)) * d; let w = q + F.origin.xz; let p = vec3f(q.x, 0., q.y) + moved(w, d);
  var o: VO; o.pos = F.vp * vec4f(p, 1.); o.p = p; o.q = q; o.cur = (F.vp_nj * vec4f(p, 1.)).xyw; o.prv = (F.prev_vp * vec4f(p, 1.)).xyw; return o;
}
fn fineh(p: vec2f, t: f32, gx: vec2f, gy: vec2f) -> f32 { return textureSampleGrad(t_noise, s_rep, p / 9.1 + vec2f(t * .031, t * .019), gx / 9.1, gy / 9.1).r + .55 * textureSampleGrad(t_noise, s_rep, p.yx / 4.3 + vec2f(-t * .047, t * .038), gx.yx / 4.3, gy.yx / 4.3).g; }
@fragment fn fs(v: VO) -> G {
  let a = v.q + F.origin.xz; let t = F.cam.w; let to = F.cam.xyz - v.p; let d = length(to); let V = to / d; let gx = dpdx(v.q); let gy = dpdy(v.q); let g = sets(a, t); let S = sea(); let gust = textureSampleLevel(t_noise, s_rep, a / 137. + vec2f(-t * .011, -t * .008), 1.);
  // Every wave the pixel can resolve bends the normal; the others are handed on as roughness, so the sea keeps its character out to the horizon.
  var sl = vec2f(0.); var va = 0.; var h = 0.; var W = WAVES;
  for (var i = 0; i < N; i++) { let w = W[i]; let an = WIND + w.x; let dr = vec2f(cos(an), sin(an)); let k = 2. * PI / w.y; let short = f32(i > 5); let am = w.z * S * mix(mix(.45, 1.45, g[i & 3]), mix(.25, 1.7, gust.r), short); let ph = k * dot(dr, a) - sqrt(9.81 * k) * t + g[(i + 1) & 3] * 9. + short * gust.g * 7.;
    let fx = k * dot(dr, gx); let fy = k * dot(dr, gy); let see = exp(-.30 * (fx * fx + fy * fy)); let s = am * k; let c = cos(ph); sl += dr * (sin(ph) * s * see * (1. + .55 * c)); va += s * s * .5 * (1. - see * see); h += c * am * see; }
  let e = max(.045, max(length(gx), length(gy)) * .7); let kr = mix(.055, .15, gust.r) * mix(.45, 1., sat(S * 1.4)) * (1. + F.weather.y * .8); let near = exp(-max(length(gx), length(gy)) * 1.6); let h0 = fineh(a, t, gx, gy);
  sl += vec2f(h0 - fineh(a + vec2f(e, 0.), t, gx, gy), h0 - fineh(a + vec2f(0., e), t, gx, gy)) / e * kr * near; va += .010 * mix(.4, 1.6, gust.r) * (1. - near * .85) * mix(.35, 1., sat(S));
  // Seen flat, only the faces turned towards the eye show: the sea mirrors sky from higher up than a plane would.
  let sg = sqrt(va); sl += normalize(V.xz + 1e-5) * sg * 1.05 * (1. - sat(V.y * 1.6)); let n = normalize(vec3f(sl.x, 1., sl.y));
  // Whitecaps where the water piles up, breaking into lace.
  let crest = h / max(S * .55, .05); let l1 = textureSampleGrad(t_noise, s_rep, a / 5.7 + vec2f(t * .02, 0.), gx / 5.7, gy / 5.7); let l2 = textureSampleGrad(t_noise, s_rep, a.yx / 1.9 + vec2f(0., t * .03), gx.yx / 1.9, gy.yx / 1.9); let lace = l1.r * .6 + l2.g * .4;
  let foam = smoothstep(.0, .22, crest * .34 + g.b * .55 + lace * .8 - mix(1.52, 1.02, sat((S - .55) * 1.2))) * smoothstep(.38, .58, lace) * .85 * (1. - .4 * smoothstep(300., 1500., d));
  let r = clamp(sqrt(sqrt(.00035 + 2. * va)), .05, .46);
  // Colour is what shines up from below: the land under the surface has already painted it, only foam covers it.
  var o: G; o.a = vec4f(sqrt(vec3f(.62, .66, .66)), foam); o.n = vec4f(oct_enc(n), 0., 1.); o.m = vec4f(mix(r, .7, foam), sat(crest * .5 + .5), 0., 6. / 255.); o.v = (v.cur.xy / v.cur.z - v.prv.xy / v.prv.z) * vec2f(.5, -.5); return o;
}
