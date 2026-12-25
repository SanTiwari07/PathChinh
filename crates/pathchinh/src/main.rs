//! `pathchinh`: analyse trajectories, build the offline review and run the hub.

mod hub;
mod review;

use anyhow::{bail, Context, Result};
use clap::{Args, Parser, Subcommand};
use pathchinh_core::bundle::{bundle, canonical, Label, Paths};
use pathchinh_core::detect::{analyse, Analysis, Scale};
use pathchinh_core::inject::{plant, Hazard};
use pathchinh_core::screen::Decision;
use pathchinh_core::trajectory::{Bounds, Recording};
use pathchinh_core::{slow, synth, table, Kind};
use std::collections::{BTreeMap, BTreeSet};
use std::path::{Path, PathBuf};

#[derive(Parser)]
#[command(name = "pathchinh", version, about = "Find road sections where riders keep moving sideways")]
struct Cli {
    #[command(subcommand)]
    command: Command,
}

#[derive(Subcommand)]
enum Command {
    /// Screen a trajectory CSV (track ID, type, x, y, time) and save the result tables
    Analyse(AnalyseArgs),
    /// Build the offline review page from saved runs
    Build(BuildArgs),
    /// Repeat the synthetic checks with known answers
    Bench,
    /// Plant a known hazard into real tracks and count how often it is found
    Plant(PlantArgs),
    /// Start the hub: receive rides from nodes, screen the road, record engineers' decisions
    Serve(hub::ServeArgs),
    /// Screen a folder of ride files without starting the hub
    Rides {
        folder: PathBuf,
        #[arg(long, default_value = "demo/demo-road.json")]
        road: PathBuf,
    },
}

#[derive(Args)]
struct BuildArgs {
    /// HTML file to write
    #[arg(long, default_value = "demo/PathChinh.html")]
    out: PathBuf,
    /// Saved review.json files. Default: the reference runs and the full sites in results/
    #[arg(long)]
    run: Vec<PathBuf>,
    /// Repository folder
    #[arg(long, default_value = ".")]
    root: PathBuf,
}

#[derive(Args)]
struct PlantArgs {
    file: PathBuf,
    #[arg(long, num_args = 4, value_names = ["ENTRY_X", "EXIT_X", "LOW_Y", "HIGH_Y"], allow_negative_numbers = true, required = true)]
    bounds: Vec<f64>,
    /// Sideways distance of the planted dodge, metres
    #[arg(long, default_value_t = 1.0)]
    dodge: f64,
    /// Repeats per zone and share
    #[arg(long, default_value_t = 20)]
    repeats: u32,
    /// New CSV file for the counts
    #[arg(long)]
    out: PathBuf,
}

#[derive(Args)]
struct AnalyseArgs {
    /// Trajectory export in local metres
    file: PathBuf,
    /// Road rectangle in the file's metres. Travel runs from entry to exit
    #[arg(long, num_args = 4, value_names = ["ENTRY_X", "EXIT_X", "LOW_Y", "HIGH_Y"], allow_negative_numbers = true, required = true)]
    bounds: Vec<f64>,
    /// Smallest sideways shift that counts, metres
    #[arg(long, default_value_t = 0.60)]
    threshold: f64,
    /// Use the experimental detector that also sees slow shifts
    #[arg(long)]
    slow: bool,
    /// Blind test: first hide a hazard in one zone, chosen by this number. 15% of riders dodge it
    /// by 1 m. The zone is not in the results. It is written to answer.txt
    #[arg(long, value_name = "SEED")]
    hide: Option<u32>,
    /// New folder for the result tables and review.json
    #[arg(long)]
    out: PathBuf,
    /// Short name used in links
    #[arg(long, default_value = "site")]
    id: String,
    #[arg(long, default_value = "My road")]
    title: String,
    /// Who recorded the data, and under what licence
    #[arg(long, default_value = "User-supplied trajectories")]
    credit: String,
}

fn main() -> Result<()> {
    match Cli::parse().command {
        Command::Analyse(args) => run_analyse(args),
        Command::Build(args) => run_build(args),
        Command::Bench => run_bench(),
        Command::Plant(args) => run_plant(args),
        Command::Serve(args) => hub::serve(args),
        Command::Rides { folder, road } => hub::screen_folder(&road, &folder),
    }
}

fn run_analyse(args: AnalyseArgs) -> Result<()> {
    if args.out.exists() {
        bail!("{} already exists. Choose a new folder.", args.out.display());
    }
    let b = &args.bounds;
    let bounds = Bounds { entry: b[0], exit: b[1], low: b[2], high: b[3] };
    let recording = Recording::open(&args.file).context("Could not read the trajectory file")?;
    let mut points = recording.select(bounds)?;
    let hidden = args.hide.map(|seed| {
        let zone = 1 + synth::PyRandom::new(seed).below(5) as usize;
        points = plant(&points, Hazard { zone, share: 0.15, offset: 1.0 / bounds.width(), seed });
        zone
    });
    let scale = Scale::Metres { width: bounds.width(), length: bounds.length(), threshold: args.threshold };
    let detect = if args.slow { slow::analyse } else { analyse };
    let analysis = detect(&points, scale)?;
    table::write_all(&args.out, None, &analysis)?;

    let in_view: BTreeSet<i64> = points.iter().filter(|p| p.kind == Kind::Motorcycle).map(|p| p.track).collect();
    let mut audit = serde_json::json!({
        "source_file": args.file.file_name().map(|n| n.to_string_lossy()),
        "source_rows": recording.source_rows,
        "vehicle_ids": recording.vehicles.len(),
        "motorcycle_ids": recording.motorcycles(),
        "motorcycles_in_view": in_view.len(),
        "ignored_rows_by_class": recording.ignored,
        "median_step_s": recording.step,
        "duration_s": recording.duration(),
        "bounds": args.bounds,
        "method": if args.slow { "matched-v2x" } else { "matched-v1" },
        "shift_threshold_m": args.threshold,
        "retained_points": points.len(),
    });
    if let Some(seed) = args.hide {
        audit["planted"] = serde_json::json!({"seed": seed, "share_percent": 15, "dodge_m": 1.0});
    }
    std::fs::write(args.out.join("audit.json"), serde_json::to_string_pretty(&audit)? + "\n")?;
    let mut sensitivity = BTreeMap::new();
    for cm in [45, 60, 75] {
        let threshold = cm as f64 / 100.0;
        let scale = Scale::Metres { width: bounds.width(), length: bounds.length(), threshold };
        sensitivity.insert(cm, detect(&points, scale)?.zones);
    }
    let label = Label {
        id: args.id,
        title: args.title,
        source: if hidden.is_some() { "Observed tracks · one hazard planted" } else { "Observed tracks · unlabelled" }.into(),
        credit: args.credit,
        mode: format!("{:.2} m", args.threshold),
        method: if args.slow { "matched-v2x" } else { "matched-v1" }.into(),
    };
    let run = bundle(&label, &points, &analysis, audit, &sensitivity, Paths::ShiftedOnly);
    std::fs::write(args.out.join("review.json"), canonical(&run) + "\n")?;
    println!("{} motorcycles in view over {:.0} s", in_view.len(), recording.duration());
    print_zones(&analysis);
    if let Some(zone) = hidden {
        let answer = args.out.join("answer.txt");
        std::fs::write(&answer, format!("Hazard hidden in zone {zone}\n"))?;
        println!("One hazard was hidden before this analysis. The answer is in {}", answer.display());
    }
    Ok(())
}

fn print_zones(a: &Analysis) {
    println!("Zone  Matched  Shifts  Nearby   Rate%  Own base%  Excess  Adj. p    Decision");
    for z in &a.zones {
        let rates = z.rates.map_or("      -          -       -  -       ".into(), |r| {
            format!("{:>7.2}  {:>9.2}  {:>6.2}  {:<8.2e}", r.per_100, r.baseline_per_100, r.excess_pp, r.p_adjusted)
        });
        println!("{:>4}  {:>7}  {:>6}  {:>6} {rates}  {}", z.zone, z.matched, z.shifts, z.nearby, z.decision.as_str());
    }
}

fn run_bench() -> Result<()> {
    let trials = synth::trials()?;
    let count = |f: &dyn Fn(&synth::Trial) -> bool| trials.iter().filter(|t| f(t)).count();
    println!("Invented riders with known answers");
    println!("  Planted cluster found            {} of 60", count(&|t| t.target_found()));
    println!("  Extra zones flagged beside it    {} of 60", count(&|t| t.planted && t.extra_zones() > 0));
    println!("  Random-only roads flagged        {} of 60", count(&|t| !t.planted && t.extra_zones() > 0));
    println!("  Same roads under the count rule  {} of 60", count(&|t| !t.planted && !t.old_zones.is_empty()));
    println!("One-metre shifts seen, by how long the rider takes");
    for d in [0.4, 0.8, 1.0, 1.25, 1.5, 1.75, 2.0] {
        let (v1, v2) = (synth::duration_hits(d, analyse)?, synth::duration_hits(d, slow::analyse)?);
        println!("  {d:<4} s  reference {v1:>2} of 40   slow-shift {v2:>2} of 40");
    }
    Ok(())
}

/// Detection counts for planted hazards. Every zone, five shares of riders, both detectors.
fn run_plant(args: PlantArgs) -> Result<()> {
    if args.out.exists() {
        bail!("{} already exists. Choose a new file.", args.out.display());
    }
    let b = &args.bounds;
    let bounds = Bounds { entry: b[0], exit: b[1], low: b[2], high: b[3] };
    let points = Recording::open(&args.file)?.select(bounds)?;
    let scale = Scale::Metres { width: bounds.width(), length: bounds.length(), threshold: 0.60 };
    let mut csv = String::from("method,share_percent,zone,runs,found,next_zone_flagged,elsewhere_flagged\n");
    for (name, detect) in [("matched-v1", analyse as fn(&_, _) -> _), ("matched-v2x", slow::analyse)] {
        for share in [5, 10, 15, 20, 30] {
            for zone in 1..=5 {
                let runs: Vec<(bool, bool, usize)> = std::thread::scope(|scope| {
                    let jobs: Vec<_> = (0..args.repeats)
                        .map(|seed| {
                            let points = &points;
                            scope.spawn(move || {
                                let hazard = Hazard {
                                    zone,
                                    share: share as f64 / 100.0,
                                    offset: args.dodge / bounds.width(),
                                    seed: 1000 * zone as u32 + seed,
                                };
                                let zones = detect(&plant(points, hazard), scale)?.zones;
                                let flagged = |z: usize| zones[z - 1].decision == Decision::Inspect;
                                // Riders often finish returning to their line in the next zone.
                                let next = zone < 5 && flagged(zone + 1);
                                let elsewhere = (1..=5).filter(|z| *z != zone && *z != zone + 1 && flagged(*z)).count();
                                pathchinh_core::Result::Ok((flagged(zone), next, elsewhere))
                            })
                        })
                        .collect();
                    jobs.into_iter().map(|j| j.join().expect("worker")).collect::<pathchinh_core::Result<Vec<_>>>()
                })?;
                let found = runs.iter().filter(|r| r.0).count();
                let next = runs.iter().filter(|r| r.1).count();
                let elsewhere: usize = runs.iter().map(|r| r.2).sum();
                csv += &format!("{name},{share},{zone},{},{found},{next},{elsewhere}\n", args.repeats);
            }
        }
    }
    std::fs::write(&args.out, &csv)?;
    print!("{csv}");
    Ok(())
}

/// The full-length sites, in the order they appear on the page.
const SITES: [&str; 3] = ["DEL_4", "NDA_1", "NDA_2"];

fn run_build(args: BuildArgs) -> Result<()> {
    let (runs, evidence) = if args.run.is_empty() {
        let results = args.root.join("results");
        let mut runs = Vec::new();
        for site in SITES {
            runs.push(review::load_run(&results.join(site).join("60cm/review.json"))?);
        }
        runs.extend(review::reference_runs(&args.root)?);
        (runs, planted_summary(&results)?)
    } else {
        (args.run.iter().map(|p| review::load_run(p)).collect::<Result<_>>()?, serde_json::Value::Null)
    };
    std::fs::write(&args.out, review::page(runs, evidence)?)?;
    println!("Created {}", args.out.display());
    Ok(())
}

/// Totals per method and share of riders, from the planted-hazard files.
fn planted_summary(results: &Path) -> Result<serde_json::Value> {
    let mut totals: BTreeMap<(String, u32), [u32; 4]> = BTreeMap::new();
    for site in SITES {
        let text = std::fs::read_to_string(results.join(site).join("planted.csv"))?;
        for line in text.lines().skip(1) {
            let cells: Vec<&str> = line.split(',').collect();
            let sum = totals.entry((cells[0].into(), cells[1].parse()?)).or_default();
            for (total, cell) in sum.iter_mut().zip(&cells[3..]) {
                *total += cell.parse::<u32>()?;
            }
        }
    }
    let rows: Vec<_> = totals
        .iter()
        .map(|((method, share), [runs, found, next, elsewhere])| {
            serde_json::json!({"method": method, "share": share, "runs": runs, "found": found, "next": next, "elsewhere": elsewhere})
        })
        .collect();
    Ok(serde_json::json!({ "planted": rows }))
}
