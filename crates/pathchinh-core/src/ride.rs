//! Rides from the bike-mounted node.
//!
//! A road is a line of GPS points cut into equal sections. Each ride says in which sections the rider
//! moved sideways by 60 cm or more. The same matched-rider screen as the camera path then compares them.

use crate::screen::{rank, ZoneResult};
use crate::{invalid, Error, Result, Status};
use serde::{Deserialize, Serialize};

/// Metres a GPS fix may lie from the road line.
const MAX_OFFSET: f64 = 25.0;
/// GPS slack at each end of a section.
const SLACK: f64 = 15.0;
/// The node cannot see swerves below this speed, m/s.
const MIN_SPEED: f64 = 4.0;
const MIN_SHIFT: f64 = 0.60;
const METRES_PER_DEGREE: f64 = 111_194.93;

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Road {
    pub title: String,
    /// Simulated and real rides never mix. The hub refuses a ride that does not match.
    pub simulated: bool,
    pub section_metres: f64,
    /// `[latitude, longitude]` in the direction of travel.
    pub path: Vec<[f64; 2]>,
}

impl Road {
    pub fn parse(text: &str) -> Result<Self> {
        let road: Road = serde_json::from_str(text)?;
        if road.path.len() < 2 || road.path.iter().any(|[a, b]| !(a.abs() <= 85.0 && b.abs() <= 180.0)) {
            return invalid("The road needs at least two valid [latitude, longitude] points");
        }
        if !(40.0..=1000.0).contains(&road.section_metres) || !(3..=60).contains(&road.sections()) {
            return invalid("The road needs 3 to 60 sections of 40 to 1000 m");
        }
        Ok(road)
    }

    /// Flat metres around the first point. Fine for a road of a few kilometres.
    fn flat(&self, [lat, lon]: [f64; 2]) -> (f64, f64) {
        let [lat0, lon0] = self.path[0];
        ((lon - lon0) * METRES_PER_DEGREE * lat0.to_radians().cos(), (lat - lat0) * METRES_PER_DEGREE)
    }

    pub fn length(&self) -> f64 {
        self.path.windows(2).map(|w| distance(self.flat(w[0]), self.flat(w[1]))).sum()
    }

    /// Whole sections only. A short remainder at the end is not screened.
    pub fn sections(&self) -> usize {
        ((self.length() + 1.0) / self.section_metres).floor() as usize
    }

    /// Metres along the road, and metres away from it.
    fn locate(&self, point: [f64; 2]) -> (f64, f64) {
        let p = self.flat(point);
        let (mut best, mut start) = ((0.0, f64::INFINITY), 0.0);
        for w in self.path.windows(2) {
            let (a, b) = (self.flat(w[0]), self.flat(w[1]));
            let (dx, dy, len) = (b.0 - a.0, b.1 - a.1, distance(a, b));
            if len == 0.0 {
                continue;
            }
            let t = (((p.0 - a.0) * dx + (p.1 - a.1) * dy) / (len * len)).clamp(0.0, 1.0);
            let off = distance(p, (a.0 + t * dx, a.1 + t * dy));
            if off < best.1 {
                best = (start + t * len, off);
            }
            start += len;
        }
        best
    }

    /// The GPS point `along` metres from the start.
    pub fn point_at(&self, along: f64) -> [f64; 2] {
        let mut left = along.max(0.0);
        for w in self.path.windows(2) {
            let len = distance(self.flat(w[0]), self.flat(w[1]));
            if left <= len && len > 0.0 {
                let t = left / len;
                return [w[0][0] + t * (w[1][0] - w[0][0]), w[0][1] + t * (w[1][1] - w[0][1])];
            }
            left -= len;
        }
        self.path[self.path.len() - 1]
    }
}

fn distance(a: (f64, f64), b: (f64, f64)) -> f64 {
    (a.0 - b.0).hypot(a.1 - b.1)
}

#[derive(Debug, Clone, Copy, PartialEq)]
struct Fix {
    ms: i64,
    at: [f64; 2],
    speed: f64,
}

/// A ride file as the node wrote it. Held in memory only.
#[derive(Debug, Clone)]
pub struct Ride {
    pub node: String,
    pub id: String,
    pub simulated: bool,
    fixes: Vec<Fix>,
    swerves: Vec<(i64, f64)>,
    jolts: Vec<i64>,
}

impl Ride {
    pub fn parse(text: &str) -> Result<Self> {
        let mut lines = text.lines();
        let head: Vec<&str> = lines.next().unwrap_or("").split(',').collect();
        let ["pathchinh-ride", "1", node, id, _firmware, simulated @ ("0" | "1")] = head[..] else {
            return invalid("This is not a PathChinh ride file");
        };
        let plain = |s: &str| (1..=32).contains(&s.len()) && s.bytes().all(|b| b.is_ascii_alphanumeric() || b == b'-');
        if !plain(node) || !plain(id) {
            return invalid("Node and ride names may use letters, digits and hyphens only");
        }
        let mut ride = Ride {
            node: node.into(),
            id: id.into(),
            simulated: simulated == "1",
            fixes: vec![],
            swerves: vec![],
            jolts: vec![],
        };
        for (n, line) in lines.enumerate().filter(|(_, l)| !l.trim().is_empty()) {
            let bad = || Error::Invalid(format!("Line {} of the ride is damaged", n + 2));
            let cells: Vec<&str> = line.trim().split(',').collect();
            let ms: i64 = cells.get(1).and_then(|c| c.parse().ok()).filter(|ms| *ms >= 0).ok_or_else(bad)?;
            let numbers: Vec<f64> =
                cells[2..].iter().filter_map(|c| c.parse().ok()).filter(|v: &f64| v.is_finite()).collect();
            match (cells[0], &numbers[..], cells.len()) {
                ("fix", &[lat, lon, speed], 5)
                    if lat.abs() <= 90.0 && lon.abs() <= 180.0 && (0.0..100.0).contains(&speed) =>
                {
                    if ride.fixes.last().is_some_and(|f| f.ms >= ms) {
                        return Err(bad());
                    }
                    ride.fixes.push(Fix { ms, at: [lat, lon], speed });
                }
                ("swerve", &[metres], 3) => ride.swerves.push((ms, metres)),
                ("jolt", &[_], 3) => ride.jolts.push(ms),
                _ => return Err(bad()),
            }
        }
        Ok(ride)
    }
}

/// What one ride did in one section.
#[derive(Debug, Clone, Default, PartialEq, Serialize, Deserialize)]
pub struct Section {
    /// Rode all the way through, fast enough for swerves to be seen.
    pub covered: bool,
    /// Metres along the road of the first counted swerve.
    pub swerve_at: Option<f64>,
    pub jolt: bool,
}

/// All the hub keeps from a ride. The GPS track itself is thrown away.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct Summary {
    pub node: String,
    pub ride: String,
    pub sections: Vec<Section>,
}

/// `(ms, metres along, speed)` for each fix.
type Pass = Vec<(i64, f64, f64)>;

/// Match a ride to the road and keep only the per-section answers.
pub fn summarise(road: &Road, ride: &Ride) -> Result<Summary> {
    if ride.simulated != road.simulated {
        return invalid(if ride.simulated {
            "This is a simulated ride. It cannot join a real road's results"
        } else {
            "This is a real ride. It cannot join a simulated road's results"
        });
    }
    // Longest unbroken run along the road in the direction of travel.
    let (mut pass, mut current): (Pass, Pass) = (vec![], vec![]);
    let mut furthest = 0.0;
    for fix in &ride.fixes {
        let (along, off) = road.locate(fix.at);
        let follows = current.last().is_none_or(|(ms, ..)| fix.ms - ms <= 5000 && along >= furthest - SLACK);
        if off > MAX_OFFSET || !follows {
            pass = longer(pass, std::mem::take(&mut current));
        }
        if off <= MAX_OFFSET {
            furthest = if current.is_empty() { along } else { along.max(furthest) };
            current.push((fix.ms, along, fix.speed));
        }
    }
    let pass = longer(pass, current);

    let along_at = |ms: i64| {
        let i = pass.partition_point(|p| p.0 <= ms);
        if i == 0 || i >= pass.len() {
            return None;
        }
        let (a, b) = (pass[i - 1], pass[i]);
        Some(a.1 + (b.1 - a.1) * (ms - a.0) as f64 / (b.0 - a.0) as f64)
    };
    let mut sections = vec![Section::default(); road.sections()];
    let reach = pass.iter().fold((f64::INFINITY, f64::NEG_INFINITY), |r, p| (r.0.min(p.1), r.1.max(p.1)));
    for (k, section) in sections.iter_mut().enumerate() {
        let (from, to) = (k as f64 * road.section_metres, (k + 1) as f64 * road.section_metres);
        let inside: Vec<_> = pass.iter().filter(|p| p.1 >= from && p.1 < to).collect();
        let fast = inside.iter().filter(|p| p.2 >= MIN_SPEED).count();
        section.covered =
            reach.0 <= from + SLACK && reach.1 >= to - SLACK && !inside.is_empty() && fast * 10 >= inside.len() * 9;
    }
    let index =
        |along: f64| (along >= 0.0).then(|| (along / road.section_metres) as usize).filter(|k| *k < road.sections());
    for &(ms, metres) in &ride.swerves {
        if let Some(along) = along_at(ms).filter(|_| metres.abs() >= MIN_SHIFT) {
            if let Some(k) = index(along) {
                sections[k].swerve_at.get_or_insert(along);
            }
        }
    }
    for k in ride.jolts.iter().filter_map(|ms| along_at(*ms)).filter_map(index) {
        sections[k].jolt = true;
    }
    if !sections.iter().any(|s| s.covered) {
        return invalid("This ride does not cover any full section of the road in its direction of travel");
    }
    Ok(Summary { node: ride.node.clone(), ride: ride.id.clone(), sections })
}

fn longer(a: Pass, b: Pass) -> Pass {
    let reach = |p: &Pass| p.last().map_or(0.0, |l| l.1 - p[0].1);
    if reach(&b) > reach(&a) || a.is_empty() {
        b
    } else {
        a
    }
}

/// Screen the road. Pass one summary per node: each rider counts once.
pub fn screen(summaries: &[Summary], sections: usize) -> Result<Vec<ZoneResult>> {
    let rows = summaries.iter().enumerate().flat_map(|(rider, s)| {
        s.sections.iter().enumerate().filter(|(_, x)| x.covered).map(move |(k, x)| {
            (rider as i64, k + 1, if x.swerve_at.is_some() { Status::ShiftOnly } else { Status::NoTrigger })
        })
    });
    rank(rows, sections)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::screen::Decision;

    fn road() -> Road {
        Road::parse(include_str!("../../../examples/demo-road.json")).unwrap()
    }

    /// One fix a second at `speed`, starting `from` metres along.
    fn ride(node: &str, speed: f64, from: f64, to: f64, extra: &str) -> Ride {
        let mut text = format!("pathchinh-ride,1,{node},aa,0.1.0,1\n");
        let mut t = 0;
        loop {
            let along = from + (to - from).signum() * speed * t as f64;
            text += &format!("fix,{},0.0,{:.7},{speed}\n", t * 1000, along / METRES_PER_DEGREE);
            if (to - along) * (to - from).signum() <= 0.0 {
                break;
            }
            t += 1;
        }
        Ride::parse(&(text + extra)).unwrap()
    }

    #[test]
    fn swerves_land_in_the_right_section() {
        // 10 m/s from the start, so 45 s is 450 m.
        let s = summarise(&road(), &ride("a", 10.0, 0.0, 800.0, "swerve,45000,0.9\nswerve,12000,0.4\njolt,71000,12\n"))
            .unwrap();
        assert!(s.sections.iter().all(|x| x.covered));
        let hits: Vec<_> =
            s.sections.iter().enumerate().filter_map(|(k, x)| x.swerve_at.map(|a| (k + 1, a.round()))).collect();
        assert_eq!(hits, [(5, 450.0)]);
        assert!(s.sections[7].jolt);
    }

    #[test]
    fn partial_slow_and_reverse_rides_do_not_count_as_coverage() {
        let part = summarise(&road(), &ride("a", 10.0, 250.0, 800.0, "")).unwrap();
        assert_eq!(
            part.sections.iter().map(|s| s.covered).collect::<Vec<_>>(),
            [false, false, false, true, true, true, true, true]
        );
        assert!(summarise(&road(), &ride("a", 2.0, 0.0, 800.0, "")).is_err());
        assert!(summarise(&road(), &ride("a", 10.0, 800.0, 0.0, "")).is_err());
    }

    #[test]
    fn real_and_simulated_rides_never_mix() {
        let mut real = ride("a", 10.0, 0.0, 800.0, "");
        real.simulated = false;
        assert!(summarise(&road(), &real).is_err());
    }

    #[test]
    fn damaged_files_are_refused() {
        for text in [
            "",
            "hello",
            "pathchinh-ride,1,a b,x,0.1,1",
            "pathchinh-ride,1,a,x,0.1,1\nfix,1,2,3",
            "pathchinh-ride,1,a,x,0.1,1\nfix,1,95,3,4",
            "pathchinh-ride,1,a,x,0.1,1\nswerve,1,NaN",
            "pathchinh-ride,1,a,x,0.1,1\nswerve",
            "pathchinh-ride,1,a,x,0.1,1\nfix,5,0,0,4\nfix,5,0,0,4",
        ] {
            assert!(Ride::parse(text).is_err(), "{text:?}");
        }
    }

    #[test]
    fn sample_rides_flag_only_the_hazard_section() {
        let road = road();
        let folder = concat!(env!("CARGO_MANIFEST_DIR"), "/../../examples/rides");
        let mut all = vec![];
        for entry in std::fs::read_dir(folder).unwrap() {
            let ride = Ride::parse(&std::fs::read_to_string(entry.unwrap().path()).unwrap()).unwrap();
            all.push(summarise(&road, &ride).unwrap());
        }
        all.sort_by(|a, b| a.node.cmp(&b.node));
        let zones = screen(&all, road.sections()).unwrap();
        let flagged: Vec<_> = zones.iter().filter(|z| z.decision == Decision::Inspect).map(|z| z.zone).collect();
        assert_eq!((all.len(), flagged), (24, vec![5]), "{zones:#?}");
    }
}
