// Car windows and lamp covers: a real sheet of glass laid over whatever has already been lit behind it. The cabin, the bowls and the bulbs keep
// their own depth, light and shade; the sheet darkens them a little and mirrors the street on top.
@group(2) @binding(0) var t_shadow: texture_depth_2d_array;
@group(2) @binding(1) var s_cmp: sampler_comparison;
@group(2) @binding(2) var t_cube: texture_cube<f32>;
@group(2) @binding(3) var t_pano: texture_2d<f32>;
@group(2) @binding(4) var s_lin: sampler;
@fragment fn fs_pane(v: VO) -> @location(0) vec4f {
  let fd = I[v.inst].tint2 >> 24u; if (fd >= 128u && fd != 255u && ign(v.pos.xy, F.origin.w) < f32(fd - 128u) / 126.) { discard; } // leaves together with the car it belongs to
  let V = normalize(F.cam.xyz - v.p); var n = normalize(v.n); if (dot(n, V) < 0.) { n = -n; } var drop = 0.; let px = max(length(dpdx(v.p)), length(dpdy(v.p)));
  if (F.weather.y > .02 && distance(F.cam.xyz, v.p) < 14.) { let i = I[v.inst]; let s = inverseSqrt(max(dot(i.r0.xyz, i.r0.xyz), 1e-6)); let M = mat3x3f(i.r0.xyz, i.r1.xyz, i.r2.xyz) * s; let wd = rained(M * (v.p - vec3f(i.r0.w, i.r1.w, i.r2.w)), M * n, px); drop = wd.w; n = normalize(n + (wd.xyz * M) * drop * .62); }
  let nv = sat(dot(n, V)); let R = reflect(-V, n); let dx = dpdx(R); let dy = dpdy(R);
  let f1 = .043 + .957 * pow(1. - nv, 5.); let f = 2. * f1 / (1. + f1) + .10 * drop; // both faces of the sheet mirror
  var c: vec3f; if (F.counts.y > 0.) { c = polish(v.p, R, min(sqrt(max(dot(dx, dx), dot(dy, dy))), .2)); } else { c = textureSampleLevel(t_pano, s_rep, pano_uv(R), 1.).rgb; }
  let l = F.light.xyz; let nl = dot(n, l); var sun = 0.;
  if (nl > 0.) { let q = F.shadow[0] * vec4f(v.p + n * .03, 1.); let uv = q.xy * vec2f(.5, -.5) + .5; sun = 1.; if (all(uv > vec2f(0.)) && all(uv < vec2f(1.)) && q.z < 1.) { sun = textureSampleCompareLevel(t_shadow, s_cmp, uv, 0, q.z + .001); } }
  let h = normalize(l + V); let a = .010; let nh = sat(dot(n, h)); let d = nh * nh * (a * a - 1.) + 1.; let gl = min(a * a / (PI * d * d + 1e-7) * .25 * (.043 + .957 * pow(1. - sat(dot(V, h)), 5.)), 30.);
  let tint = 1. - pow(1. - v.m.y * .70, inverseSqrt(1. - (1. - nv * nv) / 2.31)); // at a slant the way through is longer, but the glass bends it straighter: a third at most
  return vec4f(c * f + F.light_col.rgb * sun * gl * sat(nl * 8.), 1. - (1. - f) * (1. - tint) * (1. - .28 * drop));
}
