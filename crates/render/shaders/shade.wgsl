// Finds where the edges of shadows are. Every eight by eight pixels get a note: all in the sun (1), all in the shade (2), or both (3);
// nothing seen (0). Only the last two kinds of tile need soft edges worked out pixel by pixel.
@group(0) @binding(0) var<uniform> F: Frame;
@group(0) @binding(1) var t_half: texture_2d<f32>;
@group(0) @binding(2) var t_face: texture_2d<f32>;
@group(0) @binding(3) var t_shadow: texture_depth_2d_array;
@group(0) @binding(4) var<storage, read_write> O: array<u32>;
var<workgroup> note: array<atomic<u32>, 4>;
fn turn(d: vec2f) -> vec2f { return vec2f(-.737369 * d.x - .675490 * d.y, .675490 * d.x - .737369 * d.y); }
fn look(p: vec3f, n: vec3f, j: f32) -> u32 { // the first step of shadow_in() in light.wgsl: anything in the way?
  for (var c = 0; c < 3; c++) {
    let ts = array<f32, 3>(.018, .055, .20)[c]; let q = F.shadow[c] * vec4f(p + n * ts * (1.2 + 2.2 * (1. - sat(dot(n, F.light.xyz)))), 1.); let uv = q.xy * vec2f(.5, -.5) + .5; let mar = .02 + .03 * j; if (any(uv < vec2f(mar)) || any(uv > vec2f(1. - mar)) || q.z > .985 || q.z < .01) { continue; }
    let sz = f32(textureDimensions(t_shadow).x); let wr = array<f32, 3>(1., .34, .10)[c]; var dr = vec2f(cos(j * 2. * PI), sin(j * 2. * PI)); var bn = 0;
    // The very spot counts too: a fleck of sun between leaves is smaller than the circle searched, and on bodywork its edge is sharp.
    if (textureLoad(t_shadow, vec2i(uv * sz), c, 0) > q.z + .0004) { bn++; }
    let S = select(5, 20, fract(F.jitter.w) > .1); for (var i = 0; i < S; i++) { let o = dr * sqrt((f32(i) + .5) / f32(S)) * wr * .032; dr = turn(dr); if (textureLoad(t_shadow, vec2i((uv + o) * sz), c, 0) > q.z + .0006) { bn++; } }
    return select(3u, select(1u, 2u, bn > S), bn == 0 || bn > S);
  }
  return 1u;
}
@compute @workgroup_size(8, 8) fn main(@builtin(global_invocation_id) id: vec3u, @builtin(local_invocation_id) l: vec3u, @builtin(workgroup_id) g: vec3u, @builtin(local_invocation_index) at: u32) {
  let m = vec2i(textureDimensions(t_half)) - 1; let t = vec2i(id.xy);
  if (all(t <= m)) { let z = textureLoad(t_half, t, 0).r; if (z > 0.) {
    let nn = textureLoad(t_face, t, 0); let n = nn.xyz; if (dot(n, F.light.xyz) > -.05 || nn.w > .5) {
      let q = F.inv_vp * vec4f((vec2f(big(t, F.small.x)) + .5) * F.res.zw * vec2f(2., -2.) + vec2f(-1., 1.), z, 1.); atomicOr(&note[l.x / 4u + l.y / 4u * 2u], look(q.xyz / q.w, n, ign(vec2f(id.xy), F.origin.w))); } } }
  workgroupBarrier(); if (at < 4u) { let k = g.xy * 2u + vec2u(at & 1u, at >> 1u); let w = shade_w(textureDimensions(t_half).x); if (k.x < w) { O[k.y * w + k.x] = atomicLoad(&note[at]); } }
}
