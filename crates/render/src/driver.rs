//! Whoever is at the wheel: a two-bone inverse kinematic pose, worked out afresh every frame.
//! The model (tools/blender/driver.py) is sitting with its hands at a quarter to three; bones only say how far each part has moved from there.
//! Worked out in the model's own axes (x forward, y left, z up, origin between the hips) and handed over in the game's.
use glam::{vec3, Mat3, Mat4, Quat, Vec3};

pub const BONES: usize = 11;
/// Radius, lean and centre of the steering wheel.
const RIM: f32 = 0.170;
const TILT: f32 = 0.42;
const HUB: Vec3 = vec3(0.372, 0.0, 0.352);
/// Joints of the seated model: chest, neck, head; shoulder and the two arm lengths.
const CHEST: Vec3 = vec3(-0.0932, 0.0, 0.1060);
const NECK: Vec3 = vec3(-0.2673, 0.0, 0.5048);
const HEAD: Vec3 = vec3(-0.2516, 0.0, 0.5961);
const SHOULDER: Vec3 = vec3(-0.2225, 0.180, 0.4420);
const ARM: (f32, f32) = (0.305, 0.262);
/// Hands stay on the rim up to here, radians; beyond it the wheel slides through them.
const REACH: f32 = 0.95;
/// Where each car's driver sits (forward, up) and how big they are, so that a helmet clears the roof. From tools/blender/cars.py, `hip`.
pub const SEAT: [[f32; 3]; 6] = [[-0.0757, 0.3998, 0.965], [-0.1792, 0.4270, 0.965], [-0.2656, 0.4010, 0.965], [-0.0262, 0.4522, 0.965], [-0.2863, 0.3849, 0.9272], [-0.1121, 0.4334, 0.965]];

#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct Pose {
    /// Steering wheel, positive to the right.
    pub wheel: f32,
    /// Head turned to the left, and nodded forward.
    pub look: f32,
    pub nod: f32,
    /// The upper body thrown to the left by the corner.
    pub lean: f32,
}
struct Arm { shoulder: Vec3, elbow: Vec3, wrist: Vec3, upper: Mat3, lower: Mat3 }
fn frame(d: Vec3, h: Vec3) -> Mat3 { let z = d.normalize(); let y = (h - z * h.dot(z)).normalize(); Mat3::from_cols(y.cross(z), y, z) }
/// Arm on side `e` (1 left, -1 right) for a hand that has gone `a` round the rim.
fn arm(e: f32, a: f32, chest: impl Fn(Vec3) -> Vec3) -> Arm {
    let (ax, up) = (vec3(-TILT.cos(), 0.0, TILT.sin()), vec3(TILT.sin(), 0.0, TILT.cos()));
    let th = if e > 0.0 { std::f32::consts::PI } else { 0.0 } + a;
    let out = Vec3::Y * -th.cos() - up * th.sin();
    let tan = out.cross(ax) * e;
    let wrist = HUB + out * RIM + ax * 0.070 + out * 0.041 - tan * 0.031;
    let mut shoulder = chest(SHOULDER * vec3(1.0, e, 1.0));
    // A far reach brings the shoulder forward with it, before the elbow is quite straight.
    let far = (wrist - shoulder).length() - (ARM.0 + ARM.1) * 0.985;
    if far > 0.0 { shoulder += (wrist - shoulder).normalize() * far; }
    let d = wrist - shoulder;
    let l = d.length().min((ARM.0 + ARM.1) * 0.999);
    let u = d.normalize();
    let c = (ARM.0 * ARM.0 + l * l - ARM.1 * ARM.1) / (2.0 * ARM.0 * l);
    let pole = vec3(-0.05, 0.52 * e, -0.86);
    let elbow = shoulder + u * ARM.0 * c + (pole - u * pole.dot(u)).normalize() * ARM.0 * (1.0 - c * c).max(0.0).sqrt();
    let h = (elbow - shoulder).cross(wrist - elbow).normalize();
    Arm { shoulder, elbow, wrist, upper: frame(elbow - shoulder, h), lower: frame(wrist - elbow, h) }
}
/// How far every bone has moved from the sitting model, in the game's axes: root, chest, neck, head, then upper arm, forearm and hand on the left and on the right, and the wheel.
pub fn bones(p: &Pose) -> [Mat4; BONES] {
    let about = |c: Vec3, q: Quat| Mat4::from_translation(c) * Mat4::from_quat(q) * Mat4::from_translation(-c);
    let mv = |to: Vec3, r: Mat3, from: Vec3| Mat4::from_translation(to) * Mat4::from_mat3(r) * Mat4::from_translation(-from);
    let axis = vec3(-TILT.cos(), 0.0, TILT.sin());
    let chest = about(CHEST, Quat::from_rotation_x(-p.lean));
    // The head stays level while the chest leans; the neck takes half of every turn.
    let turn = |k: f32| Quat::from_rotation_z(p.look * k) * Quat::from_rotation_y(p.nod * k) * Quat::from_rotation_x(p.lean * k * 0.8);
    let neck = chest * about(NECK, turn(0.4));
    let head = neck * about(HEAD, turn(0.6));
    let hold = REACH * (p.wheel / REACH).tanh();
    let mut o = [Mat4::IDENTITY; BONES];
    (o[1], o[2], o[3]) = (chest, neck, head);
    for (k, e) in [(4, 1.0), (7, -1.0)] {
        let (was, now) = (arm(e, 0.0, |v| v), arm(e, hold, |v| chest.transform_point3(v)));
        let grip = Quat::from_axis_angle(axis, -hold);
        // The forearm rolls half as far as the hand it carries.
        let roll = Mat3::from_quat(Quat::from_axis_angle((now.wrist - now.elbow).normalize(), hold * 0.45));
        o[k] = mv(now.shoulder, now.upper * was.upper.transpose(), was.shoulder);
        o[k + 1] = mv(now.elbow, roll * now.lower * was.lower.transpose(), was.elbow);
        o[k + 2] = about(HUB, grip);
    }
    o[10] = about(HUB, Quat::from_axis_angle(axis, -p.wheel));
    let c = Mat4::from_cols(Vec3::X.extend(0.0), Vec3::NEG_Z.extend(0.0), Vec3::Y.extend(0.0), glam::Vec4::W);
    o.map(|m| c * m * c.transpose())
}
/// From the driver's own space to the car's.
pub fn seat(car: usize) -> Mat4 { let [x, y, s] = SEAT[car]; Mat4::from_translation(vec3(x, y, 0.36)) * Mat4::from_scale(Vec3::splat(s)) }

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn at_rest_nothing_moves() { for m in bones(&Pose::default()) { assert!(m.abs_diff_eq(Mat4::IDENTITY, 2e-3), "{m}"); } }
    /// Sleeves must stay in the gloves, and gloves on the rim, however the wheel is turned.
    #[test]
    fn arms_hold_together() {
        let g = |v: Vec3| vec3(v.x, v.z, -v.y);
        for i in -30..=30 {
            for lean in [-0.12, 0.0, 0.12] {
                let p = Pose { wheel: i as f32 * 0.1, lean, ..Pose::default() };
                let b = bones(&p);
                for (k, e) in [(4, 1.0), (7, -1.0)] {
                    let rest = arm(e, 0.0, |v| v);
                    let at = |m: usize, v: Vec3| b[m].transform_point3(g(v));
                    assert!(at(1, rest.shoulder).distance(at(k, rest.shoulder)) < 0.05, "shoulder at {i}: {}", at(1, rest.shoulder).distance(at(k, rest.shoulder)));
                    assert!(at(k, rest.elbow).distance(at(k + 1, rest.elbow)) < 3e-3, "elbow at {i}");
                    assert!(at(k + 1, rest.wrist).distance(at(k + 2, rest.wrist)) < 6e-3, "wrist at {i}: {}", at(k + 1, rest.wrist).distance(at(k + 2, rest.wrist)));
                    let palm = HUB + Vec3::Y * RIM * e;
                    assert!((b[k + 2].transform_point3(g(palm)).distance(g(HUB)) - RIM).abs() < 1e-3);
                }
            }
        }
    }
    /// Turning right moves the left hand up, looking left turns the face to the left.
    #[test]
    fn the_right_way_round() {
        let b = bones(&Pose { wheel: 0.6, look: 0.5, ..Pose::default() });
        let left = vec3(HUB.x, HUB.z, -RIM);
        assert!(b[6].transform_point3(left).y > left.y + 0.05 && b[10].transform_point3(left).y > left.y + 0.05);
        assert!(b[3].transform_vector3(Vec3::X).z < -0.3);
    }
}
