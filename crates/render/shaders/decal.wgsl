// Rubber laid on the road: streaked along the slide, heaviest under the tyre's shoulders, broken where the tyre skipped,
// a little shinier than the asphalt it fills.
@group(0) @binding(0) var<uniform> F: Frame;
@group(0) @binding(1) var t_noise: texture_2d<f32>;
@group(0) @binding(2) var s_rep: sampler;
struct V { @builtin(position) p: vec4f, @location(0) a: vec4f }
@vertex fn vs(@location(0) p: vec4f, @location(1) a: vec4f) -> V { var q = p.xyz - F.origin.xyz; let e = F.cam.xyz - q; let d = length(e); q += e / d * (.012 + d * .0016); return V(F.vp * vec4f(q, 1.), vec4f(p.w, a.xyz)); }
struct O { @location(0) a: vec4f, @location(1) n: vec4f, @location(2) m: vec4f, @location(3) v: vec2f }
@fragment fn fs(v: V) -> O {
  let x = v.a.x; let s = v.a.y; let al = v.a.z; let ax = abs(x); let sd = v.a.w;
  let fine = textureSample(t_noise, s_rep, vec2f(x * .21 + sd, s * .035)).r; let line = textureSample(t_noise, s_rep, vec2f(x * .75 + sd * 3., s * .012)).g; let grit = textureSample(t_noise, s_rep, vec2f(x * .12, s * .9)).b; let skip = textureSample(t_noise, s_rep, vec2f(sd * 5., s * .11)).g;
  let edge = smoothstep(1., .80, ax + (fine - .5) * .30); let shoulder = mix(.62, 1.15, smoothstep(.25, .78, ax)); let tread = mix(1., smoothstep(.10, .30, abs(fract((x * .5 + .5) * 4.) - .5) * 2.), .38 * (1. - al * .6));
  let body = shoulder * tread * mix(.45, 1.2, line) * mix(.62, 1.1, fine) * mix(.72, 1.08, grit) * mix(.55, 1.05, smoothstep(.25, .55, skip)); let k = sat(edge * body * al * 1.1);
  return O(vec4f(.100, .094, .092, k), vec4f(0.), vec4f(.50, 0., 0., k * .75), vec2f(0.));
}
