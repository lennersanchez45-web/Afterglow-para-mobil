// Cheap forward view of the surroundings for reflections in the car's paint.
@group(2) @binding(0) var t_shadow: texture_depth_2d_array;
@group(2) @binding(1) var s_cmp: sampler_comparison;
@group(2) @binding(2) var t_sh0: texture_3d<f32>;
@group(2) @binding(3) var t_sh1: texture_3d<f32>;
@group(2) @binding(4) var t_sh2: texture_3d<f32>;
@group(2) @binding(5) var t_pano: texture_2d<f32>;
@vertex fn vs_cube(v: VI) -> VO {
  let i = I[v.i]; var o: VO; let id = u32(v.m.w * 255. + .5); let k = place(v, i, id);
  o.p = k.p; o.pos = P * vec4f(k.p, 1.); o.n = xn(i, v.n.xyz); o.c = vec4f(v.c.rgb * v.c.rgb, v.c.a); if (id == 2u) { o.c = vec4f(land(o.c.rgb, v.m.y), 0.); } if (id == 3u) { o.c = vec4f(leafy(o.c.rgb, v.m.y), v.c.a); } o.m = v.m; o.uv = k.uv; o.cur = vec3f(0., 0., 1.); o.prv = o.cur; o.id = id; o.inst = v.i; o.ao = v.n.w; return o;
}
// The very materials of the main picture, so a sign or a shop reflects as itself. Distance goes along, to place reflections exactly.
@fragment fn fs_cube(v: VO) -> @location(0) vec4f {
  let g = shade(v); let l = i32(v.m.y * 255. + .5); let a4 = textureSampleLevel(t_fol, s_edge, v.uv, max(l, 0), 2.).a; if (v.id == 3u && a4 < .5) { discard; }
  let d = length(v.p - F.car.xyz - vec3f(0., .9, 0.));
  var c: vec3f; var e: f32; var n = normalize(v.n);
  if (v.id == 1u || v.id == 2u || v.id == 3u) { c = select(v.c.rgb, vec3f(.075), v.id == 1u); e = 0.; if (v.id == 3u) { c *= tint(I[v.inst].tint); } }
  else { c = g.a.rgb * g.a.rgb; e = sq(g.m.z) * EMAX; n = oct_dec(g.n.xy); if (v.id == 24u) { e = 0.; n = vec3f(0., 1., 0.); } }
  let q = F.shadow[2] * vec4f(v.p + n * .3, 1.); let uv = q.xy * vec2f(.5, -.5) + .5; var s = 1.; if (all(uv > vec2f(0.)) && all(uv < vec2f(1.)) && q.z < 1.) { s = textureSampleCompareLevel(t_shadow, s_cmp, uv, 2, q.z + .002); }
  let a = (v.p + F.origin.xyz + n) / (vec3f(F.gi.w, F.gi.w * .8, F.gi.w) * GN); let w = vec4f(.886, n * 1.023); let gi = max(vec3f(dot(textureSampleLevel(t_sh0, s_rep, a, 0.), w), dot(textureSampleLevel(t_sh1, s_rep, a, 0.), w), dot(textureSampleLevel(t_sh2, s_rep, a, 0.), w)), vec3f(0.));
  let f = exp(-d * F.weather.z); return vec4f(mix(F.fog.rgb, c * (F.light_col.rgb * s * sat(dot(n, F.light.xyz)) + gi) / PI + c * e, f), d);
}
struct SV { @builtin(position) pos: vec4f, @location(0) d: vec3f }
@group(1) @binding(3) var<uniform> IP: mat4x4f;
@vertex fn vs_sky(@builtin(vertex_index) i: u32) -> SV { let c = vec2f(f32((i << 1u) & 2u) * 2. - 1., 1. - f32(i & 2u) * 2.); return SV(vec4f(c, 0., 1.), (IP * vec4f(c, 0., 1.)).xyz); }
@fragment fn fs_sky(v: SV) -> @location(0) vec4f { return vec4f(textureSampleLevel(t_pano, s_rep, pano_uv(normalize(v.d)), 0.).rgb, 1000.); }
