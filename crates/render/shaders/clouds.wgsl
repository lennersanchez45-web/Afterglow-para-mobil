// Ray-marched cumulus deck, stored as light amounts so colour can follow the sun instantly. One picture is one frozen moment,
// painted bit by bit out of sight over a couple of seconds.
// r = sunlight scattered, g = sky light scattered, b = transmittance, a = distance in km
@group(0) @binding(0) var<uniform> F: Frame;
@group(0) @binding(1) var t_vol: texture_3d<f32>;
@group(0) @binding(2) var t_noise: texture_2d<f32>;
@group(0) @binding(3) var s_rep: sampler;
struct Shot { size: vec4f, drift: vec4f, look: vec4f, light: vec4f } // target size, noise seed, how far the clouds part for a low sun, then drift, cover and light at that moment
@group(1) @binding(0) var<uniform> R: Shot;
const RG = 6360.; const LO = 1.15; const HI = 3.1;
@vertex fn vs(@builtin(vertex_index) i: u32) -> @builtin(position) vec4f { return vec4f(f32((i << 1u) & 2u) * 2. - 1., 1. - f32(i & 2u) * 2., 0., 1.); }
fn alt(p: vec3f) -> f32 { return length(p + vec3f(0., RG, 0.)) - RG; }
fn remap(x: f32, a: f32, b: f32) -> f32 { return sat((x - a) / (b - a)); }
fn dens(p: vec3f, h: f32, fine: bool) -> f32 { // km
  let z = (h - LO) / (HI - LO); if (z <= 0. || z >= 1.) { return 0.; }
  let w = p.xz + R.drift.xy; let m = textureSampleLevel(t_noise, s_rep, w / 46., 0.); let m2 = textureSampleLevel(t_noise, s_rep, w / 17. + .37, 0.);
  var cov = remap(m.r * .62 + m2.g * .38, .64 - .42 * R.look.x, .80 - .30 * R.look.x); if (cov <= 0.) { return 0.; }
  // Around a low sun the clouds stand apart, frayed at the edges, so it can be seen going down.
  if (R.size.w > .01) { let r = length(p.xz); let c = dot(p.xz, R.light.xz) / max(r * length(R.light.xz), 1e-3); cov *= 1. - R.size.w * smoothstep(.70 + .22 * m.g, .97, c) * smoothstep(3., 8., r); if (cov <= 0.) { return 0.; } }
  let top = mix(.28, 1., sq(cov)) ; let prof = smoothstep(0., .07, z) * (1. - smoothstep(top * .55, top, z)); let q = vec3f(w.x, p.y, w.y) ; let s = textureSampleLevel(t_vol, s_rep, q / 4.6 + vec3f(0., -R.drift.z * .02, 0.), 0.); var d = remap(s.r * prof, 1. - cov * .80, 1.);
  if (d <= 0.) { return 0.; }
  if (fine) { let e = textureSampleLevel(t_vol, s_rep, q / .92 + vec3f(R.drift.z * .015, -R.drift.z * .03, 0.), 0.); let f = e.g * .65 + e.b * .35; d = remap(d, mix(f, 1. - f, sat(z * 5.)) * .34, 1.); }
  return d * mix(.7, 1.6, z) * R.look.y * smoothstep(.06, .50, cov); // what is left of a dissolving cloud is a wisp, not a shard
}
@fragment fn fs(@builtin(position) pos: vec4f) -> @location(0) vec4f {
  let d = cloud_dir(pos.xy / R.size.xy); let mu = dot(d, R.light.xyz); let l = R.light.xyz; var sun = 0.; var amb = 0.; var tr = 1.; var dw = 0.; var ds = 0.;
  var ph = vec4f(0.); { var c = 1.; for (var k = 0; k < 4; k++) { ph[k] = mix(hg(mu, -.22 * c), hg(mu, .82 * c), .72); c *= .52; } }
  let t0 = shell(d, LO); let t1 = min(shell(d, HI), t0 + 16. + 14. * d.y); let N = 72; let j = ign(pos.xy, R.size.z); let dt = (t1 - t0) / f32(N);
  if (t0 < 95.) { for (var i = 0; i < N; i++) { let t = t0 + (f32(i) + j) * dt; let p = d * t; let h = alt(p); let q = dens(p, h, t < 45.); if (q <= 0.) { continue; }
      var od = 0.; var s0 = 0.; var s1 = .055; for (var k = 0; k < 6; k++) { if (k > 0) { s1 *= 2.05; } let x = p + l * (s0 + s1) * .5; od += dens(x, alt(x), k < 2) * (s1 - s0); s0 = s1; }
      let sg = 26.; let o = od * sg; var li = 0.; { let e = exp(-o * vec4f(1., .36, .1296, .046656)) * vec4f(1., .54, .2916, .157464); li = dot(e, ph); }
      li *= mix(1., 1. - exp(-(o + q * 8.) * 1.2), .38 * sat(.6 - mu * .5)); let z = sat((h - LO) / (HI - LO)); let st = exp(-q * sg * dt); let k = tr * (1. - st); sun += k * li * 4.2; amb += k * mix(.24, 1., sqrt(z)) * mix(.75, 1., exp(-q * 2.)); dw += k; ds += k * t; tr *= st; if (tr < .008) { tr = 0.; break; } } }
  let dist = select(60., ds / max(dw, 1e-4), dw > 1e-4);
  return vec4f(sun, amb, tr, dist);
}
