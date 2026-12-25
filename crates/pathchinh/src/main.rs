//! `pathchinh`: analyse trajectories, build the offline review and run the hub.

use anyhow::{bail, Context, Result};
use clap::{Args, Parser, Subcommand};
use pathchinh_core::detect::{analyse, Analysis, Scale};
use pathchinh_core::trajectory::{Bounds, Recording};
use pathchinh_core::{synth, table, Kind};
use std::collections::BTreeSet;
use std::path::PathBuf;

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
    /// Repeat the synthetic checks with known answers
    Bench,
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
    /// New folder for observations.csv, excluded.csv, zones.csv and audit.json
    #[arg(long)]
    out: PathBuf,
}

fn main() -> Result<()> {
    match Cli::parse().command {
        Command::Analyse(args) => run_analyse(args),
        Command::Bench => run_bench(),
    }
}

fn run_analyse(args: AnalyseArgs) -> Result<()> {
    if args.out.exists() {
        bail!("{} already exists. Choose a new folder.", args.out.display());
    }
    let b = &args.bounds;
    let bounds = Bounds { entry: b[0], exit: b[1], low: b[2], high: b[3] };
    let recording = Recording::open(&args.file).context("Could not read the trajectory file")?;
    let points = recording.select(bounds)?;
    let scale = Scale::Metres { width: bounds.width(), length: bounds.length(), threshold: args.threshold };
    let analysis = analyse(&points, scale)?;
    table::write_all(&args.out, None, &analysis)?;

    let in_view: BTreeSet<i64> = points.iter().filter(|p| p.kind == Kind::Motorcycle).map(|p| p.track).collect();
    let audit = serde_json::json!({
        "source_file": args.file.file_name().map(|n| n.to_string_lossy()),
        "source_rows": recording.source_rows,
        "vehicle_ids": recording.vehicles.len(),
        "motorcycle_ids": recording.motorcycles(),
        "motorcycles_in_view": in_view.len(),
        "ignored_rows_by_class": recording.ignored,
        "median_step_s": recording.step,
        "duration_s": recording.duration(),
        "bounds": args.bounds,
        "shift_threshold_m": args.threshold,
        "retained_points": points.len(),
    });
    std::fs::write(args.out.join("audit.json"), serde_json::to_string_pretty(&audit)? + "\n")?;
    println!("{} motorcycles in view over {:.0} s", in_view.len(), recording.duration());
    print_zones(&analysis);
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
        println!("  {d:<4} s  {} of 40", synth::duration_hits(d, analyse)?);
    }
    Ok(())
}
