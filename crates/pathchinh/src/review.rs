//! Builds the self-contained offline review page.

use anyhow::{bail, ensure, Context, Result};
use pathchinh_core::bundle::{bundle, canonical, fingerprint, Label, Paths};
use pathchinh_core::detect::{analyse, Scale};
use pathchinh_core::{table, Point};
use serde_json::{json, Map, Value};
use std::collections::BTreeMap;
use std::path::Path;

const PAGE: &str = include_str!("../../../ui/index.html");
const STYLE: &str = include_str!("../../../ui/style.css");
const FONTS: &str = include_str!("../../../ui/fonts.css");
const APP: &str = include_str!("../../../ui/app.js");

pub const EXCERPT_CREDIT: &str = "Yawar Ali, K. Ramachandra Rao, Ashish Bhaskar and Niladri Chatterjee. \
Microscopic Vehicle Trajectories from Heterogeneous and Area-Based Traffic. \
https://doi.org/10.5281/zenodo.19699810 · CC BY 4.0 https://creativecommons.org/licenses/by/4.0/ · \
120 s excerpt via https://github.com/NikhilMamilla/Road-Safety-Hackathon/tree/main/data/sample · \
Selected rectangle, normalised tracks and calculated movement summaries.";

fn same_text(folder: &Path, name: &str, actual: &str) -> Result<()> {
    let file = folder.join(name);
    let saved = std::fs::read_to_string(&file).with_context(|| file.display().to_string())?;
    ensure!(saved.replace("\r\n", "\n") == actual, "{} disagrees with a fresh analysis", file.display());
    Ok(())
}

/// The three frozen reference runs. Each is recomputed and must match its saved tables.
pub fn reference_runs(root: &Path) -> Result<Vec<Value>> {
    let base = root.join("reference");
    let mut runs = Vec::new();
    for (id, folder, title) in [
        ("quiet", "checks/quiet", "Quiet road"),
        ("busy", "checks/busy", "Busy road"),
        ("noida", "noida", "Noida · NDA_1"),
    ] {
        let folder = base.join(folder);
        let points: Vec<Point> = table::read_tracks(&folder.join("tracks.csv"))?;
        let measured = id == "noida";
        let scale = |threshold| Scale::Metres { width: 14.0, length: 140.0, threshold };
        let analysis = analyse(&points, if measured { scale(0.60) } else { Scale::Fraction })?;
        same_text(&folder, "observations.csv", &table::observations_csv(&analysis.observations))?;
        same_text(&folder, "excluded.csv", &table::excluded_csv(&analysis))?;
        same_text(&folder, "zones.csv", &table::zones_csv(&analysis.zones))?;
        let mut sensitivity = BTreeMap::new();
        let mut audit = json!({});
        if measured {
            audit = serde_json::from_str(&std::fs::read_to_string(folder.join("input_audit.json"))?)?;
            for cm in [45, 60, 75] {
                let zones = analyse(&points, scale(cm as f64 / 100.0))?.zones;
                same_text(&base.join("sensitivity"), &format!("{cm}cm.csv"), &table::zones_csv(&zones))?;
                sensitivity.insert(cm, zones);
            }
        }
        let text = |a: &str, b: &str| if measured { a.to_string() } else { b.to_string() };
        let label = Label {
            id: id.into(),
            title: title.into(),
            source: text("Observed tracks · unlabelled", "Simulated"),
            credit: text(EXCERPT_CREDIT, "Invented tracks from benchmark.py · simulation only"),
            mode: text("0.60 m", "10.5% of road width"),
            method: "matched-v1".into(),
        };
        runs.push(bundle(&label, &points, &analysis, audit, &sensitivity, Paths::All));
    }
    Ok(runs)
}

/// Read a saved `review.json` and refuse it if anything in it was edited.
pub fn load_run(path: &Path) -> Result<Value> {
    let text = std::fs::read_to_string(path).with_context(|| path.display().to_string())?;
    let run: Value = serde_json::from_str(&text)?;
    let mut bare = run.clone();
    let saved = bare.as_object_mut().and_then(|r| r.remove("fingerprint"));
    ensure!(saved == Some(json!(fingerprint(&bare))), "{} was changed after analysis", path.display());
    Ok(run)
}

/// Assemble the page. `evidence` is optional extra data for the evidence view.
pub fn page(runs: Vec<Value>, evidence: Value) -> Result<String> {
    let mut data = Map::new();
    let mut order = Vec::new();
    for run in runs {
        let id = run["id"].as_str().context("run without an id")?.to_string();
        if !id.chars().all(|c| c.is_ascii_alphanumeric() || c == '-') || ["home", "method", "evidence"].contains(&&*id)
        {
            bail!("Run id {id:?} must use only letters, digits and hyphens");
        }
        order.push(json!(id));
        ensure!(data.insert(id.clone(), run).is_none(), "Two runs are both called {id:?}");
    }
    let all = json!({"order": order, "runs": data, "evidence": evidence});
    // Data goes last so that nothing inside it can be mistaken for a placeholder.
    Ok(PAGE
        .replace("@@style@@", &format!("{FONTS}{STYLE}"))
        .replace("@@app@@", APP)
        .replace("@@data@@", &canonical(&all).replace('<', "\\u003c")))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn root() -> std::path::PathBuf {
        Path::new(env!("CARGO_MANIFEST_DIR")).join("../..")
    }

    /// SHA-256 values produced by the original Python builder on 24 December 2026.
    #[test]
    fn fingerprints_match_the_python_builder() {
        let runs = reference_runs(&root()).unwrap();
        let actual: Vec<&str> = runs.iter().map(|r| r["fingerprint"].as_str().unwrap()).collect();
        assert_eq!(
            actual,
            [
                "c8127d636094952399dfda0701513f9238d7cb15b8ec4edc0e90aae3b1632618",
                "4b18f1105b9a1ef8026ced4e0a72cbd1933560fc3f9e3db2e72cd2c4b74d693d",
                "4689bae980722051d8d5814ec454b57ba37c885203c5791147699f71dc26d6b8",
            ]
        );
    }

    #[test]
    fn refuses_an_edited_run() {
        let saved = root().join("results/NDA_1/60cm/review.json");
        load_run(&saved).unwrap();
        let edited = std::env::temp_dir().join(format!("pathchinh-edited-{}.json", std::process::id()));
        let text = std::fs::read_to_string(&saved).unwrap().replacen("no signal", "inspect video", 1);
        std::fs::write(&edited, text).unwrap();
        let error = load_run(&edited).unwrap_err().to_string();
        std::fs::remove_file(&edited).unwrap();
        assert!(error.contains("changed after analysis"), "{error}");
    }

    #[test]
    fn rejects_reserved_and_repeated_ids() {
        assert!(page(vec![json!({"id": "home"})], Value::Null).is_err());
        assert!(page(vec![json!({"id": "a<b"})], Value::Null).is_err());
        assert!(page(vec![json!({"id": "a"}), json!({"id": "a"})], Value::Null).is_err());
    }

    #[test]
    fn data_cannot_close_the_script_block() {
        let html = page(vec![json!({"id": "a", "title": "</script><b>"})], Value::Null).unwrap();
        assert!(!html.contains("</script><b>"));
    }
}
