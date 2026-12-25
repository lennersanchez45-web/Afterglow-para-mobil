// The same convolution for the reflections captured around the car; reading across faces keeps the edges seamless.
@group(0) @binding(0) var t: texture_cube<f32>;
@group(0) @binding(1) var s: sampler;
@group(0) @binding(2) var<uniform> AX: mat4x4f;
struct V { @builtin(position) p: vec4f, @location(0) d: vec3f }
@vertex fn vs(@builtin(vertex_index) i: u32) -> V { let c = vec2f(f32((i << 1u) & 2u) * 2. - 1., 1. - f32(i & 2u) * 2.); return V(vec4f(c, 0., 1.), (AX * vec4f(c, 0., 1.)).xyz); }
fn radical(i: u32) -> f32 { return f32(reverseBits(i)) * 2.3283064365386963e-10; }
@fragment fn fs(v: V) -> @location(0) vec4f {
  if (textureDimensions(t).x > 128u) { return textureSampleLevel(t, s, normalize(v.d), 0.); } // still sharp: only made smaller
  let m = log2(128. / f32(textureDimensions(t).x)) + 1.; let d = normalize(v.d); let b = basis(d); let x = sq(min(m / 6., 1.)); let y = sq(min((m - 1.) / 6., 1.)); let a = sqrt(max(x * x - y * y, 1e-5)); var c = vec3f(0.); var w = 0.;
  for (var i = 0u; i < 24u; i++) { let u = (f32(i) + .5) / 24.; let ph = radical(i) * 2. * PI; let ct = sqrt((1. - u) / (1. + (a * a - 1.) * u)); let q = sqrt(max(1. - ct * ct, 0.)); let h = b * vec3f(cos(ph) * q, sin(ph) * q, ct); let l = 2. * dot(d, h) * h - d; let nl = sat(dot(l, d)); c += min(textureSampleLevel(t, s, l, 0.).rgb, vec3f(40.)) * nl; w += nl; } return vec4f(c / max(w, 1e-4), textureSampleLevel(t, s, d, 0.).a);
}
