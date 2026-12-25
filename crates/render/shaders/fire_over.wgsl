/// Whether a spot on the picture is covered by the flame (x) or by its mirror image in the road (y).
fn fire_over(uv: vec2f) -> vec2f {
  if (F.fire_r.z <= 0.) { return vec2f(0.); } let as_ = vec2f(F.res.x * F.res.w, 1.); var o = vec2f(0.);
  for (var i = 0; i < 4; i++) { let k = i / 2; let r = F.fire_r[k]; let a = F.fire_s[i].xy * as_; let b = F.fire_s[i].zw * as_ - a; if (r <= 0. || F.fire[(i & 1) * 2].w <= 0.) { continue; } let q = uv * as_ - a; let t = sat(dot(q, b) / max(dot(b, b), 1e-9)); o[k] = max(o[k], smoothstep(1.25, .55, length(q - b * t) / r)); }
  return o;
}
