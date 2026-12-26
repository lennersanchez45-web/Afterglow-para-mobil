// The light volume is marched sparsely, with a different starting step at every point; averaging neighbours at the same distance turns those few
// steps into many and brings the result up to half size without smearing it over edges.
@group(0) @binding(0) var t_raw: texture_2d<f32>;
@group(0) @binding(1) var t_half: texture_2d<f32>;
@group(0) @binding(2) var o: texture_storage_2d<rgba16float, write>;
@group(0) @binding(3) var<uniform> F: Frame;
@compute @workgroup_size(8, 8) fn main(@builtin(global_invocation_id) id: vec3u) {
  let t = vec2i(id.xy); let m = vec2i(textureDimensions(t_half)) - 1; if (any(t > m)) { return; } let mr = vec2i(textureDimensions(t_raw)) - 1; let z = textureLoad(t_half, t, 0).r; let at = fog_at(F.origin.w); let b = (t - at + 1) >> vec2u(1u); var c = vec4f(0.); var w = 0.;
  for (var y = -1; y <= 1; y++) { for (var x = -1; x <= 1; x++) { let q = clamp(b + vec2i(x, y), vec2i(0), mr); let h = min(q * 2 + at, m); let d = vec2f(h - t); let zz = textureLoad(t_half, h, 0).r; let k = exp(-abs(zz - z) / max(max(z, zz), 1e-6) * 5.) * max(1. - .075 * dot(d, d), .02) + 1e-4; c += textureLoad(t_raw, q, 0) * k; w += k; } }
  textureStore(o, t, c / w);
}
