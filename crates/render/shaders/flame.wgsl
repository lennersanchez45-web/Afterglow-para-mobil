// The flame boiled down to seven glowing spots per pipe, worked out once per picture: where each is, and the light it gives (packed).
@group(0) @binding(0) var<uniform> F: Frame;
@group(0) @binding(14) var t_noise: texture_2d<f32>;
@group(0) @binding(15) var s_rep: sampler;
@group(0) @binding(23) var<storage, read_write> O: array<vec4u>;
fn spot(n: i32) -> vec4u {
  let i = n / 7; let L = F.fire[i * 2].w; if (F.fire_r.z <= 0. || L <= 0.) { return vec4u(0u); } let D = F.fire[i * 2 + 1].xyz; let y = (f32(n % 7) + .5) / 7. * 1.08; let q = fire_mid(i, y); let w = fire_wide(y); let up = normalize(cross(D, vec3f(D.z, .01, -D.x))); let sd = cross(up, D);
  // The last factor stands for the dense root hiding its own far side and the tip fraying out wide; it is matched to a 256-ray reference.
  let e = (fire_at(i, q).rgb * 2. + fire_at(i, q + up * w * .75).rgb + fire_at(i, q - up * w * .75).rgb + fire_at(i, q + sd * w * .75).rgb + fire_at(i, q - sd * w * .75).rgb) / 6. * (L * 1.08 / 7. * PI * w * w * mix(.34, 1.05, sat(y)));
  let g = max(e.r, max(e.g, e.b)); let c = e / max(g, 1e-6); return vec4u(bitcast<vec3u>(q), pack4x8unorm(vec4f(sqrt(c), sqrt(sat(g / 16.)))));
}
@compute @workgroup_size(14) fn main(@builtin(local_invocation_index) i: u32) { O[i] = spot(i32(i)); }
