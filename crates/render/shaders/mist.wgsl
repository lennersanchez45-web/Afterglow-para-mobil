// The light volume is marched with a different starting step in every pixel; averaging neighbours at the same distance turns those few steps into many.
@group(0) @binding(0) var t_raw: texture_2d<f32>;
@group(0) @binding(1) var t_half: texture_2d<f32>;
@group(0) @binding(2) var o: texture_storage_2d<rgba16float, write>;
@compute @workgroup_size(8, 8) fn main(@builtin(global_invocation_id) id: vec3u) {
  let t = vec2i(id.xy); let m = vec2i(textureDimensions(t_raw)) - 1; if (any(t > m)) { return; } let z = textureLoad(t_half, t, 0).r; var c = vec4f(0.); var w = 0.;
  for (var y = -2; y <= 2; y++) { for (var x = -2; x <= 2; x++) { let q = clamp(t + vec2i(x, y), vec2i(0), m); let zz = textureLoad(t_half, q, 0).r; let k = exp(-abs(zz - z) / max(max(z, zz), 1e-6) * 5.) * (1. - .09 * f32(x * x + y * y)) + 1e-4; c += textureLoad(t_raw, q, 0) * k; w += k; } }
  textureStore(o, t, c / w);
}
