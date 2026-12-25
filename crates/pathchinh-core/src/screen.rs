//! The matched-rider screen.
//!
//! Each rider is their own control. For every zone we compare the share of riders who shifted
//! there with how often *those same riders* shifted in their other zones. Traffic volume cancels
//! out, so a busy road does not look dangerous just because it is busy.

use crate::num::{fsum, round_to, six_significant};
use crate::{invalid, Observation, Result, Status};
use std::collections::BTreeMap;

/// Fewest matched riders before a zone can be flagged.
pub const MIN_RIDERS: usize = 15;
/// Smallest excess over the riders' own baseline, as a fraction.
pub const MIN_EXCESS: f64 = 0.05;
/// Largest Bonferroni-adjusted probability.
pub const MAX_P: f64 = 0.05;
/// A rider needs this many eligible zones to be matched.
pub const MIN_ZONES: usize = 3;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Decision {
    Inspect,
    NoSignal,
    InsufficientCoverage,
}

impl Decision {
    pub fn as_str(self) -> &'static str {
        match self {
            Decision::Inspect => "inspect video",
            Decision::NoSignal => "no signal",
            Decision::InsufficientCoverage => "insufficient coverage",
        }
    }
}

/// Rates exist only when at least one matched rider covered the zone.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Rates {
    pub per_100: f64,
    pub baseline_per_100: f64,
    pub excess_pp: f64,
    pub p_adjusted: f64,
}

#[derive(Debug, Clone, PartialEq)]
pub struct ZoneResult {
    pub zone: usize,
    pub observed: usize,
    pub matched: usize,
    pub shifts: usize,
    /// Subset of `shifts` that had a vehicle close by. Never affects the decision.
    pub nearby: usize,
    pub rates: Option<Rates>,
    pub decision: Decision,
    pub priority: Option<usize>,
}

/// P(at least `k` successes) for independent events with probabilities `ps`.
pub fn upper_tail(ps: &[f64], k: usize) -> f64 {
    if k == 0 {
        return 1.0;
    }
    if k > ps.len() {
        return 0.0;
    }
    let mut dist = vec![1.0];
    for &p in ps.iter().filter(|p| **p != 0.0) {
        let mut next = Vec::with_capacity(dist.len() + 1);
        for i in 0..=dist.len() {
            let stay = dist.get(i).copied().unwrap_or(0.0);
            let step = if i > 0 { dist[i - 1] } else { 0.0 };
            next.push((1.0 - p) * stay + p * step);
        }
        dist = next;
    }
    fsum(dist.into_iter().skip(k)).min(1.0)
}

/// Screen every zone. `zones` is the number of road sections compared.
pub fn rank_zones(observations: &[Observation], zones: usize) -> Result<Vec<ZoneResult>> {
    rank(observations.iter().map(|o| (o.track, o.zone, o.status)), zones)
}

/// Same as [`rank_zones`] for plain `(rider, zone, status)` rows.
pub fn rank(rows: impl IntoIterator<Item = (i64, usize, Status)>, zones: usize) -> Result<Vec<ZoneResult>> {
    // Insertion order is kept because the probability convolution must add riders in a fixed order.
    let mut index: BTreeMap<i64, usize> = BTreeMap::new();
    let mut riders: Vec<BTreeMap<usize, Status>> = Vec::new();
    for (track, zone, status) in rows {
        let slot = *index.entry(track).or_insert_with(|| {
            riders.push(BTreeMap::new());
            riders.len() - 1
        });
        if zone == 0 || zone > zones || riders[slot].insert(zone, status).is_some() {
            return invalid("Expected unique valid track-zone pairs");
        }
    }

    let mut flagged = Vec::new();
    let mut results = Vec::with_capacity(zones);
    for zone in 1..=zones {
        let observed = riders.iter().filter(|r| r.contains_key(&zone)).count();
        let matched: Vec<_> = riders.iter().filter(|r| r.contains_key(&zone) && r.len() >= MIN_ZONES).collect();
        let n = matched.len();
        let here = |r: &BTreeMap<usize, Status>| r[&zone].is_shift() as usize;
        let total = |r: &BTreeMap<usize, Status>| r.values().filter(|s| s.is_shift()).count();
        let shifts: usize = matched.iter().map(|r| here(r)).sum();
        let nearby = matched.iter().filter(|r| r[&zone] == Status::Review).count();

        let (mut rates, mut decision) = (None, Decision::InsufficientCoverage);
        if n > 0 {
            let count = n as f64;
            let ps: Vec<f64> = matched.iter().map(|r| total(r) as f64 / r.len() as f64).collect();
            let rate = shifts as f64 / count;
            let other = fsum(matched.iter().map(|r| (total(r) - here(r)) as f64 / (r.len() - 1) as f64)) / count;
            let gap = rate - other;
            let p = (upper_tail(&ps, shifts) * zones as f64).min(1.0);
            if n >= MIN_RIDERS {
                decision = if gap >= MIN_EXCESS - 1e-12 && p <= MAX_P { Decision::Inspect } else { Decision::NoSignal };
            }
            let r = Rates {
                per_100: round_to(rate * 100.0, 3),
                baseline_per_100: round_to(other * 100.0, 3),
                excess_pp: round_to(gap * 100.0, 3),
                p_adjusted: six_significant(p),
            };
            rates = Some(r);
            if decision == Decision::Inspect {
                flagged.push((nearby as f64 / count, r.excess_pp, zone));
            }
        }
        results.push(ZoneResult { zone, observed, matched: n, shifts, nearby, rates, decision, priority: None });
    }

    // Nearby traffic orders the review list. It never adds or removes a zone.
    flagged.sort_by(|a, b| b.0.total_cmp(&a.0).then(b.1.total_cmp(&a.1)).then(a.2.cmp(&b.2)));
    for (i, (_, _, zone)) in flagged.into_iter().enumerate() {
        results[zone - 1].priority = Some(i + 1);
    }
    Ok(results)
}

#[cfg(test)]
mod tests {
    use super::*;
    use Status::*;

    fn grid(riders: i64, f: impl Fn(i64, usize) -> Status) -> Vec<ZoneResult> {
        rank((0..riders).flat_map(|t| (1..=5).map(move |z| (t, z))).map(|(t, z)| (t, z, f(t, z))), 5).unwrap()
    }

    #[test]
    fn probability_is_exact() {
        assert!((upper_tail(&[0.5, 0.25, 0.4], 2) - 0.325).abs() < 1e-15);
        assert_eq!(upper_tail(&[0.0, 1.0], 1), 1.0);
        assert_eq!(upper_tail(&[0.5], 2), 0.0);
    }

    #[test]
    fn volume_alone_never_flags() {
        let r = grid(1000, |t, z| if t % 10 == z as i64 { Review } else { NoTrigger });
        assert!(r.iter().all(|z| z.decision == Decision::NoSignal));
    }

    #[test]
    fn the_same_count_means_different_things_at_different_volumes() {
        for (n, want) in [(20, Decision::Inspect), (1000, Decision::NoSignal)] {
            let r = grid(n, |t, z| if t < 10 && z == 1 { ShiftOnly } else { NoTrigger });
            assert_eq!(r[0].decision, want);
        }
    }

    #[test]
    fn weaving_everywhere_is_a_rider_habit_not_a_place() {
        let r = grid(35, |_, _| Review);
        assert!(r.iter().all(|z| z.rates.unwrap().p_adjusted == 1.0));
    }

    #[test]
    fn rejects_duplicates_and_short_coverage() {
        assert!(rank([(1, 2, Review), (1, 2, Review)], 5).is_err());
        assert!(rank([(1, 6, Review)], 5).is_err());
        let r = rank([(1, 1, Review)], 5).unwrap();
        assert_eq!((r[0].observed, r[0].matched, r[0].rates), (1, 0, None));
    }
}
