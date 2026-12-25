//! Packs one analysed road into the JSON the review page reads, with a fingerprint.
//!
//! The text form follows Python's `json.dumps(sort_keys=True, separators=(',', ':'))` so that both
//! implementations give the same SHA-256 for the same run.

use crate::detect::Analysis;
use crate::num::{repr, round_to};
use crate::screen::ZoneResult;
use crate::table::ids;
use crate::{Kind, Point};
use serde_json::{json, Map, Value};
use sha2::{Digest, Sha256};
use std::collections::{BTreeMap, BTreeSet};
use std::fmt::Write;

/// How a run is described to the reviewer.
#[derive(Debug, Clone)]
pub struct Label {
    pub id: String,
    pub title: String,
    pub source: String,
    pub credit: String,
    pub mode: String,
    pub method: String,
}

/// Which rider paths to embed.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Paths {
    /// Every vehicle, full precision.
    All,
    /// Riders who shifted and the vehicles beside them. Rounded to about a millimetre.
    ShiftedOnly,
}

pub fn zone_json(z: &ZoneResult) -> Value {
    let rate = |pick: fn(&crate::screen::Rates) -> f64| z.rates.as_ref().map_or(json!(""), |r| json!(pick(r)));
    json!({
        "zone": z.zone,
        "observed_tracks": z.observed,
        "eligible_tracks": z.matched,
        "all_shifts": z.shifts,
        "nearby_shifts": z.nearby,
        "shift_only": z.shifts - z.nearby,
        "per_100": rate(|r| r.per_100),
        "baseline_per_100": rate(|r| r.baseline_per_100),
        "excess_pp": rate(|r| r.excess_pp),
        "p_adjusted": rate(|r| r.p_adjusted),
        "repeat_location": z.decision.as_str(),
        "review_priority": z.priority.map_or(json!(""), |p| json!(p)),
    })
}

/// Build the run. `sensitivity` maps a threshold in centimetres to its zone table.
pub fn bundle(
    label: &Label,
    points: &[Point],
    analysis: &Analysis,
    audit: Value,
    sensitivity: &BTreeMap<u32, Vec<ZoneResult>>,
    keep: Paths,
) -> Value {
    let mut coverage: BTreeMap<i64, usize> = BTreeMap::new();
    for o in &analysis.observations {
        *coverage.entry(o.track).or_default() += 1;
    }
    let observations: Vec<Value> = analysis
        .observations
        .iter()
        .map(|o| {
            json!({
                "track": o.track,
                "zone": o.zone,
                "frame": o.frame,
                "seconds": o.seconds,
                "status": o.status.as_str(),
                "lateral_fraction": o.lateral.map_or(json!(0), |v| json!(v)),
                "nearby_ids": ids(o),
                "matched": coverage[&o.track] >= 3,
            })
        })
        .collect();

    let mut wanted: BTreeSet<i64> = BTreeSet::new();
    for o in analysis.observations.iter().filter(|o| o.status.is_shift()) {
        wanted.insert(o.track);
        wanted.extend(&o.nearby);
    }
    let mut sorted: Vec<&Point> = points.iter().filter(|p| keep == Paths::All || wanted.contains(&p.track)).collect();
    sorted.sort_by_key(|p| p.frame);
    let mut paths: Map<String, Value> = Map::new();
    for p in sorted {
        let (x, s) = if keep == Paths::All { (p.x, p.s) } else { (round_to(p.x, 4), round_to(p.s, 5)) };
        let path = paths.entry(p.track.to_string()).or_insert_with(|| json!([]));
        path.as_array_mut().expect("array").push(json!([p.frame, p.seconds, x, s, p.kind.as_str()]));
    }

    let riders: BTreeSet<i64> = points.iter().filter(|p| p.kind == Kind::Motorcycle).map(|p| p.track).collect();
    let tables: Map<String, Value> =
        sensitivity.iter().map(|(cm, z)| (cm.to_string(), z.iter().map(zone_json).collect())).collect();
    let mut run = json!({
        "id": label.id,
        "title": label.title,
        "source": label.source,
        "credit": label.credit,
        "mode": label.mode,
        "method": label.method,
        "observed": riders.len(),
        "eligible": coverage.len(),
        "matched": coverage.values().filter(|n| **n >= 3).count(),
        "observations": observations,
        "paths": paths,
        "excluded": analysis.excluded.iter().map(|e| json!({"track": e.track, "reason": e.reason})).collect::<Vec<_>>(),
        "zones": analysis.zones.iter().map(zone_json).collect::<Vec<_>>(),
        "audit": audit,
        "sensitivity": tables,
    });
    if keep == Paths::ShiftedOnly {
        run["shifted_paths_only"] = json!(true);
    }
    run["fingerprint"] = json!(fingerprint(&run));
    run
}

/// SHA-256 of the canonical text. Detects a note paired with the wrong analysis.
pub fn fingerprint(run: &Value) -> String {
    Sha256::digest(canonical(run)).iter().fold(String::new(), |mut hex, byte| {
        write!(hex, "{byte:02x}").expect("write to string");
        hex
    })
}

/// Compact JSON with sorted keys and Python number formatting. Integer keys sort by value.
pub fn canonical(value: &Value) -> String {
    let mut out = String::new();
    encode(value, &mut out);
    out
}

fn encode(value: &Value, out: &mut String) {
    match value {
        Value::Number(n) if n.is_f64() => out.push_str(&repr(n.as_f64().expect("float"))),
        Value::Array(items) => {
            out.push('[');
            for (i, item) in items.iter().enumerate() {
                if i > 0 {
                    out.push(',');
                }
                encode(item, out);
            }
            out.push(']');
        }
        Value::Object(map) => {
            let mut keys: Vec<(&String, Option<i64>)> = map.keys().map(|k| (k, k.parse().ok())).collect();
            keys.sort_by(|a, b| a.1.cmp(&b.1).then(a.0.cmp(b.0)));
            out.push('{');
            for (i, (key, _)) in keys.iter().enumerate() {
                if i > 0 {
                    out.push(',');
                }
                encode(&Value::String((*key).clone()), out);
                out.push(':');
                encode(&map[*key], out);
            }
            out.push('}');
        }
        other => out.push_str(&other.to_string()),
    }
}
