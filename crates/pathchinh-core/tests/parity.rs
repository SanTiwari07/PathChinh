//! The Rust core must reproduce the frozen Python reference.
//! Observation, exclusion, zone and trial files are compared as exact text.

use pathchinh_core::detect::{analyse, Scale};
use pathchinh_core::trajectory::{Bounds, Recording};
use pathchinh_core::{synth, table, Point};
use std::path::{Path, PathBuf};

fn reference(path: &str) -> PathBuf {
    Path::new(env!("CARGO_MANIFEST_DIR")).join("../../tests/reference").join(path)
}

fn text(path: &str) -> String {
    std::fs::read_to_string(reference(path)).unwrap().replace("\r\n", "\n")
}

const NOIDA: Bounds = Bounds { entry: -20.0, exit: 120.0, low: 44.0, high: 58.0 };

fn metres(threshold: f64) -> Scale {
    Scale::Metres { width: 14.0, length: 140.0, threshold }
}

fn same_analysis(points: &[Point], scale: Scale, folder: &str) {
    let a = analyse(points, scale).unwrap();
    assert_eq!(table::observations_csv(&a.observations), text(&format!("{folder}/observations.csv")));
    assert_eq!(table::excluded_csv(&a), text(&format!("{folder}/excluded.csv")));
    assert_eq!(table::zones_csv(&a.zones), text(&format!("{folder}/zones.csv")));
}

/// cos() may differ in the last bit between C libraries. Nothing larger is accepted.
fn same_tracks(actual: &[Point], folder: &str) {
    let expected = table::read_tracks(&reference(&format!("{folder}/tracks.csv"))).unwrap();
    assert_eq!(actual.len(), expected.len());
    for (a, b) in actual.iter().zip(&expected) {
        assert_eq!((a.frame, a.track, a.kind, a.seconds), (b.frame, b.track, b.kind, b.seconds));
        assert!((a.x - b.x).abs() <= 1e-12 && (a.s - b.s).abs() <= 1e-12, "{a:?} {b:?}");
    }
}

#[test]
fn simulated_roads() {
    for (points, folder) in [(synth::quiet_road(), "checks/quiet"), (synth::busy_road(), "checks/busy")] {
        same_tracks(&points, folder);
        same_analysis(&points, Scale::Fraction, folder);
    }
}

#[test]
fn noida_excerpt() {
    let recording = Recording::open(&reference("data/NDA_1_first120s.csv")).unwrap();
    assert_eq!((recording.source_rows, recording.motorcycles()), (14_747, 51));
    assert_eq!(recording.ignored["Pedestrian"], 220);
    let points = recording.select(NOIDA).unwrap();
    assert_eq!(table::tracks_csv(&points), text("noida/tracks.csv"));
    same_analysis(&points, metres(0.60), "noida");
    for cm in [45, 60, 75] {
        let a = analyse(&points, metres(cm as f64 / 100.0)).unwrap();
        assert_eq!(table::zones_csv(&a.zones), text(&format!("sensitivity/{cm}cm.csv")));
    }
}

#[test]
fn benchmark_trials() {
    let trials = synth::trials().unwrap();
    assert_eq!(synth::trials_csv(&trials), text("checks/trials.csv"));
}

#[test]
fn known_limit_slow_shifts_are_missed() {
    for (duration, want) in [(0.4, 40), (0.8, 40), (1.0, 40), (1.25, 40), (1.5, 0), (1.75, 0), (2.0, 0)] {
        assert_eq!(synth::duration_hits(duration, analyse).unwrap(), want, "{duration} s");
    }
}
