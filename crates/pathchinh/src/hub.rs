//! The hub: receives rides, screens the road and records what engineers decide.
//!
//! It never decides that a hazard exists. Only an engineer's answer reaches riders.

use anyhow::{bail, Context, Result};
use axum::extract::{DefaultBodyLimit, State};
use axum::http::{header, HeaderMap, StatusCode};
use axum::response::{Html, IntoResponse, Response};
use axum::routing::{get, post};
use axum::{Json, Router};
use pathchinh_core::ride::{screen, summarise, Ride, Road, Summary};
use pathchinh_core::screen::{Decision as Screen, ZoneResult, MIN_RIDERS};
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
use sha2::{Digest, Sha256};
use std::net::{IpAddr, SocketAddr};
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex};
use std::time::{SystemTime, UNIX_EPOCH};

#[derive(clap::Args)]
pub struct ServeArgs {
    /// Road file: title, section length and GPS line
    #[arg(long, default_value = "examples/demo-road.json")]
    road: PathBuf,
    /// Folder for received rides and decisions
    #[arg(long, default_value = "hub-data")]
    data: PathBuf,
    /// Address to listen on. Use 0.0.0.0 to accept nodes on your WiFi
    #[arg(long, default_value = "127.0.0.1")]
    host: IpAddr,
    #[arg(long, default_value_t = 8080)]
    port: u16,
    /// Engineer key. A new one is made at each start if you leave this out
    #[arg(long, env = "PATHCHINH_KEY", hide_env_values = true)]
    key: Option<String>,
}

#[derive(Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "lowercase")]
enum Outcome {
    /// Hazard found on site. Riders are warned.
    Hazard,
    /// Nothing found on site.
    Clear,
    /// Hazard fixed. The warning ends and the section is measured again.
    Repaired,
}

#[derive(Clone, Serialize, Deserialize)]
struct Decision {
    section: usize,
    outcome: Outcome,
    by: String,
    note: String,
    unix: u64,
    /// Riders per 100 who moved aside here, and the same riders elsewhere, when this was decided.
    per_100: Option<f64>,
    baseline_per_100: Option<f64>,
    at: Option<[f64; 2]>,
}

#[derive(Default, Serialize, Deserialize)]
struct Store {
    road: String,
    /// Newest ride per node, in order of first arrival.
    rides: Vec<Summary>,
    seen: Vec<String>,
    decisions: Vec<Decision>,
}

struct Hub {
    road: Road,
    file: PathBuf,
    node_key: String,
    engineer_key: String,
    store: Mutex<Store>,
}

type Reply = Result<Response, (StatusCode, String)>;
fn refuse<T>(code: StatusCode, why: impl ToString) -> Result<T, (StatusCode, String)> {
    Err((code, why.to_string()))
}

impl Hub {
    fn open(road: Road, folder: &Path, engineer_key: String) -> Result<Self> {
        std::fs::create_dir_all(folder)?;
        let file = folder.join("hub.json");
        let identity = serde_json::to_string(&road)?;
        let store = if file.exists() {
            let store: Store = serde_json::from_str(&std::fs::read_to_string(&file)?).context("hub.json is damaged")?;
            if store.road != identity {
                bail!("{} belongs to another road. Choose another --data folder.", folder.display());
            }
            store
        } else {
            Store { road: identity, ..Store::default() }
        };
        let node_key = hex(&Sha256::digest(format!("pathchinh-node:{engineer_key}")))[..20].to_string();
        Ok(Hub { road, file, node_key, engineer_key, store: Mutex::new(store) })
    }

    fn save(&self, store: &Store) -> Result<(), (StatusCode, String)> {
        let write = || -> Result<()> {
            let part = self.file.with_extension("part");
            std::fs::write(&part, serde_json::to_vec_pretty(store)?)?;
            Ok(std::fs::rename(&part, &self.file)?)
        };
        write().or_else(|e| refuse(StatusCode::INTERNAL_SERVER_ERROR, format!("Could not save: {e}")))
    }

    fn allow(&self, headers: &HeaderMap, keys: &[&str]) -> Result<(), (StatusCode, String)> {
        let given =
            headers.get(header::AUTHORIZATION).and_then(|v| v.to_str().ok()).and_then(|v| v.strip_prefix("Bearer "));
        // Compare hashes so timing says nothing about the key.
        let hash = |s: &str| Sha256::digest(s.as_bytes());
        match given {
            Some(g) if keys.iter().any(|k| hash(k) == hash(g)) => Ok(()),
            _ => {
                refuse(StatusCode::UNAUTHORIZED, "Wrong or missing key. Open the link the hub printed when it started.")
            }
        }
    }

    fn zones(&self, store: &Store) -> Result<Vec<ZoneResult>, (StatusCode, String)> {
        screen(&store.rides, self.road.sections()).or_else(|e| refuse(StatusCode::INTERNAL_SERVER_ERROR, e))
    }
}

fn hex(bytes: &[u8]) -> String {
    bytes.iter().map(|b| format!("{b:02x}")).collect()
}

const PAGE: &str = include_str!("../../../ui/hub.html");
const APP: &str = include_str!("../../../ui/hub.js");

async fn page() -> Html<String> {
    let style = concat!(include_str!("../../../ui/fonts.css"), include_str!("../../../ui/style.css"));
    Html(PAGE.replace("@@style@@", style).replace("@@app@@", APP))
}

async fn state(State(hub): State<Arc<Hub>>, headers: HeaderMap) -> Reply {
    hub.allow(&headers, &[&hub.engineer_key])?;
    let store = hub.store.lock().unwrap();
    let sections: Vec<Value> = hub
        .zones(&store)?
        .iter()
        .map(|z| {
            let here = |f: fn(&pathchinh_core::ride::Section) -> bool| {
                store.rides.iter().filter(|r| f(&r.sections[z.zone - 1])).count()
            };
            json!({
                "section": z.zone,
                "from_m": (z.zone - 1) as f64 * hub.road.section_metres,
                "to_m": z.zone as f64 * hub.road.section_metres,
                "result": z.decision.as_str(),
                "riders": z.matched,
                "shifted": z.shifts,
                "jolts": here(|s| s.covered && s.jolt),
                "per_100": z.rates.map(|r| r.per_100),
                "baseline_per_100": z.rates.map(|r| r.baseline_per_100),
                "p_adjusted": z.rates.map(|r| r.p_adjusted),
                "latest": store.decisions.iter().rev().find(|d| d.section == z.zone),
            })
        })
        .collect();
    Ok(Json(json!({
        "title": hub.road.title, "simulated": hub.road.simulated, "length_m": hub.road.length().round(),
        "riders": store.rides.len(), "riders_needed": MIN_RIDERS, "sections": sections, "decisions": store.decisions,
    }))
    .into_response())
}

async fn add_ride(State(hub): State<Arc<Hub>>, headers: HeaderMap, body: String) -> Reply {
    hub.allow(&headers, &[&hub.engineer_key, &hub.node_key])?;
    let ride = Ride::parse(&body).or_else(|e| refuse(StatusCode::BAD_REQUEST, e))?;
    let summary = summarise(&hub.road, &ride).or_else(|e| refuse(StatusCode::UNPROCESSABLE_ENTITY, e))?;
    let mut store = hub.store.lock().unwrap();
    let id = format!("{}/{}", ride.node, ride.id);
    if store.seen.contains(&id) {
        // A node resends when it missed our answer. Say yes so that it can clear its memory.
        return Ok(Json(json!({"accepted": true, "new": false})).into_response());
    }
    store.seen.push(id);
    match store.rides.iter_mut().find(|r| r.node == summary.node) {
        Some(old) => *old = summary,
        None => store.rides.push(summary),
    }
    hub.save(&store)?;
    Ok((StatusCode::CREATED, Json(json!({"accepted": true, "new": true}))).into_response())
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Answer {
    section: usize,
    outcome: Outcome,
    by: String,
    note: String,
}

async fn decide(State(hub): State<Arc<Hub>>, headers: HeaderMap, Json(a): Json<Answer>) -> Reply {
    hub.allow(&headers, &[&hub.engineer_key])?;
    let (by, note) = (a.by.trim(), a.note.trim());
    if by.is_empty() || note.is_empty() || by.chars().count() > 80 || note.chars().count() > 1000 {
        return refuse(StatusCode::BAD_REQUEST, "Add your name and what you saw on site");
    }
    let mut store = hub.store.lock().unwrap();
    let zones = hub.zones(&store)?;
    let Some(zone) = a.section.checked_sub(1).and_then(|i| zones.get(i)) else {
        return refuse(StatusCode::NOT_FOUND, "No such section");
    };
    let warned =
        store.decisions.iter().rev().find(|d| d.section == a.section).filter(|d| d.outcome == Outcome::Hazard).cloned();
    match a.outcome {
        Outcome::Repaired if warned.is_none() => {
            return refuse(StatusCode::CONFLICT, "Only a confirmed hazard can be marked repaired")
        }
        Outcome::Hazard if zone.decision != Screen::Inspect => {
            return refuse(
                StatusCode::CONFLICT,
                "The rides do not single out this section, so it cannot be confirmed here",
            )
        }
        _ => {}
    }
    let places: Vec<f64> = store.rides.iter().filter_map(|r| r.sections[a.section - 1].swerve_at).collect();
    let mean = places.iter().sum::<f64>() / places.len().max(1) as f64;
    store.decisions.push(Decision {
        section: a.section,
        outcome: a.outcome,
        by: by.into(),
        note: note.into(),
        unix: SystemTime::now().duration_since(UNIX_EPOCH).map_or(0, |d| d.as_secs()),
        per_100: zone.rates.map(|r| r.per_100),
        baseline_per_100: zone.rates.map(|r| r.baseline_per_100),
        at: if a.outcome == Outcome::Hazard { Some(hub.road.point_at(mean)) } else { warned.and_then(|d| d.at) },
    });
    if a.outcome == Outcome::Repaired {
        // Old rides say nothing about the repaired surface. Measure this section again from zero.
        for ride in &mut store.rides {
            ride.sections[a.section - 1] = Default::default();
        }
    }
    hub.save(&store)?;
    Ok(StatusCode::CREATED.into_response())
}

/// `lat,lon` lines for the nodes. Only places an engineer has confirmed and nobody has repaired.
async fn cautions(State(hub): State<Arc<Hub>>) -> String {
    let store = hub.store.lock().unwrap();
    (1..=hub.road.sections())
        .filter_map(|n| store.decisions.iter().rev().find(|d| d.section == n))
        .filter(|d| d.outcome == Outcome::Hazard)
        .filter_map(|d| d.at)
        .map(|[lat, lon]| format!("{lat:.6},{lon:.6}\n"))
        .collect()
}

fn router(hub: Arc<Hub>) -> Router {
    Router::new()
        .route("/", get(page))
        .route("/api/state", get(state))
        .route("/api/rides", post(add_ride))
        .route("/api/decisions", post(decide))
        .route("/api/cautions", get(cautions))
        .layer(DefaultBodyLimit::max(2 * 1024 * 1024))
        .with_state(hub)
}

pub fn serve(args: ServeArgs) -> Result<()> {
    let road = Road::parse(
        &std::fs::read_to_string(&args.road).with_context(|| format!("Could not read {}", args.road.display()))?,
    )?;
    let key = match args.key {
        Some(k) if k.len() < 12 => bail!("Choose an engineer key of at least 12 characters"),
        Some(k) => k,
        None => {
            let mut bytes = [0u8; 16];
            getrandom::fill(&mut bytes).map_err(|e| anyhow::anyhow!("No random numbers available: {e}"))?;
            hex(&bytes)
        }
    };
    let hub = Arc::new(Hub::open(road, &args.data, key)?);
    tokio::runtime::Runtime::new()?.block_on(async {
        let listener = tokio::net::TcpListener::bind(SocketAddr::new(args.host, args.port))
            .await
            .context("Could not open that port")?;
        let shown = if args.host.is_unspecified() { "127.0.0.1".into() } else { args.host.to_string() };
        println!("{}", hub.road.title);
        println!("Engineer page   http://{shown}:{}/#{}", args.port, hub.engineer_key);
        println!("Key for nodes   {}", hub.node_key);
        println!("Data folder     {}", args.data.display());
        println!("Press Ctrl+C to stop");
        axum::serve(listener, router(hub))
            .with_graceful_shutdown(async {
                let _ = tokio::signal::ctrl_c().await;
            })
            .await?;
        Ok(())
    })
}

/// Screen a folder of ride files without a server.
pub fn screen_folder(road: &Path, folder: &Path) -> Result<()> {
    let road = Road::parse(&std::fs::read_to_string(road)?)?;
    let mut files: Vec<_> =
        std::fs::read_dir(folder)?.collect::<std::io::Result<Vec<_>>>()?.into_iter().map(|e| e.path()).collect();
    files.sort();
    let mut rides: Vec<Summary> = Vec::new();
    for file in files.iter().filter(|f| f.extension().is_some_and(|e| e == "csv")) {
        match Ride::parse(&std::fs::read_to_string(file)?).and_then(|r| summarise(&road, &r)) {
            Ok(s) => match rides.iter_mut().find(|r| r.node == s.node) {
                Some(old) => *old = s,
                None => rides.push(s),
            },
            Err(e) => eprintln!("Skipped {}: {e}", file.display()),
        }
    }
    println!("{} · {} riders{}", road.title, rides.len(), if road.simulated { " · SIMULATED" } else { "" });
    println!("Section  Riders  Moved aside  Rate%  Own base%  Adj. p    Result");
    for z in screen(&rides, road.sections())? {
        let r = z.rates.map_or(["-".into(), "-".into(), "-".into()], |r| {
            [format!("{:.1}", r.per_100), format!("{:.1}", r.baseline_per_100), format!("{:.1e}", r.p_adjusted)]
        });
        println!(
            "{:>7}  {:>6}  {:>11}  {:>5}  {:>9}  {:<8}  {}",
            z.zone,
            z.matched,
            z.shifts,
            r[0],
            r[1],
            r[2],
            z.decision.as_str()
        );
    }
    Ok(())
}
