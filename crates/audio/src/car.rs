//! The car itself: engine, turbo, gearbox, tyres, wind and nitro.
//!
//! Nothing is a recording: the engine is made in `engine.rs` from measurements of real ones, the rest from what each part does.
use crate::dsp::*;
use crate::engine::{Demand, Engine};
use crate::tyre::{Slide, Tyres};
use crate::State;

/// Kept beside the measured voices: rev limit and idle, the turbo and how fast it wakes, how much it flutters on a shut throttle, the
/// roar of the intake, how unevenly it idles and how much fuel it spits on the overrun.
struct Spec { red: f32, idle: f32, turbo: f32, wake: f32, flutter: f32, intake: f32, lump: f32, spit: f32, rasp: f32 }
/// Revs as heard. The meter hovers near the top, so the note is spread wider below it: more to rise through, and more weight on the way.
pub fn pitch(rev: f32) -> f32 { rev.max(0.0).powf(1.35) }
pub const RED: [f32; 6] = [7500.0, 8200.0, 7000.0, 7200.0, 8200.0, 8000.0];
const SPECS: [Spec; 6] = [
    Spec { red: RED[0], idle: 900.0, turbo: 0.85, wake: 2.8, flutter: 1.0, intake: 0.5, lump: 0.05, spit: 0.05, rasp: 0.6 },
    Spec { red: RED[1], idle: 1000.0, turbo: 0.0, wake: 1.0, flutter: 0.0, intake: 1.35, lump: 0.05, spit: 0.03, rasp: 0.8 },
    Spec { red: RED[2], idle: 750.0, turbo: 1.0, wake: 1.7, flutter: 0.15, intake: 0.5, lump: 0.03, spit: 0.05, rasp: 0.45 },
    Spec { red: RED[3], idle: 750.0, turbo: 0.95, wake: 2.2, flutter: 0.75, intake: 0.5, lump: 0.03, spit: 0.05, rasp: 0.5 },
    Spec { red: RED[4], idle: 900.0, turbo: 0.75, wake: 2.4, flutter: 0.35, intake: 0.6, lump: 0.16, spit: 0.09, rasp: 1.0 },
    Spec { red: RED[5], idle: 950.0, turbo: 0.95, wake: 2.6, flutter: 1.0, intake: 0.65, lump: 0.05, spit: 0.07, rasp: 0.6 },
];

pub struct Car {
    sr: f32, rng: Rng, spec: usize,
    engine: Engine, rpm: [Lp; 2], load: Lp,
    /// Blip of the throttle while a lower gear goes in, the rev limiter's clock, brake pads on their discs.
    blip: f32, limit: f32, over: f32, pads: [Svf; 2], squeeze: Lp, disc: f32,
    cut: f32, gear: f32, pop: f32, pop_k: f32, intake: Svf,
    spool: f32, whistle: f32, hiss: Svf, blow: f32, blow_t: f32, valve: Svf, gear_ph: f32,
    tyres: Tyres, pink: [Pink; 3], water: [Svf; 2], slip: Lp,
    wind: [Svf; 2], gust: Lp, road: [Lp; 2],
    jet: [Svf; 4], burn: Lp, flick: Lp, purge: f32, puff: Svf, click: f32, held: f32, sub: f32,
    near: Lp,
    /// The tyres' part of the block.
    quiet: Vec<[f32; 2]>,
}

impl Car {
    pub fn new(sr: f32) -> Self {
        Car {
            sr, rng: Rng(0x5EED), spec: 0, engine: Engine::new(sr), rpm: [Lp { y: 0.14 }; 2], load: Lp::default(), blip: 0.0, limit: 0.0, over: 0.0, pads: [Svf::new(1150.0, 2.2, sr), Svf::new(2650.0, 5.0, sr)], squeeze: Lp::default(), disc: 0.0, cut: 0.0, gear: 1.0, pop: 0.0, pop_k: 0.0, intake: Svf::new(700.0, 0.8, sr),
            spool: 0.0, whistle: 0.0, hiss: Svf::new(6000.0, 6.0, sr), blow: 0.0, blow_t: 0.0, valve: Svf::new(2000.0, 1.4, sr), gear_ph: 0.0,
            tyres: Tyres::new(sr), pink: Default::default(), water: [Svf::new(3400.0, 0.6, sr), Svf::new(4100.0, 0.6, sr)], slip: Lp::default(),
            wind: [Svf::new(420.0, 0.7, sr), Svf::new(520.0, 0.7, sr)], gust: Lp::default(), road: [Lp::default(); 2],
            jet: [Svf::new(210.0, 0.8, sr), Svf::new(760.0, 0.9, sr), Svf::new(4200.0, 0.7, sr), Svf::new(1200.0, 14.0, sr)], burn: Lp::default(), flick: Lp::default(), purge: 0.0, puff: Svf::new(3000.0, 0.8, sr), click: 0.0, held: 0.0, sub: 0.0, near: Lp::default(), quiet: vec![[0.0; 2]; 128],
        }
    }
    pub fn backfire(&mut self, k: f32) { self.pop = self.pop.max(k); self.pop_k = 1.0; }
    /// The valve opens: a click from the solenoid, then gas.
    pub fn light(&mut self) { self.click = 1.0; self.held = 0.0; }

    /// Adds one block. `dry` is what the listener hears directly; the car is always close, so its echo is taken from the same signal.
    pub fn run(&mut self, s: &State, out: &mut [[f32; 2]]) {
        let sr = self.sr; self.spec = s.voice as usize % 6; let sp = &SPECS[self.spec]; let dt = 1.0 / sr;
        // block-rate controls
        let shifted = s.gear != self.gear; if shifted { if s.gear > self.gear { self.cut = 0.085; } else { self.blip = 1.0; } self.gear = s.gear; }
        let gas = if self.cut > 0.0 { 0.0 } else { s.throttle.max(s.burn).max(if s.sliding > 0.5 { 0.12 } else { 0.0 }) };
        let was = self.load.y;
        let k_r = pole(16.0, sr); let k_l = pole(if self.cut > 0.0 { 60.0 } else { 14.0 }, sr); let k_s = pole(9.0, sr);
        let rate = s.rate.clamp(0.2, 1.0);
        let quiet = pole(7.0, sr);
        // tyres
        let dry = 1.0 - smooth(0.05, 0.6, s.wet); let v = s.slide; self.quiet.resize(out.len(), [0.0; 2]); self.quiet.fill([0.0; 2]);
        self.tyres.run(&Slide { rear: v, front: s.front_slide, speed: s.speed, slip: s.slip, heat: s.heat, locked: s.locked, gas: s.throttle, dry, rate }, sr, &mut self.quiet);
        // air
        let air = smooth(8.0, 62.0, s.speed); self.wind[0].set(260.0 + 900.0 * air + 400.0 * self.gust.y, 0.75, sr); self.wind[1].set(300.0 + 1000.0 * air - 380.0 * self.gust.y, 0.75, sr);
        let r0 = self.rpm[1].y; self.intake.set(300.0 + 900.0 * r0 + 250.0 * sp.rasp, 0.9, sr);
        self.hiss.set(3000.0 + 6000.0 * self.spool, 5.0, sr); self.valve.set(lerp(900.0, 2600.0, (self.blow * 1.4).min(1.0)), 1.3, sr);
        self.jet[0].set(170.0 + 90.0 * self.burn.y, 0.8, sr); self.jet[1].set(560.0 + 520.0 * self.burn.y, 0.9, sr); self.jet[3].set(900.0 + 1500.0 * smooth(0.0, 1.6, self.held), 13.0, sr); self.puff.set(1200.0 + 5200.0 * self.purge, 0.8, sr);
        let (k_e, k_40, k_20) = (pole(900.0, sr), pole(34.0, sr), pole(18.0, sr));
        for (at, o) in out.iter_mut().enumerate() {
            let w = self.rng.n(); let w2 = self.rng.n();
            // --- engine ---
            let g = self.rpm[0].run(s.rpm, k_r); let base = self.rpm[1].run(g, k_r).max(0.02); if self.cut > 0.0 { self.cut -= dt; }
            // heel and toe: a stab of throttle lifts the revs to meet the lower gear
            self.blip = (self.blip - dt * 5.5).max(0.0); let stab = (self.blip * 3.1416).sin().max(0.0); let rev = base * (1.0 + 0.07 * stab); let load = self.load.run(gas.max(stab * 0.85), k_l);
            // on the limiter the spark goes out and comes back, many times a second
            if base > 1.008 && load > 0.55 { self.over += dt; } else { self.over = (self.over.min(1.6) - dt * 0.8).max(0.0); } let held = self.over > 0.12 && self.over < 0.75; if held { self.limit += 13.0 * dt; self.limit -= self.limit.floor(); } let out_ = held && self.limit < 0.42;
            let hz = (sp.red * pitch(rev)).max(sp.idle) * rate / 120.0; if self.pop_k > 0.0 { self.pop_k -= dt * 9.0; if self.pop_k <= 0.0 { self.pop = 0.0; self.pop_k = 0.0; } }
            let shut = smooth(0.30, 0.06, load) * smooth(0.40, 0.62, rev); let spit = sp.spit * shut + if out_ { 0.12 } else { 0.0 };
            let ([el, er], raw) = self.engine.run(self.spec, &Demand { hz, load, rev, lump: sp.lump, crackle: spit, bang: self.pop * self.pop_k * self.pop_k, cut: out_ || self.cut > 0.0 }, dt);
            // a loud exhaust overloads the air around it: the peaks round off and the middle fills in
            let drive = 2.0 + 2.2 * load + 0.8 * s.burn; let (ml, mr) = ((tanh(el * drive + 0.12) - 0.119) * 0.62, (tanh(er * drive + 0.12) - 0.119) * 0.62);
            let suck = self.intake.bp(raw * (0.5 + 0.7 * w)) * load * load * sp.intake * (0.25 + 0.75 * rev) * 0.42;
            // --- turbo and gears ---
            let goal = load * smooth(0.25, 0.75, rev); self.spool += (goal - self.spool) * dt * if goal > self.spool { sp.wake } else { 1.5 };
            let mut fx = 0.0; if sp.turbo > 0.0 {
                self.whistle += (2400.0 + 5200.0 * self.spool) * rate * dt; self.whistle -= self.whistle.floor();
                fx += (sint(self.whistle) * 0.006 + sint(self.whistle * 0.5) * 0.003 + self.hiss.bp(w) * 0.028) * self.spool * self.spool * sp.turbo;
                if self.blow > 0.001 { self.blow_t += dt; self.blow *= 1.0 - dt * lerp(9.0, 5.5, sp.flutter); let f = 27.0 - 26.0 * self.blow_t.min(0.5); let fl = 0.5 + 0.5 * sint(self.blow_t * f); let a = lerp(1.0, fl * fl * 1.6, sp.flutter); fx += self.valve.bp(w) * self.blow * a * 0.85 * sp.turbo; }
            }
            self.gear_ph += s.speed * 5.6 * rate * dt; self.gear_ph -= self.gear_ph.floor(); fx += (sint(self.gear_ph) * 0.5 + sint(self.gear_ph * 2.0) * 0.3) * 0.010 * smooth(6.0, 40.0, s.speed) * (0.4 + 0.6 * load);
            let mut l = ml * 0.68 + suck * 0.8 + fx; let mut r = mr * 0.68 + suck * 0.72 + fx;
            // --- brakes ---
            let sq = self.squeeze.run(s.brake * smooth(2.0, 14.0, s.speed), k_s); if sq > 0.002 { self.disc += s.speed * 0.52 * rate * dt; self.disc -= self.disc.floor(); let y = (self.pads[0].bp(w2) * 0.55 + self.pads[1].bp(w) * 0.22) * sq * (0.75 + 0.25 * sint(self.disc)) * 0.24; l += y; r += y * 0.85; }
            // --- tyres ---
            l += self.quiet[at][0]; r += self.quiet[at][1]; let sl = self.slip.run(smooth(0.8, 12.0, v), k_s); let pk = self.pink[0].next(w); let pk2 = self.pink[1].next(w2);
            let wet = (1.0 - dry) * (0.35 * smooth(4.0, 45.0, s.speed) + 0.65 * sl); if wet > 0.001 { l += self.water[0].bp(w) * wet * 0.16 + self.water[0].low * wet * 0.03; r += self.water[1].bp(w2) * wet * 0.16 + self.water[1].low * wet * 0.03; }
            // --- wind and road ---
            let gu = self.gust.run(w2 * 40.0, dt * 3.0).clamp(-1.0, 1.0); let a = air * air * 0.30 * (1.0 + 0.4 * gu) * (1.0 - 0.6 * s.tunnel);
            l += self.wind[0].bp(pk) * a; r += self.wind[1].bp(pk2) * a; let rd = smooth(2.0, 45.0, s.speed) * 0.28; l += self.road[0].run(pk, k_e * 0.16) * rd; r += self.road[1].run(pk2, k_e * 0.16) * rd;
            // --- nitro ---
            let b = self.burn.run(s.burn, quiet); self.sub += 46.0 * dt; if self.sub >= 1000.0 { self.sub -= 1000.0; }
            if s.burn > 0.05 { self.held += dt; self.purge = b; } else if self.purge > 0.001 { self.purge *= 1.0 - 3.6 * dt; }
            if b > 0.002 {
                let fl = 1.0 + 4.5 * self.flick.run(w2, k_40); let x = pk * 1.7;
                let y = self.jet[0].bp(x) * 1.25 + self.jet[1].bp(x) * 0.95 + self.jet[2].bp(w) * 0.16; let y = tanh(y * fl * 1.7) * 0.34 + self.jet[3].bp(w2) * 0.24 * smooth(0.1, 1.2, self.held) + sint(self.sub) * 0.16;
                l += y * b; r += (y * 0.92 + self.jet[1].low * 0.05) * b;
            } else { self.flick.run(w2, k_20); }
            if self.click > 0.0005 { self.click *= 1.0 - 210.0 * dt; let y = w * self.click * self.click * 0.7 + sint(self.sub * 21.0) * self.click * 0.4; l += y; r += y; }
            if s.burn < 0.05 && self.purge > 0.002 { let y = self.puff.bp(w) * self.purge * 0.5; l += y; r += y; }
            let gone = self.near.run(1.0 - s.quiet, k_s * 0.4); o[0] += l * gone; o[1] += r * gone;
        }
        // a throttle snapped shut leaves the turbo pushing against a closed door
        if was - self.load.y > 0.004 && gas < 0.15 && self.spool > 0.35 && self.blow < 0.05 { self.blow = self.spool; self.blow_t = 0.0; }
    }
}
