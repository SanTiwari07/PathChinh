//! Reads and writes the four analysis CSV files.

use crate::detect::Analysis;
use crate::num::repr;
use crate::screen::ZoneResult;
use crate::{Error, Observation, Point, Result};
use serde::Deserialize;
use std::path::Path;

pub const OBSERVATIONS: &str = "track,zone,frame,seconds,status,lateral_fraction,nearby_ids";
pub const ZONES: &str = "zone,observed_tracks,eligible_tracks,all_shifts,nearby_shifts,shift_only,per_100,\
baseline_per_100,excess_pp,p_adjusted,repeat_location,review_priority";

#[derive(Deserialize)]
struct Row {
    frame: i64,
    seconds: f64,
    track: i64,
    kind: String,
    x: f64,
    s: f64,
}

/// Read a normalised `tracks.csv`.
pub fn read_tracks(path: &Path) -> Result<Vec<Point>> {
    let file = std::fs::File::open(path).map_err(|source| Error::Io { path: path.display().to_string(), source })?;
    csv::Reader::from_reader(file)
        .deserialize::<Row>()
        .map(|row| {
            let r = row?;
            Ok(Point { frame: r.frame, seconds: r.seconds, track: r.track, kind: r.kind.parse()?, x: r.x, s: r.s })
        })
        .collect()
}

pub fn tracks_csv(points: &[Point]) -> String {
    let mut out = String::from("frame,seconds,track,kind,x,s\n");
    for p in points {
        out += &format!("{},{},{},{},{},{}\n", p.frame, repr(p.seconds), p.track, p.kind, repr(p.x), repr(p.s));
    }
    out
}

pub(crate) fn ids(o: &Observation) -> String {
    o.nearby.iter().map(i64::to_string).collect::<Vec<_>>().join(" ")
}

pub fn observations_csv(rows: &[Observation]) -> String {
    let mut out = format!("{OBSERVATIONS}\n");
    for o in rows {
        let lateral = o.lateral.map_or("0".into(), repr);
        let (seconds, status) = (repr(o.seconds), o.status.as_str());
        out += &format!("{},{},{},{seconds},{status},{lateral},{}\n", o.track, o.zone, o.frame, ids(o));
    }
    out
}

pub fn excluded_csv(analysis: &Analysis) -> String {
    let mut out = String::from("track,reason\n");
    for e in &analysis.excluded {
        out += &format!("{},{}\n", e.track, e.reason);
    }
    out
}

pub fn zones_csv(zones: &[ZoneResult]) -> String {
    let mut out = format!("{ZONES}\n");
    for z in zones {
        let rates = z
            .rates
            .map_or(",,,".into(), |r| [r.per_100, r.baseline_per_100, r.excess_pp, r.p_adjusted].map(repr).join(","));
        let priority = z.priority.map_or(String::new(), |p| p.to_string());
        let (decision, only) = (z.decision.as_str(), z.shifts - z.nearby);
        out += &format!(
            "{},{},{},{},{},{only},{rates},{decision},{priority}\n",
            z.zone, z.observed, z.matched, z.shifts, z.nearby
        );
    }
    out
}

/// Write the result files into `folder`. Pass `points` to keep `tracks.csv` as well.
pub fn write_all(folder: &Path, points: Option<&[Point]>, analysis: &Analysis) -> Result<()> {
    let io = |source| Error::Io { path: folder.display().to_string(), source };
    std::fs::create_dir_all(folder).map_err(io)?;
    if let Some(points) = points {
        std::fs::write(folder.join("tracks.csv"), tracks_csv(points)).map_err(io)?;
    }
    std::fs::write(folder.join("observations.csv"), observations_csv(&analysis.observations)).map_err(io)?;
    std::fs::write(folder.join("excluded.csv"), excluded_csv(analysis)).map_err(io)?;
    std::fs::write(folder.join("zones.csv"), zones_csv(&analysis.zones)).map_err(io)
}
