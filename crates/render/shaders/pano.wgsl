@group(0) @binding(0) var<uniform> F: Frame;
@group(0) @binding(1) var t_noise: texture_2d<f32>;
@group(0) @binding(2) var s_lin: sampler;
@group(0) @binding(3) var t_atmo: texture_2d<f32>;
@group(0) @binding(4) var t_cloud: texture_2d_array<f32>;
@group(0) @binding(5) var s_rep: sampler;
@vertex fn vs(@builtin(vertex_index) i: u32) -> @builtin(position) vec4f { return vec4f(f32((i << 1u) & 2u) * 2. - 1., 1. - f32(i & 2u) * 2., 0., 1.); }
@fragment fn fs(@builtin(position) p: vec4f) -> @location(0) vec4f { return vec4f(clouds(pano_dir(p.xy / vec2f(1024., 512.)), sky_base(pano_dir(p.xy / vec2f(1024., 512.)))), 1.); }
