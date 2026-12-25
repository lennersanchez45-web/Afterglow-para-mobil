// Fire from the tail pipes. There is one flame, a small cloud of burning gas in the world, and everything looks at that same cloud:
// the camera marches through it, wet stone sends its own rays into it, and rough surfaces add it up piece by piece.
fn fire_axis(i: i32, y: f32) -> vec3f { return F.fire[i * 2].xyz + F.fire[i * 2 + 1].xyz * F.fire[i * 2].w * y + F.fire_a.xyz * y * y; }
/// How thick the flame is along its length: the pipe's own width, a belly, then a ragged point.
fn fire_wide(y: f32) -> f32 { return F.fire_b.w * (.42 + 1.15 * smoothstep(0., .42, y) - .72 * smoothstep(.45, 1.15, y)); }
/// Where the flame's middle really is at this instant: the big eddies push it off its axis.
fn fire_mid(i: i32, y: f32) -> vec3f { let D = F.fire[i * 2 + 1].xyz; let ph = F.fire_a.w; let sd = F.fire_b.z + f32(i) * .371; let sx = normalize(vec3f(-D.z, 0., D.x)); let sy = cross(sx, D); let e = (textureSampleLevel(t_noise, s_rep, vec2f((y * F.fire[i * 2].w - ph) * .21 + sd, sd * 3.7 + ph * .013), 0.).rg - .5) * F.fire_b.w * 3.4 * smoothstep(0., .55, y); return fire_axis(i, y) + sx * e.x + sy * e.y; }
/// Light given off per metre at a point, and how solid the flame is there.
fn fire_at(i: i32, p: vec3f) -> vec4f {
  let A = F.fire[i * 2]; let D = F.fire[i * 2 + 1]; let s = dot(p - A.xyz, D.xyz); let y = s / A.w; if (y < -.03 || y > 1.3) { return vec4f(0.); }
  let sd = F.fire_b.z + f32(i) * .371; let ph = F.fire_a.w; let sx = normalize(vec3f(-D.z, 0., D.x)); let sy = cross(sx, D.xyz); let o = p - fire_axis(i, max(y, 0.)); let q0 = vec2f(dot(o, sx), dot(o, sy)); let z = s - ph;
  // Slow, large eddies push the whole flame about; it is held still only at the pipe.
  let big = textureSampleLevel(t_noise, s_rep, vec2f(z * .21 + sd, sd * 3.7 + ph * .013), 0.); let hold = smoothstep(0., .55, y); let q = q0 - (big.rg - .5) * F.fire_b.w * 3.4 * hold;
  // Finer ones curl its skin: two slices of noise at right angles make a pattern that is different from every side.
  let e1 = textureSampleLevel(t_noise, s_rep, vec2f(q.x * .95 + sd * 5.1, z * .42), 0.); let e2 = textureSampleLevel(t_noise, s_rep, vec2f(q.y * .95 - sd * 2.3, z * .48 + .5), 0.); let f1 = textureSampleLevel(t_noise, s_rep, vec2f(q.x * 3.1 + q.y * 1.7, z * 1.35 + sd), 0.);
  let n = (e1.r + e2.r) * .5; let m = (e1.g + e2.g) * .5; let r = length(q) / fire_wide(max(y, 0.));
  // Gas leaves in gulps, so the far end comes apart into separate tongues.
  let gulp = smoothstep(.30, .62, big.b * .55 + n * .45 + .30 * (1. - y)); let eat = (n - .5) * 3.0 + (m - .5) * 2.6 + (f1.g - .5) * 1.7;
  let d = 1.05 - r * (.72 + .30 * y) + eat * mix(.16, 1.05, hold) - 1.05 * smoothstep(.40, 1.18, y); let body = smoothstep(.04, .50, d) * mix(1., gulp, hold) * smoothstep(-.03, .02, y); if (body <= .002) { return vec4f(0.); }
  // Hot at the root and deep inside, cooler on the skin and towards the tip.
  let heat = sat(d * .85 + .25 - .55 * y); let core = smoothstep(.55, .0, y) * exp(-r * r * 2.6); let N = F.fire_b.x; let lick = sat(F.fire_b.y + (m - .5) * 2.8 + (y - .55) * .9) * smoothstep(.10, .55, y);
  let blue = mix(vec3f(.16, .20, 1.9), vec3f(.55, 1.15, 3.1), heat) * (.35 + .9 * heat) + vec3f(2.6, 3.7, 5.6) * core * 1.1; let warm = mix(vec3f(1.5, .20, .015), vec3f(5.2, 2.5, .62), heat * heat * 1.1 + .06) + vec3f(.05, .16, 1.1) * smoothstep(.28, .0, y) + vec3f(3.4, 2.5, 1.5) * core;
  return vec4f(mix(warm, mix(blue, warm * .80, lick), N) * body * D.w * 11., body);
}
/// The flame along a ray. n steps, j moves them so neighbours fill in each other's gaps.
fn fire_ray(ro: vec3f, rd: vec3f, tmax: f32, n: i32, j: f32) -> vec4f {
  var c = vec4f(0.);
  for (var i = 0; i < 2; i++) {
    let L = F.fire[i * 2].w; if (L <= 0.) { continue; } let m = fire_axis(i, .55); let rad = L * .66 + F.fire_b.w * 2.2; let b = dot(m - ro, rd); let h = dot(m - ro, m - ro) - b * b; if (h > rad * rad) { continue; }
    let w = sqrt(rad * rad - h); var t0 = max(b - w, 0.); var t1 = min(b + w, tmax);
    // Only the stretch close to the axis can hold fire.
    let D = F.fire[i * 2 + 1].xyz; let k = dot(rd, D); let o = ro - F.fire[i * 2].xyz; let den = 1. - k * k; let R = F.fire_b.w * 3.6 + length(F.fire_a.xyz); if (den > .02) { let tc = (k * dot(o, D) - dot(o, rd)) / den; let pc = o + rd * tc; let dd = length(pc - D * dot(pc, D)); if (dd > R) { continue; } let hw = sqrt((R * R - dd * dd) / den); t0 = max(t0, tc - hw); t1 = min(t1, tc + hw); }
    if (t1 <= t0) { continue; } let dt = (t1 - t0) / f32(n); var tr = 1.; for (var s = 0; s < n; s++) { let e = fire_at(i, ro + rd * (t0 + (f32(s) + j) * dt)); c += vec4f(e.rgb * dt * tr, 0.); tr *= exp(-e.a * dt * 7.); } c.a = 1. - (1. - c.a) * tr;
  }
  return c;
}
