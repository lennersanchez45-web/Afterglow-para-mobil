//! The score: liquid drum and bass at 174 beats a minute, written as it plays.
//!
//! Each area has its own chords, instruments and grooves. A run picks its key, its progressions and its melodies from the seed, so no
//! two sound the same. How well the driving goes decides how many layers play. Changes wait for the bar line, the way a DJ would do it.
use crate::dsp::*;
use crate::kit::*;

pub const BPM: f32 = 174.0;

/// A chord as (root above the key note, notes above that root).
type Chord = (i32, &'static [i32]);
const MAJ9: &[i32] = &[4, 7, 11, 14]; const MIN9: &[i32] = &[3, 7, 10, 14]; const ADD9: &[i32] = &[0, 4, 7, 14]; const SUS: &[i32] = &[0, 5, 7, 14]; const DOM: &[i32] = &[4, 10, 14, 21]; const MIN7: &[i32] = &[0, 3, 7, 10]; const MIN11: &[i32] = &[3, 7, 10, 17]; const DOM7: &[i32] = &[0, 4, 7, 10];
// Written in a major key: 0 is home, 9 its relative minor.
const COAST: &[[Chord; 4]] = &[[(5, MAJ9), (7, ADD9), (4, MIN7), (9, MIN9)], [(0, MAJ9), (9, MIN9), (5, MAJ9), (7, SUS)], [(5, MAJ9), (4, MIN7), (2, MIN9), (0, MAJ9)]];
const PASS: &[[Chord; 4]] = &[[(9, MIN9), (5, MAJ9), (2, MIN11), (4, MIN7)], [(2, MIN9), (4, MIN7), (9, MIN11), (7, SUS)], [(9, MIN11), (0, ADD9), (5, MAJ9), (4, MIN7)]];
const CITY: &[[Chord; 4]] = &[[(5, MAJ9), (4, DOM7), (9, MIN9), (7, DOM)], [(5, MAJ9), (7, DOM), (4, MIN7), (9, MIN9)], [(2, MIN9), (7, DOM), (0, MAJ9), (9, MIN9)]];
const BRIDGE: &[[Chord; 4]] = &[[(9, MIN11), (0, ADD9), (7, SUS), (5, MAJ9)], [(5, MAJ9), (0, ADD9), (9, MIN9), (7, ADD9)], [(0, ADD9), (7, SUS), (9, MIN11), (5, MAJ9)]];
/// When the sun is nearly gone.
const DUSK: &[[Chord; 4]] = &[[(9, MIN9), (5, MAJ9), (0, ADD9), (7, ADD9)], [(5, MAJ9), (7, ADD9), (9, MIN9), (9, MIN11)]];
const PENTA: [i32; 5] = [0, 2, 4, 7, 9];

/// Kick, snare, ghost notes, each as sixteen characters a bar; digits are loudness.
const GROOVES: [[&str; 3]; 7] = [
    ["9.........8.....", "....9.......9...", ".......2.2.....3"],
    ["9..5......8.....", "....9.......9...", ".......3.......2"],
    ["9.8.......87....", "....9.......9...", ".......3.4....3."],
    ["9.....6...8.....", "....9.......9...", ".2.....3.3.....3"],
    ["9.........8..5..", "....9.......9...", ".......3.2.2...."],
    ["9.7.......9.....", "....9..5.5..9..5", "......2........."],
    ["9.....8.........", "........9.......", "..........2..3.."],
];
const FILLS: [[&str; 3]; 3] = [["9.........8.....", "....9.......9.79", ".......3.3.3...."], ["9.......8.......", "....9..6..6.8.99", ".2.....2........"], ["9.........5.....", "....9...7...7979", ".......3........"]];
const BASS: [&[(usize, usize, i32)]; 6] = [&[(0, 6, 0), (6, 3, 0), (10, 5, 12)], &[(0, 9, 0), (10, 2, 7), (13, 3, 12)], &[(0, 3, 0), (3, 3, 0), (6, 4, 12), (11, 4, 0)], &[(0, 14, 0)], &[(0, 5, 0), (6, 2, 12), (8, 2, 0), (11, 5, 7)], &[(2, 4, 0), (7, 3, 0), (10, 6, 0)]];
/// Two-bar tunes as (start, length) in sixteenths.
const TUNES: [&[(usize, usize)]; 6] = [&[(0, 6), (6, 4), (10, 8), (22, 4), (26, 6)], &[(4, 3), (7, 3), (10, 6), (16, 10), (28, 4)], &[(0, 3), (3, 3), (6, 6), (14, 2), (16, 12)], &[(6, 4), (10, 4), (14, 10), (26, 6)], &[(0, 10), (12, 4), (16, 3), (19, 3), (22, 10)], &[(2, 2), (4, 4), (8, 4), (12, 8), (22, 2), (24, 8)]];
const KEYS: [&[(usize, f32)]; 5] = [&[(0, 0.9), (6, 0.45), (11, 0.6)], &[(0, 0.8), (10, 0.55)], &[(3, 0.7), (6, 0.5), (12, 0.7)], &[(0, 0.7), (3, 0.4), (6, 0.6), (14, 0.45)], &[(0, 1.0)]];
const RUNS: [&[usize]; 5] = [&[0, 1, 2, 3, 4, 3, 2, 1], &[0, 2, 4, 1, 3, 5], &[0, 3, 5, 2, 4, 6, 3], &[4, 2, 5, 3, 6, 1], &[0, 4, 2, 6, 3]];

#[derive(Clone, Copy, Default)]
struct Drum { id: usize, take: usize, at: f32, rate: f32, l: f32, r: f32, wet: f32, wait: f32, on: bool }
/// Two-operator electric piano or bell.
#[derive(Clone, Copy, Default)]
struct Tine { p: f32, m: f32, d: f32, ratio: f32, index: f32, amp: f32, fade: f32, mf: f32, off: f32, hold: f32, l: f32, r: f32, wait: f32, bus: u8 }
/// Plucked string: a burst of noise going round a loop.
struct String_ { d: Delay, n: f32, lp: f32, amp: f32, fade: f32, x: usize, l: f32, r: f32, bright: f32, burst: f32 }
#[derive(Clone, Copy, Default)]
struct Pluck { p: [f32; 2], d: f32, f: Svf, env: f32, amp: f32, fade: f32, l: f32, r: f32, t: u32 }

pub struct Mix { pub drums: f32, pub sub: f32, pub reese: f32, pub keys: f32, pub pad: f32, pub arp: f32, pub lead: f32, pub choir: f32 }
const LAYERS: [Mix; 5] = [
    Mix { drums: 0.0, sub: 0.0, reese: 0.0, keys: 0.95, pad: 0.85, arp: 0.35, lead: 0.0, choir: 0.0 },
    Mix { drums: 0.80, sub: 0.85, reese: 0.0, keys: 0.90, pad: 0.65, arp: 0.0, lead: 0.0, choir: 0.0 },
    Mix { drums: 0.95, sub: 1.0, reese: 0.45, keys: 0.80, pad: 0.70, arp: 0.65, lead: 0.0, choir: 0.0 },
    Mix { drums: 1.0, sub: 1.0, reese: 0.70, keys: 0.70, pad: 0.80, arp: 0.75, lead: 0.80, choir: 0.0 },
    Mix { drums: 1.0, sub: 1.0, reese: 0.95, keys: 0.65, pad: 0.95, arp: 0.85, lead: 0.95, choir: 0.45 },
];

pub struct Music {
    sr: f32, kit: Kit, rng: Rng, pub key: i32, area: usize, next_area: usize, dusk: bool,
    left: f32, step: usize, pub bar: u32, since: u32, pub level: usize, want: f32, lift: u32, pub live: bool,
    prog: [Chord; 4], chord: [i32; 4], root: i32, mean: f32,
    groove: usize, line: usize, comp: usize, run: usize, tune: [([i32; 8], usize); 2],
    drums: [Drum; 20], tines: [Tine; 26], strings: Vec<String_>, plucks: [Pluck; 8], turn: usize, tn: usize, pn: usize,
    pad: [[f32; 4]; 8], pad_f: [Lp; 4], pad_lp: [Svf; 4], pad_a: Lp,
    bass: [f32; 5], bass_f: [Lp; 1], bass_on: f32, bass_left: f32, bass_env: Lp, reese: [Svf; 2], reese_hp: Svf, wob: f32,
    lead_p: [f32; 3], lead_f: Lp, lead_to: f32, lead_env: Lp, lead_left: f32, lead_t: f32, lead_lp: Svf, breath: Svf, vib: f32,
    choir: [f32; 8], mouth: [[Svf; 3]; 2], choir_a: Lp,
    mix: [Lp; 8], duck: f32, air: Room, tight: Room, echo: [Delay; 2], echo_lp: [Lp; 2], chor: [Delay; 2], lfo: f32, dust: Pink, crackle: f32,
    sweep: Svf, rise: f32, rise_t: f32, glue: f32, hpf: [Svf; 2], lpf: [Svf; 2], open: Lp, lowcut: Lp, muffle: f32, tick: u32,
    /// Notes the game asked for, waiting for the next sixteenth.
    asked: Vec<(u8, f32)>, swell: Lp,
    /// Every pitch played, with its instrument, while a test is listening.
    pub log: Option<Vec<(u8, f32)>>,
    /// Turns single layers down, in the order of `Mix`; for checking the balance.
    pub trim: [f32; 8],
}

impl Music {
    pub fn new(sr: f32) -> Self {
        let bt = 60.0 / BPM; let st = |i: usize| String_ { d: Delay::new((sr / 60.0) as usize), n: 100.0, lp: 0.0, amp: 0.0, fade: 0.0, x: i, l: 0.0, r: 0.0, bright: 0.5, burst: 0.0 };
        let mut m = Music {
            sr, kit: Kit::new(sr), rng: Rng(0xA57E), key: 0, area: 0, next_area: 0, dusk: false, left: 0.0, step: 0, bar: 0, since: 0, level: 0, want: 0.0, lift: 0, live: false,
            prog: COAST[0], chord: [60, 64, 67, 71], root: 5, mean: 62.0, groove: 0, line: 0, comp: 0, run: 0, tune: [([0; 8], 0); 2],
            drums: [Drum::default(); 20], tines: [Tine::default(); 26], strings: (0..6).map(st).collect(), plucks: [Pluck::default(); 8], turn: 0, tn: 0, pn: 0,
            pad: [[0.0; 4]; 8], pad_f: [Lp { y: 60.0 }; 4], pad_lp: [Svf::new(900.0, 0.7, sr); 4], pad_a: Lp::default(),
            bass: [0.0, 0.2, 0.4, 0.7, 0.0], bass_f: [Lp { y: 33.0 }], bass_on: 33.0, bass_left: 0.0, bass_env: Lp::default(), reese: [Svf::new(400.0, 1.1, sr); 2], reese_hp: Svf::new(105.0, 0.7, sr), wob: 0.0,
            lead_p: [0.0; 3], lead_f: Lp { y: 72.0 }, lead_to: 72.0, lead_env: Lp::default(), lead_left: 0.0, lead_t: 0.0, lead_lp: Svf::new(2200.0, 0.8, sr), breath: Svf::new(1200.0, 4.0, sr), vib: 0.0,
            choir: [0.0, 0.3, 0.6, 0.2, 0.8, 0.5, 0.1, 0.9], mouth: [[Svf::new(620.0, 5.0, sr), Svf::new(1080.0, 7.0, sr), Svf::new(2650.0, 9.0, sr)]; 2], choir_a: Lp::default(),
            mix: [Lp::default(); 8], duck: 0.0, air: Room::new(sr, 1.25, 3.4, 5200.0, 0.022), tight: Room::new(sr, 0.32, 0.55, 7000.0, 0.004), echo: [Delay::new((bt * 1.6 * sr) as usize), Delay::new((bt * 1.6 * sr) as usize)], echo_lp: [Lp::default(); 2], chor: [Delay::new((0.05 * sr) as usize), Delay::new((0.05 * sr) as usize)], lfo: 0.0, dust: Pink::default(), crackle: 0.0,
            sweep: Svf::new(1000.0, 1.5, sr), rise: 0.0, rise_t: 1.0, glue: 0.0, hpf: [Svf::new(20.0, 0.7, sr); 2], lpf: [Svf::new(20000.0, 0.7, sr); 2], open: Lp { y: 1.0 }, lowcut: Lp::default(), muffle: 0.0, tick: 0, asked: Vec::with_capacity(16), swell: Lp { y: 0.6 }, trim: [1.0; 8], log: None,
        };
        m.begin(1, 0);
        m
    }
    /// A new run: its own key and tunes.
    pub fn begin(&mut self, seed: u32, area: usize) {
        self.rng = Rng(seed.wrapping_mul(2654435761) ^ 0x9E3779B9 | 1); for _ in 0..4 { self.rng.next(); }
        self.key = [0, 2, 3, 5, 7, 8, 10][self.rng.below(7)]; self.area = area; self.next_area = area; self.dusk = false; self.muffle = 0.0; self.live = true;
        self.bar = 0; self.since = 0; self.step = 0; self.left = 0.0; self.level = 0; self.lift = 0; self.compose();
        self.hit(CRASH, 0.30, 0.2, 1.0, 0.0); self.hit(DROP, 0.55, 0.0, 1.0, 0.0);
    }
    /// Fresh chords, groove and tune.
    fn compose(&mut self) {
        let set = if self.dusk { DUSK } else { [COAST, PASS, CITY, BRIDGE][self.area] }; self.prog = set[self.rng.below(set.len())];
        self.groove = [[0, 1, 4], [3, 0, 1], [2, 1, 5], [0, 3, 4]][self.area][self.rng.below(3)]; self.line = self.rng.below(BASS.len()); self.comp = self.rng.below(4); self.run = self.rng.below(RUNS.len());
        for k in 0..2 { let form = self.rng.below(TUNES.len()); let mut at = self.rng.below(5) as i32 + 3; let mut t = [0; 8]; for n in t.iter_mut() { *n = at; let leap = if self.rng.chance(0.18) { 3 } else { 1 + self.rng.below(2) as i32 }; at += if self.rng.chance(((at - 1) as f32 / 8.0).clamp(0.1, 0.9)) { -leap } else { leap }; at = at.clamp(0, 9); } self.tune[k] = (t, form); }
    }
    pub fn area(&mut self, a: usize) { self.next_area = a.min(3); }
    pub fn dusk(&mut self, on: bool) { if on != self.dusk { self.dusk = on; self.since = 99; if on { self.ask(6, 1.0); } } }
    /// 0 calm .. 1 everything.
    pub fn energy(&mut self, e: f32) { self.want = e; }
    /// Something went wrong: the music drops under water for a moment.
    pub fn stumble(&mut self, k: f32) { self.muffle = self.muffle.max(k); self.since = 99; }
    /// 0 single bell (a: how far up), 1 multiplier up, 2 points banked, 3 nitro full, 4 chain lost, 5 a rise before something, 6 the drop, 7 medal, 8 start.
    pub fn ask(&mut self, what: u8, a: f32) { if self.asked.len() < 12 { self.asked.push((what, a)); } }

    fn hit(&mut self, id: usize, v: f32, side: f32, rate: f32, wait: f32) {
        let (l, r) = pan(v, side); self.turn = (self.turn + 1) % self.drums.len(); let take = if id == TOM { ((rate - 1.0) * 10.0).round().clamp(0.0, 2.0) as usize } else { self.rng.below(3) };
        self.drums[self.turn] = Drum { id, take, at: 0.0, rate: if id == TOM { 1.0 } else { rate * self.rng.range(0.985, 1.015) }, l, r, wet: match id { KICK | DROP => 0.0, HAT | SHAKE => 0.10, CRASH => 0.4, _ => 0.30 }, wait: wait * self.sr, on: true };
        if id == KICK { self.duck = 1.0; }
    }
    /// `kind` 0 electric piano, 1 bell, 2 glass.
    fn tine(&mut self, note: f32, v: f32, side: f32, wait: f32, kind: u8) {
        if let Some(l) = &mut self.log { l.push((kind, note)); }
        self.tn = (self.tn + 1) % self.tines.len(); let (l, r) = pan(1.0, side); let sr = self.sr; let f = hz(note);
        let (ratio, index, fade, mf, hold) = match kind { 0 => (1.0, 1.35 * v + 0.15, 1.7 * (60.0 / note).powi(2), 0.42, 0.55), 1 => (3.5, 0.9 * v + 0.2, 0.75, 0.22, 9.0), _ => (2.0, 0.7 * v, 1.6, 0.5, 9.0) };
        self.tines[self.tn] = Tine { p: 0.0, m: 0.0, d: f / sr, ratio, index: index * 0.159, amp: v * [0.22, 0.085, 0.10][kind as usize], fade: (-1.0 / (fade * sr)).exp(), mf: (-1.0 / (mf * sr)).exp(), off: (-1.0 / (0.12 * sr)).exp(), hold: hold * sr, l, r, wait: wait * sr, bus: (kind > 0) as u8 };
    }
    fn pluck(&mut self, note: f32, v: f32, side: f32) {
        if let Some(l) = &mut self.log { l.push((3, note)); }
        let (l, r) = pan(1.0, side);
        if self.area == 1 { // a plucked string for the mountains
            let i = (0..self.strings.len()).min_by(|a, b| self.strings[*a].amp.total_cmp(&self.strings[*b].amp)).unwrap(); let n = self.sr / hz(note); let s = &mut self.strings[i]; s.n = n - 0.5; s.x = 0; s.amp = v; s.fade = 0.9985f32.powf(330.0 / hz(note)); s.l = l; s.r = r; s.bright = 0.35 + 0.4 * v; s.burst = n; s.lp = 0.0; return;
        }
        self.pn = (self.pn + 1) % self.plucks.len(); self.plucks[self.pn] = Pluck { p: [0.0, 0.37], d: hz(note) / self.sr, f: Svf::default(), env: 1.0, amp: v, fade: (-1.0 / (0.17 * self.sr)).exp(), l, r, t: 0 };
    }
    /// The nearest way to play the next chord, so the hands barely move.
    fn voice(&mut self, c: Chord) {
        let mut best = (1e9, self.chord); for lo in 52..66 { let mut n = [0; 4]; for (x, i) in n.iter_mut().zip(c.1) { let pc = self.key + c.0 + i; *x = lo + (pc - lo).rem_euclid(12); } n.sort(); let mean = n.iter().sum::<i32>() as f32 / 4.0; let close = (n[1] - n[0] < 2) as i32 as f32 * 3.0; let far: f32 = n.iter().zip(&self.chord).map(|(a, b)| (a - b).abs() as f32).sum(); let q = far + (mean - 62.5).abs() * 0.8 + close; if q < best.0 { best = (q, n); self.mean = mean; } }
        self.chord = best.1; let r = self.key + c.0; self.root = 28 + (r - 28).rem_euclid(12);
    }
    /// The chord spread upwards over as many octaves as asked for.
    fn rung(&self, i: usize) -> f32 { (self.chord[i % 4] + 12 * (i / 4) as i32) as f32 }
    /// Scale step counted from the key note at about C5; `lock` bends it to the nearest chord tone.
    fn scale(&self, i: i32, lock: bool) -> f32 {
        let n = 60 + self.key % 12 - if self.key % 12 > 7 { 12 } else { 0 } + PENTA[i.rem_euclid(5) as usize] + 12 * i.div_euclid(5); if !lock { return n as f32; }
        let mut b = (99, n); for c in self.chord { for o in -2..4 { let x = c + 12 * o; if (x - n).abs() < b.0 { b = ((x - n).abs(), x); } } } b.1 as f32
    }
    fn number(c: &str, i: usize) -> f32 { match c.as_bytes()[i] { b'.' => 0.0, d => (d - b'0') as f32 / 9.0 } }

    fn sixteenth(&mut self) {
        let st = self.step; let beat = 60.0 / BPM; let six = beat / 4.0;
        if st == 0 { self.bar_line(); }
        let lv = self.level; let phrase = self.bar.wrapping_sub(1) % 8; let last = phrase == 7;
        let half = (phrase % 2) as usize; if st == 0 && half == 0 { let c = self.prog[(phrase / 2) as usize]; self.voice(c); }
        // --- drums ---
        if lv > 0 {
            let fill = last && self.live; let g = if fill { FILLS[(self.bar as usize / 8) % 3] } else if lv == 1 && self.since < 4 { GROOVES[0] } else { GROOVES[if half == 1 && self.rng.0 % 3 == 0 { (self.groove + 1) % 5 } else { self.groove }] };
            let late = if st % 2 == 1 { 0.13 * six } else { 0.0 };
            let k = Self::number(g[0], st); if k > 0.0 { self.hit(KICK, k * 0.95, 0.0, 1.0, 0.0); }
            let s = Self::number(g[1], st); if s > 0.0 { let a = 0.0015 + 0.002 * self.rng.f(); self.hit(SNARE, s * 0.80, 0.03, 1.03, a); if lv > 2 && s > 0.9 { self.hit(CLAP, 0.22, -0.2, 1.0, a + 0.004); } }
            let s = Self::number(g[2], st); if s > 0.0 { let v = s * self.rng.range(0.8, 1.2) * if lv == 1 { 0.6 } else { 1.0 }; self.hit(GHOST, v, 0.06, 1.0, late); }
            let h = if st % 4 == 2 { 0.62 } else if st % 2 == 0 { 0.40 } else if lv > 1 { 0.17 } else { 0.0 }; if h > 0.0 { let v = h * self.rng.range(0.75, 1.1) * 0.52; self.hit(HAT, v, 0.28, 1.0, late); }
            if lv > 1 { let v = 0.17 * if st % 4 == 0 { 1.3 } else { self.rng.range(0.5, 1.0) }; self.hit(SHAKE, v, -0.42, 1.0, late); }
            if lv > 2 && st % 4 == 0 { self.hit(RIDE, 0.17, -0.33, 1.0, 0.0); } if lv > 1 && (st == 10 && half == 1) { self.hit(OPEN, 0.16, 0.3, 1.0, late); }
            if lv > 3 && (st == 3 || st == 6 || st == 14) { self.hit(RIM, 0.22, [0.5, -0.5, 0.2][st % 3], 1.0, late); }
            if self.dusk && phrase % 4 == 3 && st > 9 && st % 2 == 0 { self.hit(TOM, 0.42, (st as f32 - 12.0) * 0.18, 1.0 + (14 - st) as f32 * 0.05, 0.0); }
        } else if st % 4 == 2 && !self.live { self.hit(SHAKE, 0.07, -0.3, 1.0, 0.0); }
        // --- bass ---
        if lv > 0 { for (at, len, up) in BASS[if lv == 1 { 3 } else if self.dusk { 5 } else { self.line }] { if *at == st { let n = self.root + up; let n = if n > 47 { n - 12 } else { n }; self.bass_on = n as f32; if let Some(l) = &mut self.log { l.push((5, n as f32)); } self.bass_left = *len as f32 * six * 0.94; } } }
        // --- electric piano ---
        for (at, v) in KEYS[if lv == 0 { 4 } else { self.comp }] { if *at == st && (lv > 0 || half == 0) { for i in 0..4 { let (n, w) = (self.chord[i] as f32, 0.004 + i as f32 * if lv == 0 { 0.028 } else { 0.006 }); let v = v * self.rng.range(0.72, 0.95); self.tine(n, v, (i as f32 - 1.5) * 0.28, w, 0); } if lv == 0 { let r = self.root as f32 + 12.0; self.tine(r, 0.6, 0.0, 0.0, 0); } } }
        if lv < 2 && st == 8 && self.rng.chance(0.55) { let i = 4 + self.rng.below(5); let n = self.rung(i); self.tine(n, 0.38, 0.4, 0.0, 0); let n = self.rung(i + 1); self.tine(n, 0.30, -0.3, six * 2.0, 0); }
        // --- running figure ---
        if lv > 1 || (lv == 0 && st % 4 == 0) { let r = RUNS[self.run]; let n = (self.bar as usize * 16 + st) % r.len(); if lv > 3 || self.area == 2 || st % 2 == 0 || (st * 7 + n) % 5 == 0 { let v = [1.0, 0.55, 0.75, 0.5][st % 4] * self.rng.range(0.7, 1.0); let note = self.rung(r[n]) + if lv > 2 { 12.0 } else { 0.0 }; self.pluck(note, v, if st % 2 == 0 { -0.35 } else { 0.35 }); } }
        // --- tune: said, repeated, answered, said again ---
        if lv > 2 { let part = (phrase / 2) as usize; let (t, form) = self.tune[if part == 2 { 1 } else { 0 }]; let at = half * 16 + st; let f = TUNES[form]; for (i, (a, len)) in f.iter().enumerate() { if *a == at { let k = t[i] + if part == 3 && i + 1 == f.len() { 2 } else { 0 }; self.lead_to = self.scale(k + 2, *len > 4 || i == 0); self.lead_left = *len as f32 * six * 0.92; if let Some(l) = &mut self.log { l.push((4, self.lead_to)); } if self.lead_env.y < 0.05 { self.lead_f.y = self.lead_to; } self.lead_t = 0.0; } } }
        // --- what the driving asked for ---
        for (what, a) in std::mem::take(&mut self.asked) {
            match what {
                0 => { let n = self.scale(5 + (a as i32) % 8, true); self.tine(n, 0.75, 0.25, 0.0, 1); self.tine(n + 12.0, 0.3, -0.3, six, 2); }
                1 => for i in 0..4 { let n = self.rung(3 + i + (a as usize).min(6) / 2); self.tine(n, 0.55 + 0.1 * i as f32, (i as f32 - 1.5) * 0.3, i as f32 * six * 0.5, 1); },
                2 => { let n = 4 + (a.clamp(1.0, 16.0)).log2() as usize * 2; for i in 0..n { let x = self.rung(2 + i); self.tine(x, 0.7 - 0.03 * i as f32, if i % 2 == 0 { -0.5 } else { 0.5 }, i as f32 * six * 0.5, 2); } if a > 3.0 { self.hit(CRASH, 0.22, 0.2, 1.05, 0.0); } }
                3 => { for (i, k) in [5, 7, 10].iter().enumerate() { let n = self.scale(*k, false); self.tine(n, 0.7, 0.0, i as f32 * six * 0.75, 2); } }
                4 => { for (i, k) in [6, 4, 3, 1].iter().enumerate() { let n = self.scale(*k, false) - 12.0; self.tine(n, 0.6, 0.0, i as f32 * six, 0); } self.hit(DROP, 0.35, 0.0, 1.0, 0.0); }
                5 => { self.rise = 0.7 * a; self.rise_t = 0.0; }
                6 => { self.hit(DROP, 0.7, 0.0, 1.0, 0.0); self.hit(CRASH, 0.35, -0.2, 1.0, 0.0); }
                7 => for i in 0..(5 + 2 * a as usize) { let n = self.rung(i); self.tine(n, 0.8, 0.0, i as f32 * six, 1); },
                _ => {}
            }
        }
        self.step = (st + 1) % 16;
    }
    fn bar_line(&mut self) {
        self.bar += 1; self.since = self.since.saturating_add(1); let phrase = (self.bar - 1) % 8;
        let e = self.want; let goal = if e < 0.10 { 0 } else if e < 0.42 { 1 } else if e < 0.62 { 2 } else if e < 0.80 { 3 } else { 4 };
        // up at once, down only after the calm has lasted
        if goal > self.level { let new = (self.level + if self.level == 0 && goal > 1 { 2 } else { 1 }).min(goal); if new >= 2 { self.hit(CRASH, 0.26, 0.15, 1.0, 0.0); } if new == 4 || (new == 3 && self.level < 3) { self.hit(DROP, 0.45, 0.0, 1.0, 0.0); } self.level = new; self.lift = 0; }
        else if goal < self.level { self.lift += 1; if self.lift >= if goal == 0 { 1 } else { 4 } || self.since >= 99 { self.level = if goal == 0 { 0 } else { self.level - 1 }; self.lift = 0; } } else { self.lift = 0; }
        if self.next_area != self.area && phrase % 2 == 0 { self.area = self.next_area; self.compose(); self.bar = 1; self.since = 0; self.hit(CRASH, 0.36, 0.0, 0.95, 0.0); self.hit(DROP, 0.5, 0.0, 1.0, 0.0); }
        else if self.since >= 100 && phrase % 2 == 0 { self.compose(); self.bar = 1; self.since = 0; }
        else if phrase == 0 && self.bar > 1 { if self.level > 0 { self.hit(CRASH, 0.24, -0.15, 1.0, 0.0); } if self.bar % 16 == 1 { let key = self.key; self.compose(); self.key = key; } else { self.groove = [[0, 1, 4], [3, 0, 1], [2, 1, 5], [0, 3, 4]][self.area][self.rng.below(3)]; self.comp = self.rng.below(4); } }
        if phrase == 7 && self.level > 0 { self.rise = 0.35; self.rise_t = 0.0; }
    }

    /// One stereo sample. `nitro` 0..1 lifts the whole track.
    #[inline] pub fn next(&mut self, nitro: f32) -> (f32, f32) {
        let sr = self.sr; let dt = 1.0 / sr; let beat = 60.0 / BPM;
        self.left -= 1.0; if self.left <= 0.0 { self.left += beat * 0.25 * sr; self.sixteenth(); }
        self.tick = self.tick.wrapping_add(1); let slow = self.tick % 32 == 0;
        let lay = &LAYERS[self.level]; let v = [lay.drums, lay.sub, lay.reese, lay.keys, lay.pad, lay.arp, lay.lead, if self.dusk { lay.choir.max(0.55) } else { lay.choir }]; if slow { for ((m, x), t) in self.mix.iter_mut().zip(v).zip(self.trim) { let x = x * t; let k = if x > m.y { 0.02 } else { 0.004 }; m.run(x, k * 32.0 * dt * 90.0); } }
        self.lfo += 0.11 * dt; self.lfo -= self.lfo.floor(); self.duck *= 1.0 - 7.5 * dt; let pump = 1.0 - 0.50 * self.duck * self.duck.sqrt() * self.mix[0].y;
        let w = self.rng.n(); let (mut wl, mut wr) = (0.0, 0.0); // to the hall
        // drums
        let (mut dl, mut dr, mut rl, mut rr) = (0.0, 0.0, 0.0, 0.0);
        for d in self.drums.iter_mut().filter(|d| d.on) { if d.wait > 0.0 { d.wait -= 1.0; continue; } let b = &self.kit.s[d.id][d.take]; let i = d.at as usize; if i + 1 >= b.len() { d.on = false; continue; } let y = b[i] + (b[i + 1] - b[i]) * (d.at - i as f32); d.at += d.rate; dl += y * d.l; dr += y * d.r; rl += y * d.l * d.wet; rr += y * d.r * d.wet; }
        let (a, b) = self.tight.run(rl, rr); let dg = 0.58 * self.mix[0].y; wl += rl * 0.10 * dg; wr += rr * 0.10 * dg; dl = tanh((dl + a * 0.55) * 1.25) * dg; dr = tanh((dr + b * 0.55) * 1.25) * dg;
        // bass
        self.bass_left -= dt; let on = if self.bass_left > 0.0 && self.level > 0 { 1.0 } else { 0.0 }; let e = self.bass_env.run(on, if on > self.bass_env.y { 120.0 * dt } else { 32.0 * dt }); let mut bl = 0.0; let mut br = 0.0;
        if e > 0.0008 {
            let n = self.bass_f[0].run(self.bass_on, 55.0 * dt); if slow { self.bass[4] = hz(n) * dt; self.wob += 0.35 * 32.0 * dt; let o = 230.0 + 420.0 * self.mix[2].y + 260.0 * sint(self.wob) + 500.0 * nitro; self.reese[0].set(o, 1.2, sr); self.reese[1].set(o * 1.08, 1.2, sr); }
            let f = self.bass[4]; self.bass[0] += f; if self.bass[0] >= 1.0 { self.bass[0] -= 1.0; } let s = sint(self.bass[0]); let sub = tanh((s + 0.16 * sint(self.bass[0] * 2.0)) * 1.3) * 0.38 * self.mix[1].y;
            let (x, y, z) = (saw(&mut self.bass[1], f * 1.988), saw(&mut self.bass[2], f * 2.013), saw(&mut self.bass[3], f * 2.0)); let (p, q) = (self.reese[0].lp(x + z * 0.7), self.reese[1].lp(y + z * 0.7)); let m = self.reese_hp.hp((p + q) * 0.5); let sd = (p - q) * 0.22; let g = self.mix[2].y * 0.30;
            bl = (sub + (m + sd) * g) * e; br = (sub + (m - sd) * g) * e;
        }
        // piano and bells
        let (mut kl, mut kr, mut el, mut er) = (0.0, 0.0, 0.0, 0.0);
        for t in self.tines.iter_mut() { if t.amp < 0.0004 { continue; } if t.wait > 0.0 { t.wait -= 1.0; continue; } t.m += t.d * t.ratio; t.m -= t.m.floor(); t.p += t.d; t.p -= t.p.floor(); let y = sint(t.p + sint(t.m) * t.index) * t.amp; t.index *= t.mf; t.amp *= t.fade; t.hold -= 1.0; if t.hold < 0.0 { t.amp *= t.off; } if t.bus == 0 { kl += y * t.l; kr += y * t.r; } else { el += y * t.l; er += y * t.r; } }
        let tr = sint(self.lfo * 48.0) * 0.16; kl *= (1.0 + tr) * self.mix[3].y; kr *= (1.0 - tr) * self.mix[3].y; kl = tanh(kl * 1.4) * 0.72; kr = tanh(kr * 1.4) * 0.72; wl += kl * 0.30 + el * 0.55; wr += kr * 0.30 + er * 0.55;
        // pads: two detuned saws a side for every note
        let pa = self.mix[4].y; let (mut pl, mut pr) = (0.0, 0.0);
        if slow { let o = 380.0 + 1500.0 * smooth(0.0, 4.0, self.level as f32) + 260.0 * sint(self.lfo) + 1800.0 * nitro; for (i, f) in self.pad_lp.iter_mut().enumerate() { f.set(o * [1.0, 1.05, 1.0, 1.05][i], 0.62, sr); } for i in 0..4 { let n = self.pad_f[i].run(self.chord[i] as f32, 0.02); let f = hz(n) * dt; for (j, c) in [0.9955, 1.0032, 1.0051, 0.9972].iter().enumerate() { self.pad[i + 4 * (j % 2)][2 + j / 2] = f * c; } } }
        for i in 0..4 { let [mut a, mut b, fa, fb] = self.pad[i]; pl += saw(&mut a, fa) + saw(&mut b, fb); self.pad[i][0] = a; self.pad[i][1] = b; let [mut a, mut b, fa, fb] = self.pad[i + 4]; pr += saw(&mut a, fa) + saw(&mut b, fb); self.pad[i + 4][0] = a; self.pad[i + 4][1] = b; }
        let g = self.pad_a.run(pa, 1.5 * dt) * 0.068 * pump; let a = self.pad_lp[0].lp(pl); pl = self.pad_lp[2].lp(a) * g; let b = self.pad_lp[1].lp(pr); pr = self.pad_lp[3].lp(b) * g; wl += pl * 0.45; wr += pr * 0.45;
        // running figure
        let (mut al, mut ar) = (0.0, 0.0);
        for s in self.strings.iter_mut() { if s.amp < 0.001 { continue; } let ex = if s.burst > 0.0 { s.burst -= 1.0; w * 0.5 } else { 0.0 }; let y = s.d.frac(s.n); s.lp += (y - s.lp) * s.bright.max(0.3); let z = (s.lp * 0.5 + y * 0.5) * s.fade + ex; s.d.push(z); s.amp *= 1.0 - 1.6 * dt; al += y * s.amp * s.l * 0.62; ar += y * s.amp * s.r * 0.62; }
        for p in self.plucks.iter_mut() { if p.amp < 0.001 { continue; } if p.t % 16 == 0 { p.f.set((p.d * sr * (1.2 + 7.5 * p.env * p.env)).min(9500.0), 1.1, sr); } p.t += 1; let y = p.f.lp(saw(&mut p.p[0], p.d) + saw(&mut p.p[1], p.d * 1.006) * 0.8); p.env *= 1.0 - 13.0 * dt; p.amp *= p.fade; al += y * p.amp * p.l * 0.17; ar += y * p.amp * p.r * 0.17; }
        let g = self.mix[5].y * pump.sqrt(); al *= g; ar *= g;
        // tune
        self.lead_left -= dt; let on = if self.lead_left > 0.0 && self.level > 2 { 1.0 } else { 0.0 }; let e = self.lead_env.run(on, if on > self.lead_env.y { 38.0 * dt } else { 9.0 * dt }); let mut ld = 0.0;
        if e > 0.001 { self.lead_t += dt; self.vib += 5.3 * dt; self.vib -= self.vib.floor(); let n = self.lead_f.run(self.lead_to, 26.0 * dt) + sint(self.vib) * 0.16 * smooth(0.18, 0.6, self.lead_t); if self.tick % 8 == 0 { self.lead_p[2] = hz(n) * dt; if slow { self.lead_lp.set(hz(n) * lerp(2.2, 4.2, e), 0.8, sr); self.breath.set(hz(n) * 2.0, 5.0, sr); } } let f = self.lead_p[2];
            let y = match self.area { 1 => { self.lead_p[0] += f; self.lead_p[0] -= self.lead_p[0].floor(); let p = self.lead_p[0]; sint(p) * 0.62 + sint(p * 2.0) * 0.16 + sint(p * 3.0) * 0.07 + self.breath.bp(w) * 0.30 } 2 => { let a = saw(&mut self.lead_p[0], f); let b = saw(&mut self.lead_p[1], f * 1.007); self.lead_lp.lp((a + b) * 0.42) } _ => { let a = saw(&mut self.lead_p[0], f); self.lead_p[1] += f * 0.5; self.lead_p[1] -= self.lead_p[1].floor(); self.lead_lp.lp(a * 0.40) + sint(self.lead_p[1] * 2.0) * 0.38 } }; ld = y * e * 0.30 * self.mix[6].y; }
        // voices
        let (mut cl, mut cr) = (0.0, 0.0); let ca = self.choir_a.run(self.mix[7].y, 1.1 * dt); if ca > 0.002 { let (mut x, mut y) = (0.0, 0.0); for i in 0..4 { let f = self.pad[i][2] * if i > 1 { 1.0 } else { 2.0 }; x += saw(&mut self.choir[i], f * (1.0 + 0.004 * sint(self.lfo * 41.0 + i as f32 * 0.3))); y += saw(&mut self.choir[i + 4], f * (1.0 + 0.004 * sint(self.lfo * 47.0 + i as f32 * 0.21))); } let q = [0.9, 0.6, 0.28]; for k in 0..3 { cl += self.mouth[0][k].bp(x) * q[k]; cr += self.mouth[1][k].bp(y) * q[k]; } let g = ca * 0.095 * pump; cl *= g; cr *= g; }
        // echo in dotted eighths, crossing over
        let n = beat * 0.75 * sr; let (x, y) = (self.echo[0].frac(n), self.echo[1].frac(n)); let k = 0.35; let (fx, fy) = (self.echo_lp[0].run(x, k), self.echo_lp[1].run(y, k)); self.echo[0].push(fy * 0.46 + al * 0.55 + ld * 0.42 + el * 0.4); self.echo[1].push(fx * 0.46 + ar * 0.55 + ld * 0.20 + er * 0.4);
        wl += al * 0.22 + ld * 0.30 + cl * 0.8 + fx * 0.35; wr += ar * 0.22 + ld * 0.30 + cr * 0.8 + fy * 0.35;
        // a little movement on everything held
        self.chor[0].push(pl + kl * 0.7); self.chor[1].push(pr + kr * 0.7); let c1 = self.chor[0].frac((0.011 + 0.0032 * sint(self.lfo * 5.0)) * sr); let c2 = self.chor[1].frac((0.013 + 0.0032 * sint(self.lfo * 5.0 + 0.25)) * sr);
        let (hl, hr) = self.air.run(wl, wr);
        // noise that rises into a change, and the grain of an old record
        let mut nz = 0.0; if self.rise > 0.0 { self.rise_t += dt / (beat * 4.0); if self.rise_t >= 1.0 { self.rise = 0.0; } else { if slow { self.sweep.set(500.0 + 7500.0 * self.rise_t * self.rise_t, 2.2, sr); } nz = self.sweep.bp(w) * self.rise * self.rise_t * self.rise_t * 0.30; } } let dust = self.dust.next(w) * 0.006; self.crackle *= 1.0 - 900.0 * dt; if self.rng.next() % 26000 == 0 { self.crackle = 0.05; }
        let mut l = dl + bl * pump.sqrt() + (kl + pl) * 0.72 + c1 * 0.42 + al + ld * 0.95 + cl + el + fx * 0.55 + hl * 0.50 + nz + dust + self.crackle * w; let mut r = dr + br * pump.sqrt() + (kr + pr) * 0.72 + c2 * 0.42 + ar + ld * 0.95 + cr + er + fy * 0.55 + hr * 0.50 + nz + dust + self.crackle * w;
        // under water after a crash, thinned out as the nitro lights
        self.muffle *= 1.0 - 0.55 * dt; let o = self.open.run(1.0 - smooth(0.05, 0.8, self.muffle), 14.0 * dt); let lc = self.lowcut.run(if nitro > 0.05 { 1.0 } else { 0.0 }, 5.0 * dt); if slow { let f = 420.0 * (48.0f32).powf(o); for x in &mut self.lpf { x.set(f, 0.75, sr); } let sw = (lc * (1.0 - lc) * 4.0) * 260.0 + 22.0; for x in &mut self.hpf { x.set(sw, 0.7, sr); } }
        l = self.hpf[0].hp(self.lpf[0].lp(l)); r = self.hpf[1].hp(self.lpf[1].lp(r));
        // the whole track grows with the driving; gentle compression then holds the layers together
        let sw = self.swell.run([0.62, 0.56, 0.72, 0.88, 1.0][self.level], 1.6 * dt);
        let p = (l.abs()).max(r.abs()); self.glue += (p - self.glue) * if p > self.glue { 180.0 * dt } else { 7.0 * dt }; let g = if self.glue > 0.42 { (0.42 / self.glue).powf(0.42) } else { 1.0 }; (tanh(l * g * 1.15) * 0.92 * sw, tanh(r * g * 1.15) * 0.92 * sw)
    }
}
