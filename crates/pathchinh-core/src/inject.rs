//! Plants a known hazard into real tracks.
//!
//! Real recordings have real noise and real traffic but no hazard labels. Here we choose a zone and
//! make a share of the real riders dodge something there, then ask whether the screen finds it.
//! Everything except the added dodge is measured data. Results are semi-synthetic.

use crate::detect::ZONES;
use crate::synth::PyRandom;
use crate::{Kind, Point};
use std::collections::BTreeMap;
use std::f64::consts::PI;

#[derive(Debug, Clone, Copy)]
pub struct Hazard {
    pub zone: usize,
    /// Share of riders who dodge, 0 to 1.
    pub share: f64,
    /// Sideways distance as a fraction of road width.
    pub offset: f64,
    pub seed: u32,
}

/// Each dodging rider moves out over 0.8 to 2.0 s, holds for 0.5 to 1.5 s and returns.
/// The dodge starts at a random point in the middle 60% of the zone.
pub fn plant(points: &[Point], hazard: Hazard) -> Vec<Point> {
    let mut rng = PyRandom::new(hazard.seed);
    let mut riders: BTreeMap<i64, Vec<(f64, f64, f64)>> = BTreeMap::new();
    for p in points.iter().filter(|p| p.kind == Kind::Motorcycle) {
        riders.entry(p.track).or_default().push((p.seconds, p.s, p.x));
    }
    let mut dodges = BTreeMap::new();
    for (track, mut samples) in riders {
        // Draw for every rider so that a larger share only adds dodgers.
        let (draw, place) = (rng.random(), rng.uniform(0.2, 0.8));
        let (out, hold) = (rng.uniform(0.8, 2.0), rng.uniform(0.5, 1.5));
        if draw >= hazard.share {
            continue;
        }
        samples.sort_by(|a, b| a.0.total_cmp(&b.0));
        let target = (hazard.zone as f64 - 1.0 + place) / ZONES as f64;
        let Some(&(middle, _, x)) = samples.iter().find(|(_, s, _)| *s >= target) else { continue };
        // Move towards the side with more room.
        let side = if x < 0.5 { 1.0 } else { -1.0 };
        dodges.insert(track, (middle - out / 2.0, out, hold, side * hazard.offset));
    }
    let ramp = |t: f64| 0.5 * (1.0 - (PI * t.clamp(0.0, 1.0)).cos());
    points
        .iter()
        .map(|p| {
            let Some((start, out, hold, offset)) = dodges.get(&p.track) else { return *p };
            let t = p.seconds - start;
            let amount = ramp(t / out) - ramp((t - out - hold) / out);
            Point { x: (p.x + offset * amount).clamp(0.0, 1.0), ..*p }
        })
        .collect()
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::synth::quiet_road;

    #[test]
    fn changes_only_the_chosen_share() {
        let road = quiet_road();
        let none = plant(&road, Hazard { zone: 2, share: 0.0, offset: 0.1, seed: 1 });
        assert_eq!(none, road);
        let all = plant(&road, Hazard { zone: 2, share: 1.0, offset: 0.1, seed: 1 });
        let peak = all.iter().zip(&road).map(|(a, b)| (a.x - b.x).abs()).fold(0.0, f64::max);
        assert!((peak - 0.1).abs() < 0.005, "{peak}");
        assert!(all.iter().zip(&road).all(|(a, b)| (a.s, a.seconds) == (b.s, b.seconds)));
    }
}
