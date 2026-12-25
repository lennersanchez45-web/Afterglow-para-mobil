// Clear-sky radiance table (azimuth from the sun x elevation), solved every frame from the two CPU tables.
@group(0) @binding(0) var<uniform> F: Frame;
@group(0) @binding(1) var t_tr: texture_2d<f32>;
@group(0) @binding(2) var t_ms: texture_2d<f32>;
@group(0) @binding(3) var s_lin: sampler;
const RG = 6360.; const RT = 6460.;
fn hit(r: f32, mu: f32, rad: f32) -> f32 { let d = r * r * (mu * mu - 1.) + rad * rad; if (d < 0.) { return -1.; } let s = sqrt(d); let a = -r * mu - s; return select(-r * mu + s, a, a > 0.); }
fn trans(r: f32, mu: f32) -> vec3f { let hz = -sqrt(max(1. - sq(RG / max(r, RG)), 0.)); let vis = sat((mu - hz) / .0093 + .5); let u = select(.35 + .65 * sqrt(max(mu, 0.)), .35 * (1. - sqrt(min(-mu / .25, 1.))), mu < 0.); return textureSampleLevel(t_tr, s_lin, vec2f(u, sqrt(max(r - RG, 0.) / 100.)), 0.).rgb * vis; }
@vertex fn vs(@builtin(vertex_index) i: u32) -> @builtin(position) vec4f { return vec4f(f32((i << 1u) & 2u) * 2. - 1., 1. - f32(i & 2u) * 2., 0., 1.); }
@fragment fn fs(@builtin(position) p: vec4f) -> @location(0) vec4f {
  let uv = p.xy / vec2f(256., 128.); let t = 1. - 2. * uv.y; let e = sign(t) * t * t * PI * .5; let a = uv.x * PI; let se = F.sun.y; let ce = sqrt(max(1. - se * se, 0.)); let sun = vec3f(ce, se, 0.); let d = vec3f(cos(e) * cos(a), sin(e), cos(e) * sin(a));
  let r = RG + .2; var len = hit(r, d.y, RG); if (len < 0.) { len = hit(r, d.y, RT); } let mu = dot(d, sun); let g = .80; let pr = 3. / (16. * PI) * (1. + mu * mu); let pm = 3. / (8. * PI) * (1. - g * g) * (1. + mu * mu) / ((2. + g * g) * pow(1. + g * g - 2. * g * mu, 1.5)); var tr = vec3f(1.); var l = vec3f(0.); var t0 = 0.;
  for (var k = 0; k < 32; k++) { let t1 = len * sq(f32(k + 1) / 32.); let dt = t1 - t0; let tt = (t0 + t1) * .5; t0 = t1; let x = vec3f(0., r, 0.) + d * tt; let rr = length(x); let h = max(rr - RG, 0.); let sr = vec3f(5.802e-3, 13.558e-3, 33.1e-3) * exp(-h / 8.); let dm = exp(-h / 1.2); let ext = sr + 5.8e-3 * dm + vec3f(.65e-3, 1.881e-3, .085e-3) * max(0., 1. - abs(h - 25.) / 15.); let st = exp(-ext * dt); let ms = dot(x, sun) / rr;
    let s = (sr * pr + 5.2e-3 * dm * pm) * trans(rr, ms) + (sr + 5.2e-3 * dm) * textureSampleLevel(t_ms, s_lin, vec2f((ms + .5) / 1.5, h / 100.), 0.).rgb; l += tr * s * (1. - st) / max(ext, vec3f(1e-7)); tr *= st; }
  return vec4f(l, 1.);
}
