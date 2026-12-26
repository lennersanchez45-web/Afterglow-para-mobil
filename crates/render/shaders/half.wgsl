// Every second pixel's depth, and which way its surface faces, in small textures of their own: the passes that scatter reads all over the
// picture stay inside the cache and need not unpack anything. The fourth number of the direction is 1 on leaves, which let light through.
@group(0) @binding(0) var t_depth: texture_depth_2d;
@group(0) @binding(1) var o: texture_storage_2d<r32float, write>;
@group(0) @binding(2) var t_n: texture_2d<f32>;
@group(0) @binding(3) var on: texture_storage_2d<rgba16float, write>;
@compute @workgroup_size(8, 8) fn main(@builtin(global_invocation_id) id: vec3u) { let m = vec2i(textureDimensions(t_depth)) - 1; let k = f32(textureDimensions(t_depth).x) / f32(textureDimensions(o).x); let t = min(big(vec2i(id.xy), select(select(3., 2.5, k < 2.75), 2., k < 2.25)), m); let n = textureLoad(t_n, t, 0); textureStore(o, id.xy, vec4f(textureLoad(t_depth, t, 0), 0., 0., 0.)); textureStore(on, id.xy, vec4f(oct_dec(n.xy), select(0., 1., n.z > 0. && n.w > .5))); }
