@group(0) @binding(0) var t: texture_2d<f32>;
@group(0) @binding(1) var s: sampler;
struct V { @builtin(position) p: vec4f, @location(0) uv: vec2f }
@vertex fn vs(@builtin(vertex_index) i: u32) -> V { let uv = vec2f(f32((i << 1u) & 2u), f32(i & 2u)); return V(vec4f(uv * vec2f(2., -2.) + vec2f(-1., 1.), 0., 1.), uv); }
@fragment fn fs(v: V) -> @location(0) vec4f { return textureSampleLevel(t, s, v.uv, 0.); }
