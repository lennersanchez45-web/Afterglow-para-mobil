// Sky as seen by the camera, reflections and probes: scattered light + clouds + stars.
fn sky_base(d: vec3f) -> vec3f {
  let s = normalize(F.sun.xz + vec2f(1e-5)); let a = acos(clamp(dot(normalize(d.xz + vec2f(1e-5)), s), -1., 1.)) / PI; let e = asin(clamp(d.y, -1., 1.)) / (PI * .5); let v = .5 - .5 * sign(e) * sqrt(abs(e));
  var c = textureSampleLevel(t_atmo, s_lin, vec2f(mix(.5 / 256., 1. - .5 / 256., a), v), 0.).rgb * F.atm.rgb * F.atm.w; let el = max(d.y, 0.);
  // Golden hour: the air around the sun glows, and a band of light runs along the horizon.
  let gm = dot(d, F.sun.xyz); if (gm > .9) { c += F.glow.rgb * F.night_hi.w * (4.0 * exp((gm - 1.) * 1400.) + .8 * exp((gm - 1.) * 90.)); }
  if (F.glow.w > .01) { let m = gm; c += F.glow.rgb * F.glow.w * (5.0 * exp((m - 1.) * 260.) + 1.5 * exp((m - 1.) * 22.) + .42 * exp(-abs(d.y) * 7.) * pow(sat(.5 + .5 * m), 6.)); }
  c += (F.night_lo.rgb * exp(-el * 5.) + F.night_hi.rgb * (1. - .55 * exp(-el * 3.))); if (d.y < 0.) { c *= mix(1., .55, smoothstep(0., -.2, d.y)); } return c;
}
var<private> CJ: vec2f;
// One cloud picture seen now: the wind and the car have moved on since its moment, so look where that piece of cloud was then.
fn cloud_was(d: vec3f, s: vec4f) -> vec4f { var p = d * shell(d, 1.75); p.x += s.x; p.z += s.y; return textureSampleLevel(t_cloud, s_lin, cloud_uv(normalize(p)) + CJ, i32(s.z), 0.); }
// Two pictures, both carried along, the older slowly dissolving into the newer. Nothing ever sweeps across the sky.
fn cumulus(d: vec3f) -> vec4f { return mix(cloud_was(d, F.sky_a), cloud_was(d, F.sky_b), F.sky_a.w); }
// Wind-combed ice sheets at eight kilometres, drawn live, behind whatever stands in front.
fn cirrus(d: vec3f, q: vec4f) -> vec4f {
  if (F.cloudp.z < .02 || q.z < .01) { return q; } let mu = dot(d, F.clight.xyz);
  let t = shell(d, 8.); let w = d.xz * t + F.cdrift.xy * 1.6; let wa = textureSampleLevel(t_noise, s_rep, w / 150., 0.); let u = vec2f((w.x * .94 + w.y * .34) / 62., (w.y * .94 - w.x * .34) / 15. + (wa.r - .5) * .55);
  let n = textureSampleLevel(t_noise, s_rep, u, 1.).r * .58 + textureSampleLevel(t_noise, s_rep, u * vec2f(2.3, 2.1) + .31, 1.).r * .29 + textureSampleLevel(t_noise, s_rep, u * vec2f(4.1, 5.3) + .67, 1.).g * .13;
  let al = smoothstep(.46, .72, n) * smoothstep(.40, .64, wa.g + .10 * F.cloudp.z) * .46 * smoothstep(0., .10, d.y) * F.cloudp.z; let ph = mix(hg(mu, -.15), hg(mu, .78), .6) * 4.6 + .22;
  return vec4f(q.x + q.z * al * ph, q.y + q.z * al * .85, q.z * (1. - al * .8), mix(q.w, 30., smoothstep(.75, 1., q.z)));
}
fn cloud_tex(d: vec3f) -> vec4f { return cirrus(d, cumulus(d)); }
fn clouds(d: vec3f, c0: vec3f) -> vec3f {
  if (d.y < .0005) { return c0; }
  let q = cloud_tex(d); let hz = exp(-q.w * F.night_lo.w); let col = F.cloud_lit.rgb * q.x + F.cloud_dark.rgb * q.y + F.cloud_lit.w * (1. - q.z) * vec3f(.6, .7, 1.) * (.30 + 1.7 * exp(-3.5 * (1. - dot(normalize(d.xz + 1e-5), vec2f(cos(F.fine.z), sin(F.fine.z)))))); let f = smoothstep(.0005, .02, d.y);
  return mix(c0, c0 * q.z + col * hz + c0 * (1. - q.z) * (1. - hz), f);
}
fn stars(d: vec3f) -> vec3f {
  if (F.zenith.w < .01 || d.y < 0.) { return vec3f(0.); }
  let q = d / max(max(abs(d.x), abs(d.y)), abs(d.z)); let f = select(select(q.xy, q.yz + 7.3, abs(q.x) > .9999), q.xz + 3.1, abs(q.y) > .9999) * 95.; let i = floor(f); let h = hash21(i); let o = vec2f(hash21(i + 3.7), hash21(i + 8.1)) * .7 + .15; let r = length(fract(f) - o);
  let tw = .7 + .3 * sin(F.cam.w * (1. + 4. * h) + h * 40.); return mix(vec3f(1., .82, .65), vec3f(.68, .82, 1.), hash21(i + 1.3)) * smoothstep(.955, 1., h) * smoothstep(.10, .0, r) * tw * F.zenith.w * smoothstep(.02, .3, d.y);
}
fn jag(x: f32) -> f32 { let i = floor(x); return mix(hash11(i), hash11(i + 1.), x - i) - .5; }
// The lightning channel: a jagged line from cloud to ground with a few branches that die out.
fn bolt(d: vec3f) -> vec3f {
  let s = F.fine.w; if (s < .5 || F.cloud_lit.w < .01 || d.y < 0. || d.y > .46) { return vec3f(0.); }
  let da = atan2(d.z, d.x) - F.fine.z; let a = da - 2. * PI * round(da / (2. * PI)); if (abs(a) > .45) { return vec3f(0.); }
  let y = d.y; let path = .16 * jag(y * 7. + s) + .055 * jag(y * 23. + s * 3.) + .018 * jag(y * 71. + s * 7.) + .006 * jag(y * 190. + s); let x = abs(a - path); var k = exp(-x / .0011) * 34. + exp(-x / .012) * 1.1 + exp(-x / .07) * .16;
  for (var i = 1.; i < 4.; i += 1.) { let y0 = .10 + .28 * hash11(s + i * 3.1); let t = y0 - y; if (t > 0. && t < .20) { let o = path + (hash11(s * 1.3 + i) - .5) * 2.6 * t + .05 * jag(y * 31. + s * i) * smoothstep(0., .04, t) + .015 * jag(y * 97. + i * 9.) * smoothstep(0., .02, t); let q = abs(a - o); k += (exp(-q / .0008) * 15. + exp(-q / .008) * .4) * smoothstep(.20, .02, t); } }
  return vec3f(.70, .78, 1.) * k * F.cloud_lit.w * smoothstep(.46, .30, y);
}
fn sky(d: vec3f) -> vec3f { return clouds(d, sky_base(d) + stars(d)) + bolt(d); }
