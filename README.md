# PathChinh · पथचिह्न

**Riders already know where the road is dangerous. They steer around it. PathChinh reads that.**

It finds places where two-wheeler riders who normally hold their line keep moving sideways, so an engineer can look before someone falls.

| | |
|---|---|
| **Try it now** | Download [`PathChinh.html`](PathChinh.html) and open it. No install, no internet |
| **Hardware** | [Rider node](hardware/rider-node/README.md): ESP32, motion sensor, GPS, about ₹1,035 in parts |
| **PCB** | [Our own board](hardware/rider-node/pcb/README.md), 98 × 62 mm, with KiCad files and gerbers. Passes KiCad's checks. Not manufactured yet |
| **Simulation** | [Wokwi project](https://wokwi.com/projects/484359004953500673), with [our run and log](hardware/rider-node/TESTING.md#in-the-wokwi-esp32-simulator) |
| **Results** | [What worked, what did not](docs/RESULTS.md) |

![Review page with one flagged zone](docs/images/review-road.png)

*A simulated practice road from the review page. Every yellow line is one rider.*

![The rider node with its modules plugged in](hardware/rider-node/pcb/fabrication/board_assembled.png)

*The rider node, a computer picture made from our KiCad board. The board has not been made yet.*

## 1. Theme and problem

**Theme 02: Protecting Two-Wheeler Riders and Pedestrians.** Road Safety Innovation Challenge and Hackathon 2027.

Two-wheeler riders were 46.2% of people killed on Indian roads in 2024. Potholes alone killed 9,438 people from 2020 to 2024. Yet an official black spot needs five serious crashes or ten deaths in three years before it counts. [Sources](docs/SOURCES.md)

## 2. Solution overview

Pothole detectors wait for a wheel to hit something. PathChinh looks for the riders who **avoided** it.

- **Novel part:** each rider is compared with themselves. A rider who weaves everywhere does not count against a place, and a busy road does not look dangerous just because it is busy.
- **Two ways in:** tracks from a camera or drone, or a small box on the bike.
- **A person decides.** PathChinh asks for a visit. Only a hazard an engineer has confirmed reaches riders.

## 3. How it works

1. Find each sideways move of 60 cm or more.
2. Compare each rider's rate here with the same rider's rate on the rest of the road.
3. Flag a section only with 15 or more riders, at least 5 extra riders per 100, and at most a 5% chance of luck after correcting for the number of sections.
4. An engineer checks and records what they found.
5. Riders get a beep before confirmed places. After a repair, the section is measured again.

More: [method](docs/METHOD.md), [architecture](docs/ARCHITECTURE.md).

## 4. Setup and run

**Review page:** open `PathChinh.html` in any modern browser.

**Everything together, with 24 sample rides.** Install [Rust](https://rustup.rs) and [Node.js](https://nodejs.org) 20 or newer, then:

```bash
cargo build --release
cd web
npm start
```

This starts the Rust hub and puts the review page and the engineer page at `http://localhost:3000`. Without Node, `./target/release/pathchinh serve` runs the hub alone.

Open the engineer link it prints. Choose **Add ride files** and select everything in `examples/rides`. One section stands out. Click it, record a visit, and `/api/cautions` at the same address now lists it for riders. The submission ZIP includes a ready-made Windows program, so Rust is not needed there.

**Your own camera tracks:**

```bash
./target/release/pathchinh analyse tracks.csv --bounds ENTRY EXIT LOW HIGH --out my-road
./target/release/pathchinh build --run my-road/review.json --out my-road.html
```

**Change the interface:** it is a React app in [`web/`](web/README.md).

**Rider node:** see [flashing steps](hardware/rider-node/README.md#flash-it).

**All the checks:**

```bash
cargo test                          # Rust, including exact match with the Python version
./target/release/pathchinh bench    # simulated roads with known answers
node tests/note.test.mjs            # inspection notes
node tests/server.mjs               # Node server
python tests/browser.py             # review page in Chrome (needs: pip install playwright)
python tests/hub.py                 # node, hub, engineer, warning, repair
```

## 5. Data and parts

| Data | Licence | Used for |
|---|---|---|
| Ali, Rao, Bhaskar and Chatterjee, vehicle trajectories from Noida and Delhi: [NDA_1, NDA_2](https://doi.org/10.5281/zenodo.19699810), [DEL_4](https://doi.org/10.5281/zenodo.17948345) | CC BY 4.0 | Real traffic. Raw files are not copied here |
| `examples/rides`, practice roads | Ours, simulated | Demo and tests |

Parts for one node cost about **₹1,035**: ESP32 ₹381, MPU6050 ₹235, GPS ₹269, small parts about ₹150. [List and price sources](hardware/rider-node/parts.csv)

Built with Rust (axum, tokio, clap, serde, csv, sha2 and others in [`Cargo.toml`](crates/pathchinh/Cargo.toml)), the Arduino core for ESP32, and TinyGPSPlus. The pages are built with React and esbuild, and served by Node.js. Fonts are Newsreader and DM Sans, under the Open Font License. Road photographs are from Wikimedia Commons, [credited here](web/images/README.md); the hardware pictures are our own computer renders. No machine learning model is used.

## 6. Results, and where it fails

| Test | Result |
|---|---|
| Real traffic: 2,546 motorcycles, 3 recordings | No section flagged. No hazard labels exist to check this against |
| 1 m dodges planted in those real tracks, 15% of riders | Right section found in 286 of 300 runs. Never flagged anywhere but that section or the next one |
| Same, only 5% of riders | 26 of 300. Rare dodges are missed |
| Roads with nothing wrong, simulated | 2 of 60 wrongly flagged. Plain counting: 60 of 60 |
| Node estimator, simulated dodges up to 2 s | 640 of 640 found, usually within 12 cm |
| Rust against the Python version | Same text output on every fixture |

**It fails when** every rider hits the hazard, the whole road is bad, few riders dodge, or a rider drifts across slowly. **It cannot tell** a pothole from a parked van. **Not tested yet:** the node on a moving bike, night, rain, rural roads, or any road with known hazards. No crash reduction has been measured. [Full results](docs/RESULTS.md)

## 7. Demo and pitch

- Idea document and pitch deck: [`submission/`](submission/)
- Demo video: to be added
- [Impact](docs/IMPACT.md) and [pilot plan](docs/PILOT.md)

## 8. Team

**Shambhavi Patil** and **Sanskar Tiwari**, Pune Institute of Computer Technology.

The build photos, the sensor circuit and some KiCad symbols come from an earlier project, [IPDS](https://github.com/SanTiwari07/PotHoleDetection), by Sanskar Tiwari, Swarali Bansod, Eshwari Kognole and Shruti Shinde ([its board on HardLabs](https://www.hardlabs.io/boards/santiwari07--potholedetection)). PathChinh's method, software, firmware and PCB are new. AI coding tools (Claude Code) helped write the code and documents.

Licence: [MIT](LICENSE).
