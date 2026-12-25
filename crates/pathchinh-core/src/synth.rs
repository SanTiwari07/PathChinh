//! Invented riders with known answers. Reproduces `tests/reference/benchmark.py`, including Python's
//! random number generator, so both languages run the same 120 trials.

use crate::detect::{analyse, Analysis, Scale, ZONES};
use crate::screen::{rank, Decision};
use crate::{Kind, Point, Result, Status};
use std::collections::{hash_map::Entry, HashMap};
use std::f64::consts::PI;

/// CPython's `random.Random(seed)` (MT19937).
pub struct PyRandom {
    state: [u32; 624],
    at: usize,
}

impl PyRandom {
    pub fn new(seed: u32) -> Self {
        let mut s = [0u32; 624];
        s[0] = 19_650_218;
        for i in 1..624 {
            s[i] = 1_812_433_253u32.wrapping_mul(s[i - 1] ^ (s[i - 1] >> 30)).wrapping_add(i as u32);
        }
        let mut i = 1;
        let mut mix = |s: &mut [u32; 624], factor: u32, add: &dyn Fn(usize) -> u32| {
            s[i] = (s[i] ^ (s[i - 1] ^ (s[i - 1] >> 30)).wrapping_mul(factor)).wrapping_add(add(i));
            i += 1;
            if i == 624 {
                s[0] = s[623];
                i = 1;
            }
        };
        for _ in 0..624 {
            mix(&mut s, 1_664_525, &|_| seed);
        }
        for _ in 0..623 {
            mix(&mut s, 1_566_083_941, &|i| (i as u32).wrapping_neg());
        }
        s[0] = 0x8000_0000;
        Self { state: s, at: 624 }
    }

    fn next_u32(&mut self) -> u32 {
        if self.at == 624 {
            for i in 0..624 {
                let y = (self.state[i] & 0x8000_0000) | (self.state[(i + 1) % 624] & 0x7fff_ffff);
                self.state[i] = self.state[(i + 397) % 624] ^ (y >> 1) ^ if y & 1 == 1 { 0x9908_b0df } else { 0 };
            }
            self.at = 0;
        }
        let mut y = self.state[self.at];
        self.at += 1;
        y ^= y >> 11;
        y ^= (y << 7) & 0x9d2c_5680;
        y ^= (y << 15) & 0xefc6_0000;
        y ^ (y >> 18)
    }

    /// `random()`: uniform in [0, 1).
    pub fn random(&mut self) -> f64 {
        let (a, b) = ((self.next_u32() >> 5) as f64, (self.next_u32() >> 6) as f64);
        (a * 67_108_864.0 + b) / 9_007_199_254_740_992.0
    }

    /// `randrange(n)`.
    pub fn below(&mut self, n: u32) -> u32 {
        let bits = 32 - n.leading_zeros();
        loop {
            let r = self.next_u32() >> (32 - bits);
            if r < n {
                return r;
            }
        }
    }

    pub fn uniform(&mut self, low: f64, high: f64) -> f64 {
        low + (high - low) * self.random()
    }

    pub fn choice<T: Copy>(&mut self, items: &[T]) -> T {
        items[self.below(items.len() as u32) as usize]
    }

    /// Normal deviate (Box-Muller). Not part of the Python reference.
    pub fn normal(&mut self, sigma: f64) -> f64 {
        sigma * (-2.0 * (1.0 - self.random()).ln()).sqrt() * (2.0 * PI * self.random()).cos()
    }
}

/// One rider at 10 m/s on a straight 60 by 7 m road.
#[derive(Debug, Clone, Copy)]
pub struct Rider {
    pub id: i64,
    /// Zone where the rider moves over, or `None` to ride straight.
    pub zone: Option<usize>,
    /// Put a car alongside.
    pub near: bool,
    /// Seconds taken to move one metre sideways.
    pub duration: f64,
    pub jitter: f64,
    pub side: f64,
}

impl Rider {
    pub fn points(self) -> Vec<Point> {
        let mut out = Vec::with_capacity(242);
        for j in 0..121 {
            let t = j as f64 / 20.0;
            let frame = 140 * self.id + j;
            let middle = (self.zone.unwrap_or(3) as f64 - 0.5) * 1.2 + self.jitter;
            let phase = ((t - middle) / self.duration + 0.5).clamp(0.0, 1.0);
            let moved = if self.zone.is_some() { self.side * 0.5 * (1.0 - (PI * phase).cos()) / 7.0 } else { 0.0 };
            let (x, s, seconds) = (0.42 + moved, t / 6.0, frame as f64 / 20.0);
            out.push(Point { frame, seconds, track: self.id, kind: Kind::Motorcycle, x, s });
            if self.near {
                let s = if s <= 0.965 { s + 0.035 } else { 1.0 };
                out.push(Point { frame, seconds, track: 5000 + self.id, kind: Kind::Car, x: x + 0.085, s });
            }
        }
        out
    }
}

/// 100 riders beside cars. About 30% shift at random places. No hazard.
pub fn busy_road() -> Vec<Point> {
    let mut rng = PyRandom::new(19);
    let mut points = Vec::new();
    for id in 0..100 {
        let zone = (rng.random() < 0.3).then(|| 2 + rng.below(4) as usize);
        let jitter = rng.uniform(-0.18, 0.18);
        let side = rng.choice(&[-1.0, 1.0]);
        points.extend(Rider { id, zone, near: true, duration: 0.6, jitter, side }.points());
    }
    points
}

/// 20 riders alone on the road. All shift in zone 3.
pub fn quiet_road() -> Vec<Point> {
    let mut rng = PyRandom::new(0);
    let mut points = Vec::new();
    for id in 0..20 {
        let jitter = rng.uniform(-0.18, 0.18);
        let side = rng.choice(&[-1.0, 1.0]);
        points.extend(Rider { id, zone: Some(3), near: false, duration: 0.6, jitter, side }.points());
    }
    points
}

/// Result of one simulated road with 100 riders.
#[derive(Debug, Clone, PartialEq)]
pub struct Trial {
    pub seed: u32,
    /// Whether 30 riders were made to shift in zone 3.
    pub planted: bool,
    /// Zones the old rule flagged: three or more shifts near traffic.
    pub old_zones: Vec<usize>,
    pub new_zones: Vec<usize>,
}

impl Trial {
    pub fn target_found(&self) -> bool {
        self.planted && self.new_zones.contains(&3)
    }
    pub fn extra_zones(&self) -> usize {
        self.new_zones.iter().filter(|z| !(self.planted && **z == 3)).count()
    }
}

/// Sixty random-only roads and sixty with a planted cluster.
pub fn trials() -> Result<Vec<Trial>> {
    const JITTER: [f64; 7] = [-0.15, -0.1, -0.05, 0.0, 0.05, 0.1, 0.15];
    let mut templates: HashMap<(usize, i64, i64), Vec<(usize, Status)>> = HashMap::new();
    let mut out = Vec::new();
    for trial in 0..60 {
        for planted in [false, true] {
            let mut rng = PyRandom::new(10_000 + trial);
            let mut rows = Vec::new();
            for id in 0..100 {
                let mut zone = if rng.random() < 0.3 { 2 + rng.below(4) as usize } else { 0 };
                if planted && id < 30 {
                    zone = 3;
                }
                let (jitter, side) = (rng.choice(&JITTER), rng.choice(&[-1.0, 1.0]));
                let key = (zone, (jitter * 100.0) as i64, side as i64);
                if let Entry::Vacant(slot) = templates.entry(key) {
                    let zone = (zone > 0).then_some(zone);
                    let rider = Rider { id: 0, zone, near: true, duration: 0.6, jitter, side };
                    let seen = analyse(&rider.points(), Scale::Fraction)?.observations;
                    slot.insert(seen.iter().map(|o| (o.zone, o.status)).collect());
                }
                rows.extend(templates[&key].iter().map(|(z, s)| (id, *z, *s)));
            }
            let zones = rank(rows, ZONES)?;
            out.push(Trial {
                seed: 10_000 + trial,
                planted,
                old_zones: zones.iter().filter(|z| z.nearby >= 3).map(|z| z.zone).collect(),
                new_zones: zones.iter().filter(|z| z.decision == Decision::Inspect).map(|z| z.zone).collect(),
            });
        }
    }
    Ok(out)
}

pub fn trials_csv(trials: &[Trial]) -> String {
    let join = |z: &[usize]| z.iter().map(usize::to_string).collect::<Vec<_>>().join(" ");
    let mut out = String::from("seed,planted,old_zones,new_zones,target_found,extra_zones\n");
    for t in trials {
        let (old, new) = (join(&t.old_zones), join(&t.new_zones));
        out += &format!("{},{},{old},{new},", t.seed, t.planted as u8);
        out += &format!("{},{}\n", t.target_found() as u8, t.extra_zones());
    }
    out
}

/// Of 40 sub-frame offsets, how many one-metre shifts of this duration does `detect` see?
pub fn duration_hits(duration: f64, detect: impl Fn(&[Point], Scale) -> Result<Analysis>) -> Result<usize> {
    let mut hits = 0;
    for j in 0..40 {
        let jitter = j as f64 * 0.05 / 40.0;
        let rider = Rider { id: 0, zone: Some(3), near: false, duration, jitter, side: 1.0 };
        let found = detect(&rider.points(), Scale::Fraction)?;
        hits += found.observations.iter().any(|o| o.status.is_shift()) as usize;
    }
    Ok(hits)
}
