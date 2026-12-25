// Every second pixel's depth in a small texture of its own: the passes that scatter reads all over the picture stay inside the cache.
@group(0) @binding(0) var t_depth: texture_depth_2d;
@group(0) @binding(1) var o: texture_storage_2d<r32float, write>;
@compute @workgroup_size(8, 8) fn main(@builtin(global_invocation_id) id: vec3u) { let m = vec2i(textureDimensions(t_depth)) - 1; textureStore(o, id.xy, vec4f(textureLoad(t_depth, min(vec2i(id.xy) * 2, m), 0), 0., 0., 0.)); }
