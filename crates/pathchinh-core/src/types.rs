//! Shared data types.

use crate::{invalid, Error, Result};
use std::{fmt, str::FromStr};

/// Vehicle class after the importer has mapped source labels.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub enum Kind {
    Motorcycle,
    ThreeWheeler,
    Car,
    Bus,
    Truck,
    Bicycle,
}

impl Kind {
    pub fn as_str(self) -> &'static str {
        match self {
            Kind::Motorcycle => "motorcycle",
            Kind::ThreeWheeler => "three_wheeler",
            Kind::Car => "car",
            Kind::Bus => "bus",
            Kind::Truck => "truck",
            Kind::Bicycle => "bicycle",
        }
    }
}

impl fmt::Display for Kind {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(self.as_str())
    }
}

impl FromStr for Kind {
    type Err = Error;
    fn from_str(s: &str) -> Result<Self> {
        Ok(match s {
            "motorcycle" => Kind::Motorcycle,
            "three_wheeler" => Kind::ThreeWheeler,
            "car" => Kind::Car,
            "bus" => Kind::Bus,
            "truck" => Kind::Truck,
            "bicycle" => Kind::Bicycle,
            other => return invalid(format!("Unknown vehicle class {other:?}")),
        })
    }
}

/// One vehicle at one instant, normalised to the road rectangle.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Point {
    pub frame: i64,
    pub seconds: f64,
    pub track: i64,
    pub kind: Kind,
    /// Position across the road, 0 to 1.
    pub x: f64,
    /// Position along the direction of travel, 0 to 1.
    pub s: f64,
}

/// What one rider did in one zone.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Status {
    /// Shifted sideways while another vehicle was close.
    Review,
    /// Shifted sideways with no vehicle close.
    ShiftOnly,
    NoTrigger,
}

impl Status {
    pub fn as_str(self) -> &'static str {
        match self {
            Status::Review => "review",
            Status::ShiftOnly => "shift_only",
            Status::NoTrigger => "no_trigger",
        }
    }
    pub fn is_shift(self) -> bool {
        self != Status::NoTrigger
    }
}

/// A rider and zone pair with enough coverage to be judged.
#[derive(Debug, Clone, PartialEq)]
pub struct Observation {
    pub track: i64,
    pub zone: usize,
    pub frame: i64,
    pub seconds: f64,
    pub status: Status,
    /// Signed shift as a fraction of road width. `None` when nothing triggered.
    pub lateral: Option<f64>,
    pub nearby: Vec<i64>,
}

/// A rider left out of the analysis, and why.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Exclusion {
    pub track: i64,
    pub reason: &'static str,
}
