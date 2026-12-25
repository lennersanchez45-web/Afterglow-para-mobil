// The finished photo, from the sheet it was gathered on to the screen. A breath of noise keeps smooth skies from showing steps.
@group(0) @binding(0) var t: texture_2d<f32>;
@group(0) @binding(1) var s: sampler;
@vertex fn vs(@builtin(vertex_index) i: u32) -> @builtin(position) vec4f { let u = vec2f(f32((i << 1u) & 2u), f32(i & 2u)); return vec4f(u * 2. - 1., 0., 1.); }
@fragment fn fs(@builtin(position) p: vec4f) -> @location(0) vec4f { let n = fract(52.9829189 * fract(dot(p.xy, vec2f(.06711056, .00583715)))) - .5; return vec4f(textureLoad(t, vec2i(p.xy), 0).rgb + n / 255., 1.); }
