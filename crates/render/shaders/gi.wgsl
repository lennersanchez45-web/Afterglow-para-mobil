// World-space diffuse GI. The surroundings are kept as a top-down height cache (ground layer + overhead slab);
// probes in a scrolling volume trace rays through it, so sun, sky, lamps and neon all bounce, fully dynamically.
@group(0) @binding(0) var<uniform> F: Frame;
@group(0) @binding(1) var t_ga: texture_2d<f32>;
@group(0) @binding(2) var t_gh: texture_2d<f32>;
@group(0) @binding(3) var t_oa: texture_2d<f32>;
@group(0) @binding(4) var t_ot: texture_2d<f32>;
@group(0) @binding(5) var t_ob: texture_2d<f32>;
@group(0) @binding(6) var t_shadow: texture_depth_2d_array;
@group(0) @binding(7) var s_cmp: sampler_comparison;
@group(0) @binding(8) var t_sh0: texture_3d<f32>;
@group(0) @binding(9) var t_sh1: texture_3d<f32>;
@group(0) @binding(10) var t_sh2: texture_3d<f32>;
@group(0) @binding(11) var s_rep: sampler;
@group(0) @binding(12) var t_rg: texture_2d<f32>;
@group(0) @binding(13) var t_ro: texture_2d<f32>;
@group(0) @binding(14) var t_pano: texture_2d<f32>;
struct Lamp { p: vec4f, c: vec4f }
@group(0) @binding(15) var<storage, read> L: array<Lamp>;
@group(1) @binding(0) var o_rg: texture_storage_2d<rgba16float, write>;
@group(1) @binding(1) var o_ro: texture_storage_2d<rgba16float, write>;
@group(1) @binding(0) var o0: texture_storage_3d<rgba16float, write>;
@group(1) @binding(1) var o1: texture_storage_3d<rgba16float, write>;
@group(1) @binding(2) var o2: texture_storage_3d<rgba16float, write>;
const HN = 256.;
fn hc_pos(t: vec2f) -> vec2f { return F.hc.xy + (t / HN - .5) * F.hc.z; }
fn hc_tex(p: vec2f) -> vec2f { return ((p - F.hc.xy) / F.hc.z + .5) * HN; }
fn sunlit(p: vec3f) -> f32 { let q = F.shadow[2] * vec4f(p, 1.); let uv = q.xy * vec2f(.5, -.5) + .5; if (any(uv < vec2f(0.)) || any(uv > vec2f(1.)) || q.z >= 1.) { return 1.; } return textureSampleCompareLevel(t_shadow, s_cmp, uv, 2, q.z + .002); }
fn irr(p: vec3f, n: vec3f) -> vec3f { let a = (p + F.origin.xyz + n * F.gi.w * .5) / (vec3f(F.gi.w, F.gi.w * .8, F.gi.w) * GN); let w = vec4f(.886, n * 1.023); return max(vec3f(dot(textureSampleLevel(t_sh0, s_rep, a, 0.), w), dot(textureSampleLevel(t_sh1, s_rep, a, 0.), w), dot(textureSampleLevel(t_sh2, s_rep, a, 0.), w)), vec3f(0.)); }
fn lamps(p: vec3f, n: vec3f, wrap: f32) -> vec3f { var s = vec3f(0.); for (var i = 0; i < i32(F.counts.x); i++) { let d = L[i].p.xyz - p; let r = length(d); if (r < L[i].p.w) { s += L[i].c.rgb * select(1., smoothstep(-.10, .30, d.y / r), L[i].c.w == 1.25) * sat(dot(n, d / r) * (1. - wrap) + wrap) * sq(sat(1. - sq(sq(r / L[i].p.w)))) / (r * r + .5); } } return s; }
// Light every cache texel once; probe rays then only look colours up.
@compute @workgroup_size(8, 8) fn relight(@builtin(global_invocation_id) id: vec3u) {
  let t = vec2i(id.xy); let xz = hc_pos(vec2f(id.xy) + .5);
  { let a = textureLoad(t_ga, t, 0); let h = textureLoad(t_gh, t, 0).r; let e = vec2i(1, 0); let m = vec2i(255); let hx = textureLoad(t_gh, min(t + e.xy, m), 0).r - textureLoad(t_gh, max(t - e.xy, vec2i(0)), 0).r; let hz = textureLoad(t_gh, min(t + e.yx, m), 0).r - textureLoad(t_gh, max(t - e.yx, vec2i(0)), 0).r; let n = normalize(vec3f(-hx, 4. * F.hc.z / HN, -hz)); let p = vec3f(xz.x, h + .15, xz.y); let al = a.rgb * a.rgb; let em = a.a * a.a * EMAX;
    let s = F.light_col.rgb * max(dot(n, F.light.xyz), 0.) * sunlit(p + n * .3); textureStore(o_rg, t, vec4f(al * (s + irr(p, n) + lamps(p, n, .1)) / PI + al * em, h)); }
  { let a = textureLoad(t_oa, t, 0); let top = textureLoad(t_ot, t, 0).r; let bot = textureLoad(t_ob, t, 0).r; let p = vec3f(xz.x, mix(bot, top, .5), xz.y); let al = a.rgb * a.rgb; let em = a.a * a.a * EMAX; let s = F.light_col.rgb * .30 * sunlit(vec3f(xz.x, top + .2, xz.y)); textureStore(o_ro, t, vec4f(al * (s + .5 * (irr(p, vec3f(0., 1., 0.)) + irr(p, vec3f(0., -1., 0.))) + lamps(p, vec3f(0., -1., 0.), .5)) / PI + al * em, 1.)); }
}
fn sky_at(d: vec3f) -> vec3f { return textureSampleLevel(t_pano, s_rep, pano_uv(d), 4.5).rgb; }
fn trace(o: vec3f, d: vec3f, j: f32) -> vec3f {
  var t = .5 + j * 1.2; var st = 1.3; let hx = max(length(d.xz), .05);
  for (var i = 0; i < 18; i++) {
    let p = o + d * t; let q = hc_tex(p.xz); if (any(q < vec2f(0.)) || any(q >= vec2f(HN)) || p.y > F.hc.w + 90.) { break; } let c = vec2i(q);
    let g = textureLoad(t_rg, c, 0); if (p.y < g.a) { return g.rgb; }
    let b = textureLoad(t_ob, c, 0).r; if (p.y > b && p.y < textureLoad(t_ot, c, 0).r) { return textureLoad(t_ro, c, 0).rgb; }
    t += st / mix(1., hx, .5); st *= 1.22;
  }
  if (d.y < -.02 && o.y + d.y * 200. < 0.) { return sky_at(vec3f(d.x, abs(d.y), d.z)) * .12 + F.light_col.rgb * .004; }
  return sky_at(d);
}
@compute @workgroup_size(4, 4, 4) fn probes(@builtin(global_invocation_id) id: vec3u) {
  let N = vec3i(GN); let first = vec3i(F.gi.xyz); let cell = first + ((vec3i(id) - first) % N + N) % N; let sz = vec3f(F.gi.w, F.gi.w * .8, F.gi.w); let p = (vec3f(cell) + .5) * sz - F.origin.xyz; let old = vec3i(F.gi_prev.xyz); let seen = all(cell >= old) && all(cell < old + N); let ti = vec3i(id);
  // Half of the probes look around each frame, in a chequered pattern; ones that just came into range never wait.
  if (seen && F.origin.w > 24. && ((cell.x + cell.y + cell.z + i32(F.origin.w)) & 1) == 1) { textureStore(o0, ti, textureLoad(t_sh0, ti, 0)); textureStore(o1, ti, textureLoad(t_sh1, ti, 0)); textureStore(o2, ti, textureLoad(t_sh2, ti, 0)); return; }
  var a = vec4f(0.); var b = vec4f(0.); var c = vec4f(0.); let R = 14; let fr = F.origin.w; let q = hc_tex(p.xz); var y = p.y; if (all(q >= vec2f(0.)) && all(q < vec2f(HN))) { y = max(y, textureLoad(t_rg, vec2i(q), 0).a + .35); }
  let rot = hash21(vec2f(cell.xz) + fr * 1.37 + f32(cell.y) * 11.) * 2. * PI; let ro = hash21(vec2f(cell.zx) * 1.3 + fr * .73);
  for (var i = 0; i < R; i++) { let k = (f32(i) + ro) / f32(R); let cy = 1. - 2. * k; let ph = f32(i) * 2.399963 + rot; let sy = sqrt(max(1. - cy * cy, 0.)); let d = vec3f(cos(ph) * sy, cy, sin(ph) * sy); let r = min(trace(vec3f(p.x, y, p.z), d, hash21(vec2f(ph, fr))), vec3f(24.)); let w = vec4f(1., d * 2.); a += w * r.r; b += w * r.g; c += w * r.b; }
  let nrm = 4. * PI / f32(R) * vec4f(.282 * 1., vec3f(.2443)); a *= nrm; b *= nrm; c *= nrm; let h = select(0., select(F.gi_prev.w, F.gi_prev.w * F.gi_prev.w, F.origin.w > 24.), seen);
  textureStore(o0, ti, mix(a, textureLoad(t_sh0, ti, 0), h)); textureStore(o1, ti, mix(b, textureLoad(t_sh1, ti, 0), h)); textureStore(o2, ti, mix(c, textureLoad(t_sh2, ti, 0), h));
}
