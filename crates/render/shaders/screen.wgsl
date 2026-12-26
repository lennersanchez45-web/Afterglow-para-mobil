// Half-resolution screen-space passes: ambient occlusion + near bounce, reflections, volumetric light.
@group(0) @binding(0) var<uniform> F: Frame;
@group(0) @binding(1) var t_depth: texture_depth_2d;
@group(0) @binding(2) var t_n: texture_2d<f32>;
@group(0) @binding(3) var t_m: texture_2d<f32>;
@group(0) @binding(4) var t_prev: texture_2d<f32>;
@group(0) @binding(5) var s_lin: sampler;
@group(0) @binding(6) var t_shadow: texture_depth_2d_array;
@group(0) @binding(7) var s_cmp: sampler_comparison;
@group(0) @binding(8) var t_sh0: texture_3d<f32>;
@group(0) @binding(9) var t_sh1: texture_3d<f32>;
@group(0) @binding(10) var t_sh2: texture_3d<f32>;
@group(0) @binding(11) var s_rep: sampler;
@group(0) @binding(12) var t_noise: texture_2d<f32>;
struct Lamp { p: vec4f, c: vec4f }
@group(0) @binding(13) var<storage, read> L: array<Lamp>;
@group(0) @binding(14) var t_pano: texture_2d<f32>;
@group(0) @binding(15) var<storage, read> LT: array<vec2u>;
@group(0) @binding(16) var t_cube: texture_cube<f32>;
@group(0) @binding(17) var t_half: texture_2d<f32>;
@group(0) @binding(19) var t_face: texture_2d<f32>; // directions of every second pixel
@group(0) @binding(18) var t_hill: texture_depth_2d;
@group(1) @binding(0) var o: texture_storage_2d<rgba16float, write>;
fn wpos(uv: vec2f, z: f32) -> vec3f { let q = F.inv_vp * vec4f(uv * vec2f(2., -2.) + vec2f(-1., 1.), z, 1.); return q.xyz / q.w; }
fn dep(t: vec2i) -> f32 { return textureLoad(t_depth, clamp(t, vec2i(0), vec2i(F.res.xy) - 1), 0); }
fn deh(t: vec2i) -> f32 { return textureLoad(t_half, clamp(t, vec2i(0), vec2i(textureDimensions(t_half)) - 1), 0).r; }
@compute @workgroup_size(8, 8) fn ao(@builtin(global_invocation_id) id: vec3u) {
  let t = big(vec2i(id.xy), F.small.x); let z = deh(vec2i(id.xy)); if (z <= 0.) { textureStore(o, id.xy, vec4f(0., 0., 0., 1.)); return; } let uv = (vec2f(t) + .5) * F.res.zw; let p = wpos(uv, z); let n = textureLoad(t_face, vec2i(id.xy), 0).xyz; let dist = length(p - F.cam.xyz); let V = (F.cam.xyz - p) / dist;
  // Points on the near plane: any depth is reached by stretching the ray through them.
  let r0 = wpos(vec2f(0.), 1.) - F.cam.xyz; let rx = wpos(vec2f(1., 0.), 1.) - F.cam.xyz - r0; let ry = wpos(vec2f(0., 1.), 1.) - F.cam.xyz - r0;
  // This point is found the same way as its neighbours, and nothing nearer than rounding can tell counts: otherwise a whole distant lake turns into a crevice for one frame.
  let pc = (r0 + rx * uv.x + ry * uv.y) / z; let tiny = .002 + dist * .002; if (u32(textureLoad(t_m, t, 0).w * 255. + .5) == 6u) { textureStore(o, id.xy, vec4f(0., 0., 0., 1.)); return; }
  let rad = clamp(1.5 / dist * F.res.y * .75, 3., F.res.y * .16); let j = ign(vec2f(id.xy), F.origin.w); var occ = 0.; var bounce = vec3f(0.); let S = 2; let K = 5;
  for (var s = 0; s < S; s++) { let a = (f32(s) + j) / f32(S) * PI * 2.; let dir = vec2f(cos(a), sin(a)); var hz = .08; for (var k = 0; k < K; k++) { let r = rad * sq((f32(k) + fract(j * 7.3 + f32(s) * .37) + .3) / f32(K)); let th = vec2i(id.xy) + vec2i(round(dir * r * F.small.y)); let tt = big(th, F.small.x); let zz = deh(th); if (zz <= 0. || all(th == vec2i(id.xy))) { continue; } let u2 = (vec2f(tt) + .5) * F.res.zw; let q = (r0 + rx * u2.x + ry * u2.y) / zz - pc; let l = length(q); let c = dot(q, n) / max(l, 1e-3) * smoothstep(0., tiny, dot(q, n)); let f = sat(1. - l / 2.2); let v = c * f; if (v > hz) { let add = v - hz; hz = v; bounce += min(textureSampleLevel(t_prev, s_lin, u2, 0.).rgb, vec3f(8.)) * add; } } occ += hz - .08; }
  textureStore(o, id.xy, vec4f(bounce / f32(S) * .85, pow(sat(1. - occ / f32(S) * 1.15), 1.35)));
}
// The road writes -1 - (coverage in fifteenths + how far the ray went), everything else plain coverage, so the filter can tell them apart.
@compute @workgroup_size(8, 8) fn ssr(@builtin(global_invocation_id) id: vec3u) {
  let t = vec2i(vec2f(id.xy) * F.small.x) + vec2i(vec2f(f32(i32(F.origin.w) & 1), f32((i32(F.origin.w) >> 1u) & 1)) * (F.small.x - .75)); let z = dep(t); let m = textureLoad(t_m, min(t, vec2i(F.res.xy) - 1), 0); if (z <= 0. || (m.x > .5 && m.y < .5)) { textureStore(o, id.xy, vec4f(0.)); return; }
  let uv = (vec2f(t) + .5) * F.res.zw; let p = wpos(uv, z); let n = oct_dec(textureLoad(t_n, t, 0).xy); let road = u32(m.w * 255. + .5) == 1u && m.y > .02; let V = normalize(F.cam.xyz - p); let dist = length(F.cam.xyz - p); let e = vec2f(ign(vec2f(id.xy), F.origin.w), ign(vec2f(id.yx) + 37., F.origin.w + 11.)); let al = m.x * m.x; let ey = e.y * select(.8, 0., road); let ct = sqrt((1. - ey) / (1. + (al * al - 1.) * ey)); let st = sqrt(max(1. - ct * ct, 0.)); let h = basis(n) * vec3f(cos(e.x * 2. * PI) * st, sin(e.x * 2. * PI) * st, ct); var R = reflect(-V, h); if (dot(R, n) <= 0.) { R = reflect(R, n); }
  let o0 = p + n * (.02 + dist * .0012); let a = F.vp * vec4f(o0, 1.); let maxd = select(clamp(dist * 1.8, 14., 160.), clamp(dist * 4., 90., 220.), road); let b = F.vp * vec4f(o0 + R * maxd, 1.); var en = b; if (b.w < .1) { en = mix(a, b, (a.w - .1) / (a.w - b.w)); }
  let sa = vec3f(a.xy / a.w * vec2f(.5, -.5) + .5, 1. / a.w); let sb = vec3f(en.xy / en.w * vec2f(.5, -.5) + .5, 1. / en.w); let N = select(40, 52, road); var hit = -1.; var last = 0.; let j = ign(vec2f(id.xy) + 91., F.origin.w);
  for (var i = 0; i < N; i++) { let k = pow((f32(i) + j) / f32(N), 1.7); let s = mix(sa, sb, k); if (any(s.xy < vec2f(0.)) || any(s.xy > vec2f(1.))) { break; } let zz = deh(vec2i(s.xy * F.res.xy * F.small.y)); if (zz > 0.) { let w = 1. / s.z; let ws = F.cloud_dark.w / zz; let th = .25 + w * .045; if (w > ws + .015 * w * .3 && w < ws + th + (w - 1. / mix(sa, sb, last).z) * 1.2) { hit = k; break; } } last = k; }
  // What the frame does not show comes from the surroundings captured around the car, traced against their real distances.
  let far_ = select(0., 1. - smoothstep(80., 120., dist), road && F.counts.y > 0.);
  if (hit < 0.) { var c = vec4f(0., 0., 0., select(0., -1., road)); if (far_ > 0.) { let q = street(p, R); let fi = floor(far_ * 15. + .5); c = vec4f(q.rgb, -1. - select(0., fi + .95 * q.a / (q.a + dist), fi > 0.)); } textureStore(o, id.xy, c); return; }
  var lo = last; var hi = hit; for (var i = 0; i < 5; i++) { let k = (lo + hi) * .5; let s = mix(sa, sb, k); let zz = dep(vec2i(s.xy * F.res.xy)); if (zz > 0. && 1. / s.z > F.cloud_dark.w / zz) { hi = k; } else { lo = k; } } let s = mix(sa, sb, hi); let hz = dep(vec2i(s.xy * F.res.xy)); let hp = wpos(s.xy, max(hz, 1e-6)); let pc = F.prev_vp * vec4f(hp, 1.); let pu = pc.xy / pc.w * vec2f(.5, -.5) + .5; let ed = min(min(s.x, 1. - s.x), min(s.y, 1. - s.y)); var f = smoothstep(0., .07, ed) * (1. - smoothstep(.32, .5, m.x) * (1. - m.y));
  // Last frame's picture has the flame painted over whatever was behind it; the flame is mirrored for real, from where it is.
  f *= 1. - fire_over(pu).x;
  var hc = textureSampleLevel(t_prev, s_lin, pu, 0.).rgb; let hl = max(hc.r, max(hc.g, hc.b)); let top = select(40., 24., road); if (road) { let hd = length(hp - p); if (f < .97 && far_ > 0.) { let a = f + (1. - f) * far_; hc = (hc * f + street(p, R).rgb * (1. - f) * far_) / a; f = a; } let fi = floor(f * 15. + .5); textureStore(o, id.xy, vec4f(hc * min(1., top / max(hl, 1e-4)), -1. - select(0., fi + .95 * hd / (hd + dist), fi > 0.))); return; } hc *= min(1., top / max(hl, 1e-4)); textureStore(o, id.xy, vec4f(hc, f));
}
fn face_of(d: vec3f) -> i32 { let a = abs(d); if (a.x >= a.y && a.x >= a.z) { return select(1, 0, d.x > 0.); } if (a.y >= a.z) { return select(3, 2, d.y > 0.); } return select(5, 4, d.z > 0.); }
/// Direction in which the capture sees a point, and how far away that is.
fn seen(x: vec3f) -> vec4f { let c = F.cube_at[face_of(x - F.car.xyz - vec3f(0., .9, 0.))].xyz; let d = x - c; return vec4f(d, length(d)); }
/// Colour of whatever a ray meets in the captured surroundings, and how far it went.
fn street(p: vec3f, R: vec3f) -> vec4f {
  var lo = 0.; var hi = -1.; var t = .8;
  for (var i = 0; i < 20; i++) { let q = seen(p + R * t); if (q.w > textureSampleLevel(t_cube, s_lin, q.xyz, 0.).a) { hi = t; break; } lo = t; t *= 1.30; }
  if (hi < 0.) { hi = 400.; } else { for (var i = 0; i < 5; i++) { let m = (lo + hi) * .5; let q = seen(p + R * m); if (q.w > textureSampleLevel(t_cube, s_lin, q.xyz, 0.).a) { hi = m; } else { lo = m; } } }
  return vec4f(min(textureSampleLevel(t_cube, s_lin, seen(p + R * hi).xyz, 0.).rgb, vec3f(24.)), hi);
}
fn shadow1(p: vec3f) -> f32 { for (var c = 0; c < 3; c++) { let q = F.shadow[c] * vec4f(p, 1.); let uv = q.xy * vec2f(.5, -.5) + .5; if (all(uv > vec2f(.01)) && all(uv < vec2f(.99)) && q.z < 1.) { return textureSampleCompareLevel(t_shadow, s_cmp, uv, c, q.z + .0010); } } return 1.; }
/// Does the sun clear the hills here? They stand up to a kilometre and a half away.
fn hill1(p: vec3f) -> f32 { let q = F.hill * vec4f(p, 1.); let uv = q.xy * vec2f(.5, -.5) + .5; if (any(uv < vec2f(.005)) || any(uv > vec2f(.995)) || q.z >= 1.) { return 1.; } return textureSampleCompareLevel(t_hill, s_cmp, uv, q.z + .0006); }
fn amb(p: vec3f) -> vec3f { let a = (p + F.origin.xyz) / (vec3f(F.gi.w, F.gi.w * .8, F.gi.w) * GN); return max(vec3f(textureSampleLevel(t_sh0, s_rep, a, 0.).x, textureSampleLevel(t_sh1, s_rep, a, 0.).x, textureSampleLevel(t_sh2, s_rep, a, 0.).x), vec3f(0.)); }
@compute @workgroup_size(8, 8) fn fog(@builtin(global_invocation_id) id: vec3u) {
  // One look per four by four pixels, at another of its corners every frame; mist.wgsl fills in the rest along the edges of things.
  let h2 = vec2i(id.xy) * 2 + fog_at(F.origin.w); let t = big(h2, F.small.x); let z = deh(h2); let uv = (vec2f(t) + .5) * F.res.zw; let far = 420.; var p = wpos(uv, max(z, .00001)); let v = p - F.cam.xyz; let L0 = length(v); let d = v / L0; let len = min(L0, far); let N = 14; let j = ign(vec2f(id.xy), F.origin.w); let mu = dot(d, F.light.xyz); let g = .76; let ph = mix(.09, .080 * (1. - g * g) / pow(1. + g * g - 2. * g * mu, 1.5), .85); var tr = 1.; var s = vec3f(0.); var tp = 0.; let tun = F.counts.z; let hd = normalize(vec3f(d.x, max(d.y, .035), d.z)); let air = textureSampleLevel(t_pano, s_rep, pano_uv(hd), 3.).rgb; var near = 0u;
  // Only lamps whose reach this very line of sight crosses are worth asking about on the way.
  { var bits = LT[tile_at(uv)].x & 0x3fffu; while (bits != 0u) { let l = firstTrailingBit(bits); bits &= bits - 1u; let e = L[l].p.xyz - F.cam.xyz; let b = dot(e, d); let h = L[l].p.w * L[l].p.w - dot(e, e) + b * b; if (h > 0.) { let g = sqrt(h); if (b + g > 0. && b - g < len) { near |= 1u << l; } } } }
  for (var i = 0; i < N; i++) { let k = (f32(i) + j) / f32(N); let tt = len * k * k; let dt = max(tt - tp, .02); tp = tt; let q = F.cam.xyz + d * tt; let nz = textureSampleLevel(t_noise, s_rep, (q.xz + F.origin.xz) / 128. + vec2f(F.cam.w * .004, q.y * .01), 1.).r; let dn = F.weather.z * exp(-max(q.y - F.fog.w, 0.) * .022) * mix(.55, 1.5, smoothstep(.35, .7, nz)); let ab = dn * dt; let tk = exp(-ab); var li = mix(amb(q) * .30, air * .9, smoothstep(50., 95., tt) * (1. - tun)) + vec3f(.58, .70, 1.) * F.cloud_lit.w * .30 * (1. - tun);
    var bits = near; while (bits != 0u) { let l = firstTrailingBit(bits); bits &= bits - 1u; let e = L[l].p.xyz - q; let r2 = dot(e, e); let rr = L[l].p.w; if (r2 < rr * rr) { li += L[l].c.rgb * sq(sat(1. - r2 / (rr * rr))) * select(1., smoothstep(.0, .35, e.y * inverseSqrt(r2)) * 1.5, L[l].c.w == 1.25) * .055 / (r2 * .5 + 1.); } } if (F.car_fwd.w > .01) { let e = q - F.car.xyz - F.car_fwd.xyz * 1.9 - vec3f(0., .7, 0.); let r = length(e); let c = dot(e / max(r, .01), F.car_fwd.xyz); li += vec3f(1., .84, .62) * F.car_fwd.w * smoothstep(.86, .99, c) * 14. / (r * r * .4 + 4.) * exp(-r * .03); }
    s += tr * li * (1. - tk); tr *= tk; }
  // Sunlight in the air, asked of the real shadows step by step: it only ever shows where the sun truly gets through between leaves, walls and hills.
  if (F.light_col.w > .5 && tun < .98) {
    let reach = min(len, 190.); let M = select(i32(mix(26., 8., smoothstep(.35, .9, max(F.weather.w, 1. - F.light_col.w)))), 64, F.jitter.w > .5); // no sun, no shafts: moonlight needs only a few looks
    var ta = 0.; var sun = 0.; var seen_ = 0.; var all_ = 1e-4; var last = 0.; var lw = 1e-4; let j3 = fract(j * 3.71 + .13);
    for (var i = 0; i < M; i++) { let k0 = f32(i) / f32(M); let k1 = f32(i + 1) / f32(M); let t0 = reach * pow(k0, 1.6); let t1 = reach * pow(k1, 1.6); let q = F.cam.xyz + d * mix(t0, t1, j3); let dt = t1 - t0; let ab = F.weather.z * exp(-max(q.y - F.fog.w, 0.) * .022) * dt; let e = exp(-ta) * (1. - exp(-ab)); ta += ab; var lit = shadow1(q); if (lit > 0.) { lit *= hill1(q); } sun += e * lit; seen_ += lit * dt; all_ += dt; if (k0 > .6) { last += lit * dt; lw += dt; } }
    // Beyond the reach of the shadow maps the air is taken to be as sunny as the last stretch that was seen.
    if (len > reach) { let y = max(F.cam.y + d.y * (reach + len) * .5 - F.fog.w, 0.); sun += exp(-ta) * (1. - exp(-F.weather.z * exp(-y * .022) * (len - reach))) * last / lw * hill1(F.cam.xyz + d * (reach + (min(len, 420.) - reach) * (.2 + .6 * j3))); }
    s += F.light_col.rgb * vec3f(1.07, .95, .82) * ph * sun * mix(F.horizon.w, 1.25, smoothstep(.45, .97, seen_ / all_)) * (1. - tun); }
  textureStore(o, id.xy, vec4f(s, tr));
}
