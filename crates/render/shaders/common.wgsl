struct Frame {
  vp: mat4x4f, vp_nj: mat4x4f, inv_vp: mat4x4f, prev_vp: mat4x4f,
  shadow: array<mat4x4f, 3>,
  cam: vec4f,        // xyz camera (render space), w time
  light: vec4f,      // direction towards the key light (sun or moon), w angular softness
  light_col: vec4f,  // key light colour, w = 1 when it is the sun
  sun: vec4f,        // true sun direction, w disc brightness
  zenith: vec4f,     // w star brightness
  mid: vec4f,        // w cloud cover
  horizon: vec4f,    // w how brightly sunlit air shows
  glow: vec4f,       // w golden hour 0..1
  cloud_lit: vec4f,  // w lightning
  cloud_dark: vec4f, // w near plane
  res: vec4f,        // render size, 1/size
  jitter: vec4f,     // xy current jitter in uv, z debug view, w offline picture (more reflection samples)
  origin: vec4f,     // render origin in the world, w frame index
  weather: vec4f,    // wetness, rain, mist density, night 0..1
  fog: vec4f,        // fog colour, w height falloff
  gi: vec4f,         // first probe cell (absolute), w cell size
  gi_prev: vec4f,    // first cell last frame, w hysteresis
  hc: vec4f,         // height cache centre xz (render space), z size, w lowest height
  car: vec4f,        // position, w brake light
  car_fwd: vec4f,    // w headlights
  car_misc: vec4f,   // speed, slip, afterglow, output is hdr
  counts: vec4f,     // light count, quality, tunnel 0..1, dt
  atm: vec4f,        // mood tint of the scattered light, w sunlight strength
  night_lo: vec4f,   // night glow near the horizon, w haze per km
  night_hi: vec4f,   // night glow overhead, w ray strength
  cloudp: vec4f,     // cover, density, cirrus, ground shadow strength
  cdrift: vec4f,     // cloud offset xz in km, w gusts
  clight: vec4f,     // light direction as seen from cloud height
  out: vec4f,        // output size, 1/size
  cube_at: array<vec4f, 6>, // where each side of the captured surroundings was seen from
  fine: vec4f,       // texture detail bias, standing water, lightning bearing and shape (0 = none)
  fire: array<vec4f, 4>,   // per tail pipe: mouth + flame length, direction + brightness
  fire_a: vec4f,     // how far the air bends the tip, w gas travelled
  fire_b: vec4f,     // nitro 0..1, orange licks, seed, radius
  fire_s: array<vec4f, 4>, // on screen, root and tip: both flames, then both mirror images
  fire_v: vec4f,     // screen motion of the flame, and of its mirror image
  fire_r: vec4f,     // their widths on screen, z burning or not
  sky_a: vec4f,      // the older cloud picture: how far the clouds have moved since (km), its layer, how much of the newer one shows
  sky_b: vec4f,      // the newer one: the same, its layer; w and small.w: how far the middle of the far shadow map has fallen behind
  hill: mat4x4f,     // the hills seen from the sun
  car_up: vec4f,     // which way is up on the piece of road the car stands on
  small: vec4f,      // pixels per pixel of the small helper pictures (2 to 3), 1 / that, where in its cell the sampled one lies
}
const PI = 3.14159265;
const GN = vec3f(48., 12., 48.);
const EMAX = 40.;
/// What deep sea gives back of the light that falls on it.
const DEEP = vec3f(.0055, .052, .076);
const TILES = vec2u(24u, 14u);
const FINE = vec2u(64u, 40u);
fn fine_at(uv: vec2f) -> u32 { let t = min(vec2u(max(uv, vec2f(0.)) * vec2f(FINE)), FINE - 1u); return t.y * FINE.x + t.x; }
fn tile_at(uv: vec2f) -> u32 { let t = min(vec2u(max(uv, vec2f(0.)) * vec2f(TILES)), TILES - 1u); return t.y * TILES.x + t.x; }
fn sq(x: f32) -> f32 { return x * x; }
fn lum(c: vec3f) -> f32 { return dot(c, vec3f(.2126, .7152, .0722)); }
fn sat(x: f32) -> f32 { return clamp(x, 0., 1.); }
fn sat3(x: vec3f) -> vec3f { return clamp(x, vec3f(0.), vec3f(1.)); }
fn hash21(p: vec2f) -> f32 { var q = fract(vec3f(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
fn hash22(p: vec2f) -> vec2f { return vec2f(hash21(p), hash21(p.yx * 1.37 + 19.19)); }
fn hash11(p: f32) -> f32 { return hash21(vec2f(p, p * 1.7 + 3.1)); }
fn oct_enc(n: vec3f) -> vec2f { let p = n.xy / (abs(n.x) + abs(n.y) + abs(n.z)); let w = (1. - abs(p.yx)) * select(vec2f(-1.), vec2f(1.), p >= vec2f(0.)); return select(w, p, n.z >= 0.) * .5 + .5; }
fn oct_dec(e: vec2f) -> vec3f { let f = e * 2. - 1.; var n = vec3f(f, 1. - abs(f.x) - abs(f.y)); let t = sat(-n.z); n.x += select(t, -t, n.x >= 0.); n.y += select(t, -t, n.y >= 0.); return normalize(n); }
// Interleaved gradient noise, animated so temporal filtering averages it out.
fn ign(p: vec2f, f: f32) -> f32 { let q = p + 5.588238 * (f % 64.); return fract(52.9829189 * fract(.06711056 * q.x + .00583715 * q.y)); }
fn pano_uv(d: vec3f) -> vec2f { let e = asin(clamp(d.y, -1., 1.)) / (PI * .5); return vec2f(atan2(d.z, d.x) / (2. * PI) + .5, .5 - .5 * sign(e) * sqrt(abs(e))); }
fn pano_dir(uv: vec2f) -> vec3f { let t = 1. - 2. * uv.y; let e = sign(t) * t * t * PI * .5; let a = (uv.x - .5) * 2. * PI; return vec3f(cos(e) * cos(a), sin(e), cos(e) * sin(a)); }
// Cloud map: finer towards the sun and the horizon, where the camera looks.
fn cloud_dir(uv: vec2f) -> vec3f { let t = uv.x * 2. - 1.; let a = PI * (.55 * t + .45 * t * t * t); let e = PI * .5 * pow(uv.y, 1.7); return vec3f(cos(e) * cos(a), sin(e), cos(e) * sin(a)); }
/// Distance along a ray to a shell at some height over the round earth, km.
fn shell(d: vec3f, h: f32) -> f32 { let b = 6360. * d.y; return sqrt(b * b + h * (2. * 6360. + h)) - b; }
/// Which way light leaves a droplet or an ice crystal.
fn hg(mu: f32, g: f32) -> f32 { return (1. - g * g) / (4. * PI * pow(1. + g * g - 2. * g * mu, 1.5)); }
fn cbrt(x: f32) -> f32 { return sign(x) * pow(abs(x), 1. / 3.); }
fn cloud_uv(d: vec3f) -> vec2f { let b = atan2(d.z, d.x) / PI / .45; let k = sqrt(b * b * .25 + .0676244); let t = cbrt(b * .5 + k) + cbrt(b * .5 - k); return vec2f(t * .5 + .5, clamp(pow(asin(clamp(d.y, 0., 1.)) / (PI * .5), 1. / 1.7), .001, .999)); }
fn basis(n: vec3f) -> mat3x3f { let s = select(-1., 1., n.z >= 0.); let a = -1. / (s + n.z); let b = n.x * n.y * a; return mat3x3f(vec3f(1. + s * n.x * n.x * a, s * b, -s * n.x), vec3f(b, s + n.y * n.y * a, -n.y), n); }
/// Tiles across, in the notes on where shadows have edges: four small pixels each, `w` of which make a row.
fn shade_w(w: u32) -> u32 { return (w + 3u) / 4u; }
/// The full-size pixel a small one stands for, `k` being how many fit side by side, and the way back: small pixels, for weighing four of them.
fn big(t: vec2i, k: f32) -> vec2i { return vec2i((vec2f(t) + .5) * k - .25); }
/// Which of the four half-size pixels the fog looks at this frame.
fn fog_at(frame: f32) -> vec2i { let k = i32(frame) & 3; return vec2i(((k + 1) >> 1u) & 1, k >> 1u); }
