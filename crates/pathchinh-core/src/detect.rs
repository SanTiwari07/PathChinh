//! Finds abrupt sideways shifts in vehicle tracks (method `matched-v1`).
//!
//! For each instant we compare the median lateral position in three short windows:
//!
//! ```text
//!   a: 0.75 to 0.50 s before    b: 0.50 to 0.27 s before    d: 0 to 0.18 s after
//! ```
//!
//! `a` and `b` must agree (the rider was holding a line), then `d` must differ from `a` by the
//! threshold. Slow diagonal drift fails the first test.

use crate::num::{median, round_to};
use crate::screen::{rank_zones, ZoneResult};
use crate::types::Exclusion;
use crate::{invalid, Kind, Observation, Point, Result, Status};
use std::collections::{BTreeMap, HashMap, HashSet};

pub const ZONES: usize = 5;
/// Longest accepted gap between samples of one rider, seconds.
pub const MAX_GAP_S: f64 = 0.24;
const MARGIN: f64 = 0.055;

/// How distances are measured.
#[derive(Debug, Clone, Copy, PartialEq)]
pub enum Scale {
    /// Road size is known, so thresholds are in metres.
    Metres { width: f64, length: f64, threshold: f64 },
    /// Road size is unknown, so thresholds are fractions of the view.
    Fraction,
}

impl Scale {
    fn limits(self) -> Result<Limits> {
        match self {
            Scale::Fraction => Ok(Limits { shift: 0.105, drift: 0.045, forward: 0.05, along: 0.085, across: 0.115 }),
            Scale::Metres { width, length, threshold } => {
                if [width, length, threshold].iter().any(|v| !v.is_finite() || *v <= 0.0) {
                    return invalid("Invalid road geometry");
                }
                Ok(Limits {
                    shift: threshold / width,
                    drift: 0.28 / width,
                    forward: 1.0 / length,
                    along: 4.0 / length,
                    across: 1.6 / width,
                })
            }
        }
    }
}

#[derive(Debug, Clone, Copy)]
pub(crate) struct Limits {
    pub shift: f64,
    pub drift: f64,
    pub forward: f64,
    pub along: f64,
    pub across: f64,
}

#[derive(Debug, Clone)]
pub struct Analysis {
    pub observations: Vec<Observation>,
    pub excluded: Vec<Exclusion>,
    pub zones: Vec<ZoneResult>,
}

/// A candidate shift: index into the track, signed size, and the vehicles close by.
#[derive(Debug, Clone)]
pub(crate) struct Hit {
    pub at: usize,
    pub shift: f64,
    pub nearby: Vec<i64>,
}

type Finder = dyn Fn(&[Point], &Scene, &Limits) -> Vec<Hit>;

/// Everyone visible in each frame, for the nearby check.
pub(crate) struct Scene {
    frames: HashMap<i64, Vec<Point>>,
}

impl Scene {
    /// Vehicles close to the rider in at least two of the given samples.
    pub(crate) fn nearby(&self, samples: &[Point], limits: &Limits) -> Vec<i64> {
        let mut counts: BTreeMap<i64, usize> = BTreeMap::new();
        for q in samples {
            for z in &self.frames[&q.frame] {
                if z.track != q.track && (q.s - z.s).abs() <= limits.along && (q.x - z.x).abs() <= limits.across {
                    *counts.entry(z.track).or_default() += 1;
                }
            }
        }
        counts.into_iter().filter(|(_, n)| *n >= 2).map(|(t, _)| t).collect()
    }
}

/// Run the reference detector and screen.
pub fn analyse(points: &[Point], scale: Scale) -> Result<Analysis> {
    analyse_with(points, scale, &find_abrupt)
}

pub(crate) fn analyse_with(points: &[Point], scale: Scale, find: &Finder) -> Result<Analysis> {
    let limits = scale.limits()?;
    let (scene, tracks) = index(points)?;
    let mut observations = Vec::new();
    let mut excluded = Vec::new();

    for (track, mut pts) in tracks {
        if !pts.iter().any(|p| p.kind == Kind::Motorcycle) {
            continue;
        }
        pts.sort_by_key(|p| p.frame);
        if let Some(reason) = unusable(&pts) {
            excluded.push(Exclusion { track, reason });
            continue;
        }
        let peaks = find(&pts, &scene, &limits);
        let before = observations.len();
        observations.extend(per_zone(track, &pts, &peaks));
        if observations.len() == before {
            excluded.push(Exclusion { track, reason: "no eligible zone" });
        }
    }
    let zones = rank_zones(&observations, ZONES)?;
    Ok(Analysis { observations, excluded, zones })
}

/// Validate every sample and group it by frame and by vehicle.
fn index(points: &[Point]) -> Result<(Scene, BTreeMap<i64, Vec<Point>>)> {
    let mut frames: HashMap<i64, Vec<Point>> = HashMap::new();
    let mut tracks: BTreeMap<i64, Vec<Point>> = BTreeMap::new();
    let mut seen = HashSet::with_capacity(points.len());
    let mut clock: BTreeMap<i64, f64> = BTreeMap::new();
    for p in points {
        let finite = p.x.is_finite() && p.s.is_finite() && p.seconds.is_finite();
        let inside = (0.0..=1.0).contains(&p.x) && (0.0..=1.0).contains(&p.s);
        if !finite || !inside || p.seconds < 0.0 || p.frame < 0 || p.track < 0 {
            return invalid(format!("Invalid point: {p:?}"));
        }
        if !seen.insert((p.track, p.frame)) {
            return invalid("Duplicate track in frame");
        }
        if *clock.entry(p.frame).or_insert(p.seconds) != p.seconds {
            return invalid("Inconsistent frame time");
        }
        frames.entry(p.frame).or_default().push(*p);
        tracks.entry(p.track).or_default().push(*p);
    }
    let times: Vec<f64> = clock.into_values().collect();
    if times.windows(2).any(|w| w[0] >= w[1]) {
        return invalid("Nonmonotonic frame times");
    }
    Ok((Scene { frames }, tracks))
}

/// Why a rider's track cannot be judged, if it cannot.
fn unusable(pts: &[Point]) -> Option<&'static str> {
    let (first, last) = (&pts[0], &pts[pts.len() - 1]);
    let riding = pts.iter().filter(|p| p.kind == Kind::Motorcycle).count();
    if (riding as f64) < 0.8 * pts.len() as f64 {
        Some("unstable class")
    } else if pts.len() < 12 || last.seconds - first.seconds < 0.75 {
        Some("short track")
    } else if pts.windows(2).any(|w| w[1].seconds - w[0].seconds > MAX_GAP_S) {
        Some("tracking gap")
    } else if last.s - first.s < 0.25 {
        Some("reverse or insufficient forward movement")
    } else if pts.windows(2).any(|w| w[1].s < w[0].s - MARGIN) {
        Some("sudden reverse or ID switch")
    } else {
        None
    }
}

pub(crate) fn med(points: &[Point], value: impl Fn(&Point) -> f64) -> f64 {
    median(&points.iter().map(value).collect::<Vec<_>>())
}

/// Samples whose age relative to `now` satisfies `keep`. Tracks are in time order, so the result
/// is one contiguous run.
pub(crate) fn window(pts: &[Point], now: f64, keep: impl Fn(f64) -> bool) -> &[Point] {
    let start = pts.iter().position(|q| keep(now - q.seconds)).unwrap_or(pts.len());
    let len = pts[start..].iter().take_while(|q| keep(now - q.seconds)).count();
    &pts[start..start + len]
}

pub(crate) fn find_abrupt(pts: &[Point], scene: &Scene, limits: &Limits) -> Vec<Hit> {
    let mut hits = Vec::new();
    for (i, p) in pts.iter().enumerate() {
        let past = &pts[i.saturating_sub(120)..i];
        let a = window(past, p.seconds, |age| (0.50..=0.75).contains(&age));
        let b = window(past, p.seconds, |age| (0.27..0.50).contains(&age));
        let d = window(&pts[i..pts.len().min(i + 50)], p.seconds, |age| -age <= 0.18);
        if a.len().min(b.len()).min(d.len()) < 2 || p.s - med(a, |q| q.s) < limits.forward {
            continue;
        }
        let (x0, x1, x2) = (med(a, |q| q.x), med(b, |q| q.x), med(d, |q| q.x));
        let shift = x2 - x0;
        if (x1 - x0).abs() > limits.drift || shift.abs() < limits.shift {
            continue;
        }
        hits.push(Hit { at: i, shift, nearby: scene.nearby(d, limits) });
    }
    strongest_per_group(pts, hits)
}

/// One manoeuvre triggers on several consecutive samples. Keep its largest.
pub(crate) fn strongest_per_group(pts: &[Point], hits: Vec<Hit>) -> Vec<Hit> {
    let mut peaks: Vec<Hit> = Vec::new();
    let mut previous = f64::NEG_INFINITY;
    for hit in hits {
        let t = pts[hit.at].seconds;
        let joined = t - previous <= 0.4;
        previous = t;
        match peaks.last_mut() {
            Some(best) if joined => {
                if hit.shift.abs() > best.shift.abs() {
                    *best = hit;
                }
            }
            _ => peaks.push(hit),
        }
    }
    peaks
}

/// Reduce a rider to at most one observation per zone they properly covered.
fn per_zone(track: i64, pts: &[Point], peaks: &[Hit]) -> Vec<Observation> {
    let (first, last) = (&pts[0], &pts[pts.len() - 1]);
    let zones = ZONES as f64;
    let mut rows = Vec::new();
    for zone in 0..ZONES {
        let centre = (zone as f64 + 0.5) / zones;
        if first.s > centre - MARGIN || last.s < centre + MARGIN {
            continue;
        }
        let inside = |p: &Point| zone as f64 / zones <= p.s && p.s < (zone as f64 + 1.0) / zones;
        let part: Vec<&Point> = pts.iter().filter(|p| inside(p)).collect();
        if part.len() < 3 {
            continue;
        }
        let distance = |p: &Point| (p.s - centre).abs();
        let mid = part.iter().min_by(|a, b| distance(a).total_cmp(&distance(b))).expect("not empty");
        if mid.seconds - first.seconds < 0.75 || last.seconds - mid.seconds < 0.18 {
            continue;
        }
        let mut best: Option<&Hit> = None;
        for hit in peaks.iter().filter(|h| inside(&pts[h.at])) {
            if best.is_none_or(|b| hit.shift.abs() > b.shift.abs()) {
                best = Some(hit);
            }
        }
        let at = best.map_or(**mid, |hit| pts[hit.at]);
        rows.push(Observation {
            track,
            zone: zone + 1,
            frame: at.frame,
            seconds: round_to(at.seconds, 3),
            status: match best {
                None => Status::NoTrigger,
                Some(hit) if hit.nearby.is_empty() => Status::ShiftOnly,
                Some(_) => Status::Review,
            },
            lateral: best.map(|hit| round_to(hit.shift, 4)),
            nearby: best.map(|hit| hit.nearby.clone()).unwrap_or_default(),
        });
    }
    rows
}
