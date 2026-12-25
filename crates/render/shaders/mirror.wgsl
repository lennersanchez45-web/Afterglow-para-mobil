// Exact reflections for lacquer and glass; needs t_cube and s_lin.
fn face_of(d: vec3f) -> i32 { let a = abs(d); if (a.x >= a.y && a.x >= a.z) { return select(1, 0, d.x > 0.); } if (a.y >= a.z) { return select(3, 2, d.y > 0.); } return select(5, 4, d.z > 0.); }
/// Direction in which the capture sees a point, and how far away that is.
fn seen(x: vec3f) -> vec4f { let c = F.cube_at[face_of(x - F.car.xyz - vec3f(0., .9, 0.))].xyz; let d = x - c; return vec4f(d, length(d)); }
/// What polished lacquer and glass mirror: the ray is followed to the very spot it meets in the captured street, so a kerb, a sign or a lamp
/// sits where it would in life and slides over the panels as the car turns. `wide` is how much of the surroundings one pixel takes in.
fn polish(p: vec3f, R: vec3f, wide: f32) -> vec3f {
  let n = f32(textureDimensions(t_cube).x); let b = log2(n / 128.); let q0 = p - F.car.xyz; var hi = 400.;
  if (dot(q0, q0) < 900.) {
    var lo = 0.; hi = -1.; var t = .5; for (var i = 0; i < 14; i++) { let q = seen(p + R * t); if (q.w > textureSampleLevel(t_cube, s_lin, q.xyz, b).a) { hi = t; break; } lo = t; t *= 1.48; }
    if (hi < 0.) { hi = 400.; } else { for (var i = 0; i < 5; i++) { let m = (lo + hi) * .5; let q = seen(p + R * m); if (q.w > textureSampleLevel(t_cube, s_lin, q.xyz, b * .5).a) { hi = m; } else { lo = m; } } }
  }
  return min(textureSampleLevel(t_cube, s_lin, seen(p + R * hi).xyz, clamp(log2(max(wide * n / 1.57, 1.)), 0., b + 1.5)).rgb, vec3f(40.));
}
