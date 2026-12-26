// Clean-up for the half-resolution occlusion and reflections: a small filter that respects edges, then accumulation over time.
@group(0) @binding(0) var<uniform> F: Frame;
@group(0) @binding(1) var t_depth: texture_depth_2d;
@group(0) @binding(3) var t_m: texture_2d<f32>;
@group(0) @binding(4) var t_v: texture_2d<f32>;
@group(0) @binding(5) var t_ao: texture_2d<f32>;
@group(0) @binding(6) var t_ssr: texture_2d<f32>;
@group(0) @binding(7) var t_ao1: texture_2d<f32>;
@group(0) @binding(8) var t_ssr1: texture_2d<f32>;
@group(0) @binding(9) var s_lin: sampler;
@group(0) @binding(10) var t_half: texture_2d<f32>;
@group(0) @binding(11) var t_face: texture_2d<f32>; // directions of every second pixel
@group(1) @binding(0) var o_ao: texture_storage_2d<rgba16float, write>;
@group(1) @binding(1) var o_ssr: texture_storage_2d<rgba16float, write>;
fn wp(uv: vec2f, z: f32) -> vec3f { let q = F.inv_vp * vec4f(uv * vec2f(2., -2.) + vec2f(-1., 1.), z, 1.); return q.xyz / q.w; }
fn sq4(v: vec4f) -> vec4f { return v * v; }
fn soft(c: vec4f) -> vec4f { return vec4f(c.rgb / (1. + lum(c.rgb)), c.a); }
/// Road samples are none of the other surfaces' business.
fn own(c: vec4f) -> vec4f { return select(soft(c), vec4f(0.), c.a < 0.); }
fn hard(c: vec4f) -> vec4f { return vec4f(c.rgb / max(1. - lum(c.rgb), .01), c.a); }
@compute @workgroup_size(8, 8) fn main(@builtin(global_invocation_id) id: vec3u) {
  let t = vec2i(id.xy); let hs = vec2i(textureDimensions(t_ao)); let m1 = vec2i(F.res.xy) - 1; let f = min(big(t, F.small.x), m1); let z = textureLoad(t_half, t, 0).r; if (z <= 0.) { textureStore(o_ao, t, vec4f(0., 0., 0., 1.)); textureStore(o_ssr, t, vec4f(0.)); return; }
  let n = textureLoad(t_face, t, 0).xyz; let mt = textureLoad(t_m, f, 0); let r = mt.x; let uv = (vec2f(f) + .5) * F.res.zw; let pu = uv - textureLoad(t_v, f, 0).xy; let inside = all(pu > vec2f(0.)) && all(pu < vec2f(1.)) && F.origin.w > 0.;
  var a0 = vec4f(0.); var aw = 0.; var a1 = vec4f(0.); var a2 = vec4f(0.); var s0 = vec4f(0.); var sw = 0.; var s1 = vec4f(0.); var s2 = vec4f(0.); let road = u32(mt.w * 255. + .5) == 1u && mt.y > .02; let refl = r < .5 || mt.y > .5; let sr = clamp(r * 18., 0., 6.) * F.small.y; let rot = ign(vec2f(t), F.origin.w) * 2. * PI;
  let cr = cos(rot); let si = sin(rot); for (var y = -1; y <= 1; y++) { for (var x = -1; x <= 1; x++) {
    let q = clamp(t + vec2i(x, y), vec2i(0), hs - 1); let zz = textureLoad(t_half, q, 0).r; let w = exp(-abs(zz / z - 1.) * 60.) * pow(sat(dot(textureLoad(t_face, q, 0).xyz, n)), 8.) + 1e-4; let c = textureLoad(t_ao, q, 0); a0 += c * w; aw += w; a1 += c; a2 += c * c;
    if (refl && !road) { let e = own(textureLoad(t_ssr, q, 0)); s1 += e; s2 += e * e; if (x != 0 || y != 0) { let k = vec2f(f32(x), f32(y)) * sr; let kk = vec2f(k.x * cr - k.y * si, k.x * si + k.y * cr); let qq = clamp(t + vec2i(round(kk)), vec2i(0), hs - 1); let ww = exp(-abs(textureLoad(t_half, qq, 0).r / z - 1.) * 30.) * pow(sat(dot(textureLoad(t_face, qq, 0).xyz, n)), 32.); s0 += own(textureLoad(t_ssr, qq, 0)) * ww; sw += ww; } else { s0 += e * 2.; sw += 2.; } }
  } }
  if (road) {
    // The road's reflection lobe (GGX), projected to the screen from this eye: tilting a facet by an angle swings the ray twice as far in the
    // plane of view, but only by the sine of the grazing angle across it. That is what draws lights out into streaks on wet stone.
    // Things that touch the road are reflected sharply and far ones softly, so every sample counts by how far away it hit.
    let p = wp(uv, z); let V0 = F.cam.xyz - p; let dist = length(V0); let V = V0 / dist; let gr = sat(dot(n, V)); let al = r * r;
    let q1 = wp(uv + vec2f(0., F.small.x) * F.res.zw, z); let per = max(length(normalize(q1 - F.cam.xyz) + V), 1e-6);
    let a4 = F.vp * vec4f(p, 1.); let b4 = F.vp * vec4f(p + n * dist * .02, 1.); let up = normalize((b4.xy / b4.w - a4.xy / a4.w) * vec2f(f32(hs.x), -f32(hs.y)) + vec2f(0., -1e-5)); let sd = vec2f(-up.y, up.x);
    let scale = select(2. * al / per, 0., F.jitter.z > 7.5); var c4 = vec4f(0.); var w4 = 0.; let N = select(28, 128, F.jitter.w > .5);
    var tn = vec2f(cos(rot), sin(rot));
    for (var i = 0; i < N; i++) {
      let sg = select(1., .28, (i & 1) == 1); let u = (f32(i) + fract(rot * .5)) / f32(N) * .96; let y = sqrt(u / (1. - u)) * sg; let dr = tn; tn = vec2f(-.737369 * tn.x - .675490 * tn.y, .675490 * tn.x - .737369 * tn.y);
      let o = (up * dr.x + sd * dr.y * gr) * y * scale; let qq = t + vec2i(round(o)); if (any(qq < vec2i(0)) || any(qq >= hs)) { continue; }
      let e = textureLoad(t_ssr, qq, 0); let ea = -1. - e.a; if (ea < 0.) { continue; } let f = floor(ea) / 15.; let k = select(1., max(fract(ea) / .95, .03), ea > 0.);
      let pm = .5 / sq(1. + y * y) + .5 / (.0784 * sq(1. + y * y / .0784)); let w = min(1. / (k * k * sq(1. + y * y / (k * k))) / pm, 8.); c4 += vec4f(e.rgb * f, f) * w; w4 += w;
    }
    s0 = soft(c4 / max(w4, 1e-4)); sw = 1.; let m9 = s0 * 9.; s1 = m9; s2 = (s0 * s0 + sq4(s0 * .35 + .01)) * 9.;
  }
  a0 /= aw; a1 /= 9.; let asg = sqrt(max(a2 / 9. - a1 * a1, vec4f(0.))) * 1.4 + .02; var ah = a0; var sh = vec4f(0.); if (inside) { ah = clamp(textureSampleLevel(t_ao1, s_lin, pu, 0.), min(a1 - asg, a0), max(a1 + asg, a0)); } textureStore(o_ao, t, mix(ah, a0, .12));
  if (!refl) { textureStore(o_ssr, t, vec4f(0.)); return; } s0 /= sw; s1 /= 9.; let ssg = sqrt(max(s2 / 9. - s1 * s1, vec4f(0.))) * 1.3 + .004; sh = s0; if (inside) { sh = clamp(soft(textureSampleLevel(t_ssr1, s_lin, pu, 0.)), min(s1 - ssg, s0), max(s1 + ssg, s0)); }
  let sp = length((uv - pu) * F.res.xy); textureStore(o_ssr, t, hard(mix(sh, s0, select(clamp(select(.10, .07, road) + sp * .004, .07, .25), 1., F.jitter.z > 7.5))));
}
