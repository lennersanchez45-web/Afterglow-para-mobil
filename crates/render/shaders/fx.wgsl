// Lit, soft particles: tyre smoke, exhaust flame, sparks, rain, embers, leaves, fireworks.
struct Pt { p: vec4f, v: vec4f, c: vec4f, k: vec4f, e: vec4f, m: vec4f } // pos+size | velocity+stretch (smoke: light that reaches it) | colour | kind, rotation, age 0..1, seed | smoke: how far it is drawn out, stage of decay | its velocity, inner turn
@group(0) @binding(0) var<uniform> F: Frame;
@group(0) @binding(1) var<storage, read> Q: array<Pt>;
@group(0) @binding(2) var t_noise: texture_2d<f32>;
@group(0) @binding(3) var s_rep: sampler;
@group(0) @binding(4) var t_depth: texture_depth_2d;
@group(0) @binding(5) var t_shadow: texture_depth_2d_array;
@group(0) @binding(6) var s_cmp: sampler_comparison;
@group(0) @binding(7) var t_sh0: texture_3d<f32>;
@group(0) @binding(8) var t_sh1: texture_3d<f32>;
@group(0) @binding(9) var t_sh2: texture_3d<f32>;
struct Lamp { p: vec4f, c: vec4f }
@group(0) @binding(10) var<storage, read> L: array<Lamp>;
@group(0) @binding(11) var t_puff: texture_2d_array<f32>;
@group(0) @binding(12) var s_lin: sampler;
@group(0) @binding(13) var t_soft: texture_2d<f32>;  // the smoke layer, half size
@group(0) @binding(14) var t_softd: texture_2d<f32>; // how far away it is, weighted by opacity
// Height of a churning film of water, stretched along its path.
fn sheet(u: vec2f, sd: f32, age: f32) -> f32 { let a = textureSampleLevel(t_noise, s_rep, u * vec2f(.17, .10) + sd * 7.3, 0.); let b = textureSampleLevel(t_noise, s_rep, u * vec2f(.62, .30) + vec2f(sd * 3.1, sd * 5.7 + age * .10) + a.rg * .10, 0.); return a.r * .62 + b.g * .46 + b.b * .16; }
// What a clear wet surface mirrors: sky above, road below, and the sun as hard glints. w is how much it mirrors.
fn wet_light(N: vec3f, V: vec3f, sun: vec3f, up: vec3f, dn: vec3f) -> vec4f { let nv = sat(dot(N, V)); let fr = .02 + .98 * pow(1. - nv, 5.); let R = reflect(-V, N); let H = normalize(V + F.light.xyz); return vec4f(mix(dn, up, smoothstep(-.3, .5, R.y)) / PI * 1.5 * fr + sun * (pow(sat(dot(N, H)), 260.) * 2.2 + pow(sat(dot(N, H)), 40.) * .10), fr); }
struct VO { @builtin(position) pos: vec4f, @location(0) uv: vec2f, @location(1) @interpolate(flat) i: u32, @location(2) w: vec3f, @location(3) @interpolate(flat) sun: vec3f, @location(4) @interpolate(flat) amb_up: vec3f, @location(5) @interpolate(flat) amb_dn: vec3f, @location(6) @interpolate(flat) ls: vec3f, @location(7) @interpolate(flat) lu: vec3f, @location(8) @interpolate(flat) lp: vec3f, @location(9) @interpolate(flat) ld: vec3f, @location(10) @interpolate(flat) sv: vec2f }
fn sun_at(p: vec3f) -> f32 { for (var c = 0; c < 3; c++) { let q = F.shadow[c] * vec4f(p, 1.); let uv = q.xy * vec2f(.5, -.5) + .5; if (all(uv > vec2f(.01)) && all(uv < vec2f(.99)) && q.z < 1.) { return textureSampleCompareLevel(t_shadow, s_cmp, uv, c, q.z + .001); } } return 1.; }
@vertex fn vs(@builtin(vertex_index) vi: u32, @builtin(instance_index) i: u32) -> VO {
  var q = Q[i]; q.p = vec4f(q.p.xyz - F.origin.xyz, q.p.w); let c = vec2f(f32(vi & 1u), f32(vi >> 1u)) * 2. - 1.; let kind = u32(q.k.x + .5); let f = normalize(F.cam.xyz - q.p.xyz); var r = normalize(cross(vec3f(0., 1., 0.), f)); var u = cross(f, r); var o: VO; var w: vec3f;
  if (kind == 0u) { // smoke: an ellipse drawn out along its own path; the picture inside turns freely
    let ex = q.e.xyz - f * dot(q.e.xyz, f); let l = length(ex); if (l > 1e-3) { u = ex / l; r = cross(u, f); } w = q.p.xyz + r * c.x * q.p.w + u * c.y * (q.p.w + l);
    let c1 = F.vp_nj * vec4f(q.p.xyz, 1.); let c0 = F.prev_vp * vec4f(q.p.xyz - q.m.xyz * F.counts.w, 1.); if (c1.w > .2 && c0.w > .2) { o.sv = (c1.xy / c1.w - c0.xy / c0.w) * vec2f(.5, -.5); }
  } else if (q.v.w > 0.) { let a = normalize(q.v.xyz + vec3f(0., 1e-4, 0.)); r = normalize(cross(a, f)); w = q.p.xyz + r * c.x * q.p.w + a * c.y * (q.p.w + q.v.w); } else { let s = sin(q.k.y); let k = cos(q.k.y); w = q.p.xyz + (r * (c.x * k - c.y * s) + u * (c.x * s + c.y * k)) * q.p.w; }
  if (kind == 1u) { // a window onto the fire, standing just in front of it so nothing behind can cut it
    let k = i32(q.k.y); let m = fire_axis(k, .55); let rad = F.fire[k * 2].w * .66 + F.fire_b.w * 2.2; let g = normalize(F.cam.xyz - m); let a = normalize(cross(vec3f(0., 1., 0.), g)); w = m + g * rad + (a * c.x + cross(g, a) * c.y) * rad; }
  o.pos = F.vp * vec4f(w, 1.); o.uv = c; o.i = i; o.w = w;
  if (kind == 0u || kind >= 5u) { var s = 0.; for (var k = 0; k < 4; k++) { s += sun_at(q.p.xyz + (F.light.xyz * .3 + vec3f(f32(k & 1) - .5, f32(k >> 1u) * .6, .5 - f32(k & 1))) * q.p.w * .9); } o.sun = F.light_col.rgb * s * .25; let a = (q.p.xyz + F.origin.xyz + vec3f(0., .6, 0.)) / (vec3f(F.gi.w, F.gi.w * .8, F.gi.w) * GN); let s0 = textureSampleLevel(t_sh0, s_rep, a, 0.); let s1 = textureSampleLevel(t_sh1, s_rep, a, 0.); let s2 = textureSampleLevel(t_sh2, s_rep, a, 0.); let b = vec3f(s0.x, s1.x, s2.x) * .886; let g = vec3f(s0.z, s1.z, s2.z) * 1.023; var lp = vec3f(0.); var ld = vec3f(0.); for (var l = 0; l < i32(F.counts.x); l++) { let d = L[l].p.xyz - q.p.xyz; let r2 = dot(d, d); let R = L[l].p.w; if (r2 < R * R) { let e = L[l].c.rgb * sq(sat(1. - r2 / (R * R))) / (r2 + 1.) * .6; lp += e; ld += d / sqrt(r2 + .01) * lum(e); } } let tb = q.p.xyz - (F.car.xyz - F.car_fwd.xyz * 2.4 + vec3f(0., .7, 0.)); let te = (1. - F.car_up.w) * vec3f(1., .06, .02) * (.4 + 6. * F.car.w) * (.1 + F.weather.w) / (dot(tb, tb) + .8); lp += te; ld -= tb / sqrt(dot(tb, tb) + .01) * lum(te); o.amb_up = max(b + g, vec3f(0.)); o.amb_dn = max(b - g, vec3f(0.)); if (kind != 0u) { o.amb_up += lp; o.amb_dn += lp; } else {
    let s_ = sin(q.k.y); let c_ = cos(q.k.y); let ax = r * c_ - u * s_; let ay = r * s_ + u * c_; let to = mat3x3f(vec3f(ax.x, ay.x, f.x), vec3f(ax.y, ay.y, f.y), vec3f(ax.z, ay.z, f.z)); o.ls = to * F.light.xyz; o.lu = to * vec3f(0., 1., 0.); let dl = length(ld); o.ld = to * (ld / max(dl, 1e-5)) * sat(dl / max(lum(lp), 1e-5)); o.lp = lp; let mu = sat(dot(-f, F.light.xyz)); o.sun *= q.v.x * (.62 + 1.5 * pow(mu, 6.)); o.amb_up *= q.v.y; o.amb_dn *= mix(1., q.v.y, .5); } }
  return o;
}
// Smoke and mist go into their own half-size layer: they are soft anyway, and a cloud is dozens of sheets deep.
struct SO { @location(0) c: vec4f, @location(1) d: vec4f }
fn rot2(p: vec2f, a: f32) -> vec2f { let s = sin(a); let c = cos(a); return vec2f(p.x * c - p.y * s, p.x * s + p.y * c); }
@fragment fn fs_soft(v: VO) -> SO {
  let r = length(v.uv); if (r > 1.) { discard; }
  let q = Q[v.i]; let age = q.k.z; let sd = q.k.w; let zd = textureLoad(t_depth, min(big(vec2i(v.pos.xy), F.small.x), vec2i(F.res.xy) - 1), 0); let sw = F.cloud_dark.w / max(zd, 1e-6); let me = F.cloud_dark.w / v.pos.z; let soft = sat((sw - me) / max(q.p.w * .7, .04)); let pre = q.c.a * soft * smoothstep(1.2, 5.6, me); if (pre < .004) { discard; }
      // A baked volume that goes through its own ages: billow, broken billow, strands. Its inside keeps turning faster than its rim.
      let tu = rot2(v.uv, q.k.y + q.m.w * (1. - r * r)); let uv = tu * vec2f(.5, -.5) + .5; let k = clamp(q.e.w, 0., 1.999); let g0 = i32(k); let va = i32(sd * 3.999); let l0 = g0 * 4 + va; let l1 = min(g0 + 1, 2) * 4 + ((va + 1) & 3); let m = smoothstep(.15, .85, fract(k)); let P = mix(textureSampleLevel(t_puff, s_lin, uv, l0, 0.), textureSampleLevel(t_puff, s_lin, uv, l1, 0.), m);
      // Air eats into it: large bites first, then the frayed edge. The noise lives in the puff's own frame, sized by the puff, so big clouds do not get big pixels.
      let nu = tu * clamp(q.p.w, .25, 2.4); let er = textureSampleLevel(t_noise, s_rep, nu * .16 + vec2f(sd * 9.1, sd * 4.3 + age * .16), 0.); let fi = textureSampleLevel(t_noise, s_rep, nu * .55 + er.rg * .12 + vec2f(sd * 3.7, sd * 7.9 - age * .22), 0.);
      let cut = age * .60 + (1. - q.v.z) * .20; let dn = P.a * (1. + .75 * (er.g - .5) + .60 * (fi.b - .5)) - (1. - P.a) * .10; let a = smoothstep(cut * .85 + .02, cut * .85 + .55 + .40 * smoothstep(.35, 1.5, q.p.w), dn) * pre; // the bigger the cloud, the softer it ends if (a < .004) { discard; }
      let N = mix(textureSampleLevel(t_puff, s_lin, uv, l0 + 12, 0.), textureSampleLevel(t_puff, s_lin, uv, l1 + 12, 0.), m); let w = v.ls * v.ls; let sl = dot(select(N.rgb, P.rgb, v.ls > vec3f(0.)), w); let d = v.ld * v.ld; let ll = mix(dot(P.rgb + N.rgb, vec3f(1. / 6.)), dot(select(N.rgb, P.rgb, v.ld > vec3f(0.)), d) / max(d.x + d.y + d.z, 1e-3), length(v.ld)); let uu = v.lu * v.lu; let up = dot(select(N.rgb, P.rgb, v.lu > vec3f(0.)), uu); let dw = dot(select(P.rgb, N.rgb, v.lu > vec3f(0.)), uu);
      let li = v.sun / PI * sl * 1.75 + (v.amb_up * up + v.amb_dn * dw) / PI * .68 + v.lp / PI * ll * 1.6; return SO(vec4f(q.c.rgb * li * a, a), vec4f(min(me, 200.), v.sv, 1.) * a);
}
@vertex fn vs_lay(@builtin(vertex_index) i: u32) -> @builtin(position) vec4f { return vec4f(f32((i << 1u) & 2u) * 2. - 1., 1. - f32(i & 2u) * 2., 0., 1.); }
// Lays the smoke over the picture. Each pixel takes the neighbours that saw the same surface behind the smoke, so outlines stay crisp.
@fragment fn fs_lay(@builtin(position) pos: vec4f) -> @location(0) vec4f {
  let uv = pos.xy * F.res.zw; let q = (pos.xy - F.small.z) * F.small.y - .5; let i = vec2i(floor(q)); let f = q - floor(q); let hm = vec2i(textureDimensions(t_soft)) - 1; let a = textureLoad(t_soft, clamp(i, vec2i(0), hm), 0); let b = textureLoad(t_soft, clamp(i + vec2i(1, 0), vec2i(0), hm), 0); let c = textureLoad(t_soft, clamp(i + vec2i(0, 1), vec2i(0), hm), 0); let d = textureLoad(t_soft, clamp(i + 1, vec2i(0), hm), 0);
  if (a.a + b.a + c.a + d.a < .004) { discard; }
  let z = 1. / max(textureLoad(t_depth, vec2i(pos.xy), 0), 1e-6); let m = vec2i(F.res.xy) - 1; var w = vec4f((1. - f.x) * (1. - f.y), f.x * (1. - f.y), (1. - f.x) * f.y, f.x * f.y);
  for (var k = 0; k < 4; k++) { let zz = 1. / max(textureLoad(t_depth, clamp(big(i + vec2i(k & 1, k >> 1u), F.small.x), vec2i(0), m), 0), 1e-6); w[k] = (w[k] + .002) / (.03 + abs(z - zz) / min(z, zz)); }
  var o = (a * w.x + b * w.y + c * w.z + d * w.w) / (w.x + w.y + w.z + w.w);
  // The car is what the player steers by: smoke that drifts between it and the eye never closes up completely. Thin smoke is left alone.
  let h = F.inv_vp * vec4f(uv * vec2f(2., -2.) + vec2f(-1., 1.), .5, 1.); let ray = normalize(h.xyz / h.w - F.cam.xyz); let e = F.car.xyz + vec3f(0., .65, 0.) - F.cam.xyz; let t = dot(e, ray); let ds = e - ray * t; let me = textureSampleLevel(t_softd, s_lin, uv, 0.); if (t > 0. && me.a > .001) { let g = exp(-dot(ds, ds) * .34) * smoothstep(1.5, -.5, me.r / me.a - t); o *= 1. - .46 * g * o.a; }
  return o;
}
/// How much of something at distance `me` still shows through the smoke in front of it.
fn through(pos: vec2f, me: f32) -> f32 { let uv = pos * F.res.zw; let a = textureSampleLevel(t_soft, s_lin, uv, 0.).a; if (a < .01) { return 1.; } let d = textureSampleLevel(t_softd, s_lin, uv, 0.).r / a; return 1. - a * smoothstep(-.35, .35, me - d); }
@fragment fn fs(v: VO) -> @location(0) vec4f {
  if (u32(Q[v.i].k.x + .5) == 1u) { let e = v.w - F.cam.xyz; let d = normalize(e); let z = textureLoad(t_depth, vec2i(v.pos.xy), 0); let near = F.cloud_dark.w / v.pos.z; let far = length(e) / near * F.cloud_dark.w / max(z, 1e-6); let c = fire_ray(F.cam.xyz, d, far, 22, ign(v.pos.xy, F.origin.w)); if (c.a <= 0.) { discard; } let t = through(v.pos.xy, near + .4); return vec4f(c.rgb * pow(t, .55), c.a * .35 * t); } // fire is bright enough to glow through thin smoke
  let c = sharp(v); return c * through(v.pos.xy, F.cloud_dark.w / v.pos.z); }
fn sharp(v: VO) -> vec4f {
  let q = Q[v.i]; let kind = u32(q.k.x + .5); let r = length(v.uv); let age = q.k.z; let sd = q.k.w; let zd = textureLoad(t_depth, vec2i(v.pos.xy), 0); let sw = F.cloud_dark.w / max(zd, 1e-6); let me = F.cloud_dark.w / v.pos.z; let soft = sat((sw - me) / max(q.p.w * .7, .04));
  switch kind {
    case 2u: { let e = smoothstep(1., 0., abs(v.uv.x)) * smoothstep(1., .2, abs(v.uv.y)); return vec4f(q.c.rgb * e * e * q.c.a, 0.); }
    case 3u: { let e = (1. - abs(v.uv.x)) * smoothstep(1., .3, abs(v.uv.y)) * soft; let a = e * q.c.a; return vec4f(q.c.rgb * a, a * .4); }
    case 4u: { let e = exp(-r * r * 5.) - .0067; return vec4f(q.c.rgb * max(e, 0.) * q.c.a * soft, 0.); }
    case 6u: { // a torn sheet of water: clear in the middle, bright where it folds and along its ragged rims
      if (r > 1.) { discard; } let h0 = sheet(v.uv, sd, age); let e = .035; let g = vec2f(h0 - sheet(v.uv + vec2f(e, 0.), sd, age), h0 - sheet(v.uv + vec2f(0., e), sd, age)) / e;
      let x = h0 - (.60 + age * .42) + (1. - r) * .34; let near = smoothstep(.9, 3.0, me); let m = smoothstep(0., .05, x) * smoothstep(1., .82, r) * soft * near * q.c.a; if (m < .004) { discard; }
      let V = normalize(F.cam.xyz - v.w); let X = normalize(cross(vec3f(0., 1., 0.), V)); let U = cross(V, X); let N = normalize(V + (X * g.x + U * g.y) * .55); let W = wet_light(N, V, v.sun, v.amb_up, v.amb_dn);
      let foam = sat(smoothstep(.16, .02, x) * .75 + smoothstep(.55, 1.5, length(g)) * .55 + age * .35); let mu = sat(dot(-V, F.light.xyz)); let g0 = mix(v.amb_dn, v.amb_up, .65) / PI; let gy = dot(g0, vec3f(.30, .50, .20)); /* every fold faces another lamp, so the colours of the street mix in it */ let di = v.sun / PI * (.30 + 4.2 * pow(mu, 6.)) + mix(vec3f(gy), g0, .55) * (.35 + 1.3 * smoothstep(.25, 1.5, length(g)) * sat(.55 + .45 * N.y));
      let a = sat(m * (.07 + .46 * foam + W.w)); return vec4f(W.rgb * m + di * vec3f(.93, .97, 1.) * foam * .62 * m, a); }
    case 7u: { // a handful of drops, each a tiny lens showing the world upside down
      // Cells of a fixed size in metres, so a drop is a few millimetres to a centimetre across however large the splash is.
      let near = smoothstep(1.6, 4.2, me); let hs = vec2f(q.p.w, q.p.w + q.v.w); let G = max(floor(hs * 2. / vec2f(.036, .046)), vec2f(3.)); let cs = hs * 2. / G; let gp = (v.uv * .5 + .5) * G; let c = floor(gp); let h = hash21(c + sd * 91.); let h2 = hash21(c.yx * 1.7 + sd * 53. + 4.); let edge = length((c + .5) / G * 2. - 1.); if (h < .60 + age * .25 || edge > 1.05) { discard; }
      let R0 = (.0022 + .0105 * h2 * h2 * h2 * h2) * (1. - .30 * age); let R = max(R0, .8 * me / F.res.y); let thin = sq(R0 / R); let rr = vec2f(R, R * 1.22); let d = ((fract(gp) - .5) * cs - (vec2f(h2, fract(h * 7.3)) - .5) * max(cs - 2. * rr, vec2f(0.)) * .9) / rr; let d2 = dot(d, d); if (d2 > 1.) { discard; }
      let V = normalize(F.cam.xyz - v.w); let X = normalize(cross(vec3f(0., 1., 0.), V)); let U = cross(V, X); let N = normalize(X * d.x + U * d.y + V * sqrt(1. - d2)); let W = wet_light(N, V, v.sun, v.amb_up, v.amb_dn); let mu = sat(dot(-V, F.light.xyz));
      // Clear water: the middle lets the scene through, the rim gathers the light from behind and below.
      let rim = smoothstep(.25, .95, d2); let lens = (mix(v.amb_up, v.amb_dn, smoothstep(-.7, .7, N.y)) / PI * 1.3 + v.sun / PI * (.12 + 5. * pow(mu, 5.))) * (.12 + .60 * rim); let gl = pow(sat(dot(N, normalize(V + vec3f(0., 1.1, 0.)))), 90.) * v.amb_up * 1.6; let a = smoothstep(1., .80, d2) * q.c.a * soft * near * thin; return vec4f((lens + W.rgb + gl) * a, a * (.10 + .42 * rim)); }
    default: { // a maple leaf, tumbling: five pointed lobes on a stalk, seen now flat, now edge on
      let near = smoothstep(1.8, 3.6, me); let turn = cos(q.k.y * 1.7 + sd * 40.); let p = vec2f(v.uv.x / max(abs(turn), .16), v.uv.y + .12); let l = length(p); let an = atan2(p.x, p.y); let k = abs(fract(an / 1.18 + .5) - .5) * 2.; let lobe = mix(.92, .46, pow(k, .85)) * mix(1., .55, smoothstep(1.5, 2.9, abs(an))) * (1. + .10 * sin(an * 23.)); let stalk = step(abs(p.x), .045) * step(p.y, 0.) * step(-.85, p.y);
      let px = fwidth(l) + .02; let m = max(smoothstep(px, -px, l - lobe), stalk) * near * q.c.a; if (m < .01) { discard; } let vein = smoothstep(.10, .0, k * l) * .35; let mu = sat(dot(normalize(v.w - F.cam.xyz), F.light.xyz));
      let li = (v.sun * (.30 + .45 * abs(turn) + 1.1 * mu * mu) + mix(v.amb_dn, v.amb_up, .6)) / PI; return vec4f(q.c.rgb * (.50 + vein * .7 + .4 * (sd - .5)) * li, 1.) * m; }
  }
}
