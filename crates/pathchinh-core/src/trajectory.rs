//! Imports raw trajectory exports in local metres (Ali et al., IIT Delhi format).

use crate::num::{median, round_to};
use crate::{invalid, Error, Kind, Point, Result};
use std::collections::BTreeMap;
use std::path::Path;

#[derive(Debug, Clone, Copy)]
pub struct Sample {
    pub t: f64,
    pub x: f64,
    pub y: f64,
    pub kind: Kind,
}

/// A parsed export before any road rectangle is chosen.
#[derive(Debug)]
pub struct Recording {
    pub vehicles: BTreeMap<i64, Vec<Sample>>,
    /// Median time between samples, seconds.
    pub step: f64,
    pub source_rows: usize,
    /// Rows of classes we do not use, such as pedestrians.
    pub ignored: BTreeMap<String, usize>,
}

/// The road rectangle in the recording's own metres. `entry > exit` means travel towards -X.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Bounds {
    pub entry: f64,
    pub exit: f64,
    pub low: f64,
    pub high: f64,
}

impl Bounds {
    pub fn length(self) -> f64 {
        (self.exit - self.entry).abs()
    }
    pub fn width(self) -> f64 {
        self.high - self.low
    }
}

fn normalise(text: &str) -> String {
    let head = text.split('[').next().unwrap_or("");
    head.to_lowercase().chars().filter(char::is_ascii_alphanumeric).collect()
}

fn class(label: &str) -> Option<Kind> {
    Some(match normalise(label).as_str() {
        "motorcycle" | "motorbike" | "m2w" | "twowheeler" => Kind::Motorcycle,
        "car" => Kind::Car,
        "bus" => Kind::Bus,
        "bicycle" => Kind::Bicycle,
        "truck" | "heavyvehicle" | "mediumvehicle" | "hcv" | "lcv" => Kind::Truck,
        "tuktuk" | "m3w" | "autorickshaw" => Kind::ThreeWheeler,
        _ => return None,
    })
}

impl Recording {
    pub fn open(path: &Path) -> Result<Self> {
        let text =
            std::fs::read_to_string(path).map_err(|source| Error::Io { path: path.display().to_string(), source })?;
        Self::parse(&text)
    }

    pub fn parse(text: &str) -> Result<Self> {
        let text = text.trim_start_matches('\u{feff}');
        let first = text.lines().next().unwrap_or("");
        if first.to_lowercase().contains("<html") {
            return invalid("Expected CSV, got HTML");
        }
        let delimiter = if first.matches(';').count() > first.matches(',').count() { b';' } else { b',' };
        let mut reader = csv::ReaderBuilder::new().delimiter(delimiter).flexible(true).from_reader(text.as_bytes());
        let headers: Vec<String> = reader.headers()?.iter().map(normalise).collect();
        let mut columns = [0; 5];
        for (slot, name) in columns.iter_mut().zip(["trackid", "type", "x", "y", "time"]) {
            match headers.iter().position(|h| h == name) {
                Some(i) => *slot = i,
                None => return invalid(format!("Missing column {name:?}. Need track ID, type, x, y and time.")),
            }
        }
        let mut vehicles: BTreeMap<i64, Vec<Sample>> = BTreeMap::new();
        let mut ignored = BTreeMap::new();
        let mut source_rows = 0;
        for record in reader.records() {
            let record = record?;
            source_rows += 1;
            let cell = |i: usize| record.get(columns[i]).unwrap_or("").trim();
            let Some(kind) = class(cell(1)) else {
                *ignored.entry(cell(1).to_string()).or_default() += 1;
                continue;
            };
            let number = |i: usize| -> Result<f64> {
                match cell(i).replace(',', ".").parse::<f64>() {
                    Ok(v) if v.is_finite() => Ok(v),
                    _ => invalid(format!("Row {}: {:?} is not a number", source_rows + 1, cell(i))),
                }
            };
            let sample = Sample { x: number(2)?, y: number(3)?, t: number(4)?, kind };
            let Ok(id) = cell(0).parse::<i64>() else {
                return invalid(format!("Row {}: invalid track ID", source_rows + 1));
            };
            if sample.t < 0.0 {
                return invalid(format!("Row {}: negative time", source_rows + 1));
            }
            vehicles.entry(id).or_default().push(sample);
        }
        if vehicles.is_empty() {
            return invalid("No vehicle classes matched");
        }
        let mut steps = Vec::new();
        for series in vehicles.values_mut() {
            series.sort_by(|a, b| a.t.total_cmp(&b.t));
            steps.extend(series.windows(2).map(|w| w[1].t - w[0].t));
        }
        if steps.is_empty() {
            return invalid("Need at least two samples of one vehicle");
        }
        let step = median(&steps);
        if steps.iter().any(|s| *s <= 0.0) || !(0.015..=0.125).contains(&step) {
            return invalid("Expected distinct samples at roughly 8 to 66 Hz");
        }
        Ok(Self { vehicles, step, source_rows, ignored })
    }

    pub fn motorcycles(&self) -> usize {
        self.vehicles.values().filter(|s| s[0].kind == Kind::Motorcycle).count()
    }

    fn start(&self) -> f64 {
        self.vehicles.values().map(|s| s[0].t).fold(f64::INFINITY, f64::min)
    }

    /// Length of the recording in seconds.
    pub fn duration(&self) -> f64 {
        self.vehicles.values().map(|s| s[s.len() - 1].t).fold(0.0, f64::max) - self.start()
    }

    /// Keep what falls inside the rectangle, snapped to a shared clock so that vehicles in the
    /// same frame can be compared.
    pub fn select(&self, b: Bounds) -> Result<Vec<Point>> {
        if b.entry == b.exit || b.low >= b.high {
            return invalid("Invalid bounds");
        }
        let start = self.start();
        let along = b.entry.min(b.exit)..=b.entry.max(b.exit);
        let mut points = Vec::new();
        for (&track, series) in &self.vehicles {
            for p in series.iter().filter(|p| along.contains(&p.x) && (b.low..=b.high).contains(&p.y)) {
                let frame = ((p.t - start) / self.step).round_ties_even();
                points.push(Point {
                    frame: frame as i64,
                    seconds: round_to(start + frame * self.step, 6),
                    track,
                    kind: p.kind,
                    x: (p.y - b.low) / (b.high - b.low),
                    s: (p.x - b.entry) / (b.exit - b.entry),
                });
            }
        }
        if points.is_empty() {
            return invalid("No observations inside requested rectangle");
        }
        Ok(points)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn reads_comma_files_with_padded_labels() {
        let mut text = String::from("Track ID,Type,x [m],y [m],Time [s]\n");
        for i in 0..175 {
            text += &format!("1, Motorcycle,{i},2,{}\n", 0.1001 * i as f64);
        }
        let r = Recording::parse(&text).unwrap();
        assert!((r.step - 0.1001).abs() < 1e-9);
        assert_eq!(r.select(Bounds { entry: 0.0, exit: 200.0, low: 0.0, high: 7.0 }).unwrap().len(), 175);
    }

    #[test]
    fn explains_bad_files() {
        for (text, want) in [
            ("<html>", "got HTML"),
            ("a,b\n1,2\n", "Missing column"),
            ("Track ID,Type,x,y,Time\n1,Car,1,oops,0\n", "Row 2"),
            ("Track ID,Type,x,y,Time\n1,Tree,1,1,0\n", "No vehicle classes"),
        ] {
            let error = Recording::parse(text).unwrap_err().to_string();
            assert!(error.contains(want), "{error}");
        }
    }
}
