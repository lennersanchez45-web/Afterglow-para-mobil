// Damp asphalt scatters its reflections widely, so each spot was only sparsely sampled: here it gets a share of what its neighbours found.
// Lights blend this in by how rough the road is; puddles and everything else never look at it.
@group(0) @binding(0) var<uniform> F: Frame;
@group(0) @binding(1) var t_ssr: texture_2d<f32>;
@group(0) @binding(2) var t_m: texture_2d<f32>;
@group(0) @binding(3) var o: texture_storage_2d<rgba16float, write>;
@compute @workgroup_size(8, 8) fn main(@builtin(global_invocation_id) id: vec3u) {
  let t = vec2i(id.xy); let hs = vec2i(textureDimensions(t_ssr)) - 1; if (any(t > hs)) { return; } let mx = vec2i(F.res.xy) - 1;
  let m = textureLoad(t_m, min(big(t, F.small.x), mx), 0); let c = textureLoad(t_ssr, t, 0); if (u32(m.w * 255. + .5) != 1u || m.x < .08 || (m.x > .5 && m.y < .5)) { textureStore(o, t, c); return; }
  var sm = c; var sw = 1.;
  for (var y = -1; y <= 1; y++) { for (var x = -1; x <= 1; x++) { let q = clamp(t + vec2i(x, y) * 2, vec2i(0), hs); let nm = textureLoad(t_m, min(big(q, F.small.x), mx), 0); let w = select(0., smoothstep(.10, .02, abs(nm.x - m.x)), u32(nm.w * 255. + .5) == 1u); let e = textureLoad(t_ssr, q, 0); let k = w / (1. + lum(e.rgb)); sm += e * k; sw += k; } }
  textureStore(o, t, sm / sw);
}
