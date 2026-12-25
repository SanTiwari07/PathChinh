//! Experimental detector (`matched-v2x`) that also catches slower shifts.
//!
//! The reference detector misses a one-metre shift that takes 1.5 s or longer, because the rider is
//! already moving when its "before" window closes. This one repeats the comparison at four spacings
//! and keeps the reference hits. Eligibility rules and the zone screen are unchanged.

use crate::detect::{analyse_with, find_abrupt, med, strongest_per_group, window, Analysis, Hit, Limits, Scale, Scene};
use crate::{Point, Result};

/// Time allowed for the movement itself, seconds.
const SPANS: [f64; 4] = [1.0, 1.5, 2.0, 2.5];
/// A slow hit this close to an abrupt hit is the same manoeuvre, seconds.
const SAME_MOVE_S: f64 = 1.5;

/// Run the multi-speed detector and the standard screen.
pub fn analyse(points: &[Point], scale: Scale) -> Result<Analysis> {
    analyse_with(points, scale, &find)
}

fn find(pts: &[Point], scene: &Scene, limits: &Limits) -> Vec<Hit> {
    let mut all = find_abrupt(pts, scene, limits);
    let abrupt: Vec<f64> = all.iter().map(|h| pts[h.at].seconds).collect();
    let mut slow = Vec::new();
    for (i, p) in pts.iter().enumerate() {
        let near = &pts[i.saturating_sub(150)..pts.len().min(i + 150)];
        let mut best: Option<Hit> = None;
        for half in SPANS.map(|s| s / 2.0) {
            let early = window(near, p.seconds, |age| age > half + 0.5 && age <= half + 1.0);
            let before = window(near, p.seconds, |age| age >= half && age <= half + 0.5);
            let after = window(near, p.seconds, |age| -age >= half && -age <= half + 0.5);
            if early.len().min(before.len()).min(after.len()) < 2 {
                continue;
            }
            let (x0, x1, x2) = (med(early, |q| q.x), med(before, |q| q.x), med(after, |q| q.x));
            let shift = x2 - x1;
            let moving = med(after, |q| q.s) - med(before, |q| q.s) >= limits.forward;
            let steady = (x1 - x0).abs() <= limits.drift;
            if moving
                && steady
                && shift.abs() >= limits.shift
                && best.as_ref().is_none_or(|b| shift.abs() > b.shift.abs())
            {
                best = Some(Hit { at: i, shift, nearby: scene.nearby(after, limits) });
            }
        }
        slow.extend(best);
    }
    let separate = |h: &Hit| abrupt.iter().all(|t| (pts[h.at].seconds - t).abs() > SAME_MOVE_S);
    all.extend(strongest_per_group(pts, slow).into_iter().filter(separate));
    all.sort_by_key(|h| h.at);
    all
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::screen::Decision;
    use crate::synth::{busy_road, duration_hits, quiet_road};

    #[test]
    fn sees_shifts_the_reference_misses() {
        for duration in [0.4, 1.0, 1.5, 2.0] {
            assert_eq!(duration_hits(duration, analyse).unwrap(), 40, "{duration} s");
        }
    }

    #[test]
    fn keeps_both_reference_decisions() {
        let flagged = |points: &[Point]| -> Vec<usize> {
            let zones = analyse(points, Scale::Fraction).unwrap().zones;
            zones.iter().filter(|z| z.decision == Decision::Inspect).map(|z| z.zone).collect()
        };
        assert_eq!(flagged(&quiet_road()), [3]);
        assert!(flagged(&busy_road()).is_empty());
    }
}
