<p align="center">
  <img src="docs/images/banner.jpg" alt="पथचिह्न, PathChinh. Riders steer around danger. We find where. Yellow rider lines bend around the PathChinh circuit board.">
</p>

<p align="center">
  <b>पथ</b> means path. <b>चिह्न</b> means mark. <b>PathChinh</b> reads the marks riders leave when they steer around danger,<br>
  and tells road engineers where to look <b>before</b> someone is hurt.
</p>

<p align="center">
  <a href="https://path-chinh.vercel.app/"><img src="https://img.shields.io/badge/Live_demo-Open_the_app-0b5d43?style=for-the-badge&logo=vercel&logoColor=white" alt="Open the live demo"></a>
  <a href="https://drive.google.com/file/d/1Q6tqXu3xvljrSMaBh_DOL3H36gjYQQhk/view?usp=sharing"><img src="https://img.shields.io/badge/Demo_video-1_min_55_s-c4302b?style=for-the-badge&logo=googledrive&logoColor=white" alt="Watch the demo video on Google Drive"></a>
  <a href="submission/PathChinh-pitch-deck.pdf"><img src="https://img.shields.io/badge/Pitch_deck-PDF-23282a?style=for-the-badge&logoColor=white" alt="Read the pitch deck"></a>
  <a href="https://wokwi.com/projects/484359004953500673"><img src="https://img.shields.io/badge/Firmware-Run_on_Wokwi-0b5d43?style=for-the-badge&logo=arduino&logoColor=white" alt="Run the firmware on Wokwi"></a>
</p>

<p align="center">
  <a href="https://github.com/SanTiwari07/PathChinh/actions/workflows/checks.yml"><img src="https://github.com/SanTiwari07/PathChinh/actions/workflows/checks.yml/badge.svg" alt="Software checks"></a>
  <a href="https://github.com/SanTiwari07/PathChinh/actions/workflows/pcb.yml"><img src="https://github.com/SanTiwari07/PathChinh/actions/workflows/pcb.yml/badge.svg" alt="Circuit board checks"></a>
  <a href="crates/pathchinh/"><img src="https://img.shields.io/badge/Rust-1.82+-23282a?logo=rust&logoColor=white" alt="Rust 1.82 or newer"></a>
  <a href="web/"><img src="https://img.shields.io/badge/React-19-23282a?logo=react&logoColor=ffc629" alt="React 19"></a>
  <a href="web/"><img src="https://img.shields.io/badge/Node.js-20+-23282a?logo=nodedotjs&logoColor=ffc629" alt="Node.js 20 or newer"></a>
  <a href="hardware/rider-node/"><img src="https://img.shields.io/badge/ESP32-rider_node-23282a?logo=espressif&logoColor=ffc629" alt="ESP32 rider node"></a>
  <a href="hardware/rider-node/pcb/"><img src="https://img.shields.io/badge/KiCad-10-23282a?logo=kicad&logoColor=ffc629" alt="KiCad 10"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/Licence-MIT-0b5d43" alt="MIT licence"></a>
</p>

<p align="center"><a href="#हिन्दी-में-पढ़ें">हिन्दी में पढ़ें</a></p>

## Contents

| # | Section | What you will find |
|:---:|---|---|
| **1** | [**Theme and problem**](#1-theme-and-problem) | Our theme, the problem in one sentence, and the numbers behind it |
| **2** | [**Solution overview**](#2-solution-overview) | What PathChinh does, who uses it, and what is new |
| **3** | [**How it works**](#3-how-it-works) | Approach, architecture, components and circuit |
| **4** | [**Setup and run**](#4-setup-and-run) | Five ways to try it, from one minute to building the hardware |
| **5** | [**Data or components**](#5-data-or-components) | Datasets with licences, and the parts list with cost |
| **6** | [**Results**](#6-results) | Tests, conditions, numbers, and where it fails |
| **7** | [**Demo and pitch links**](#7-demo-and-pitch-links) | Video, live demo, deck and idea document |
| **8** | [**Team**](#8-team) | Who built what |

<br>

## Repository layout

| Folder | Contents |
|---|---|
| [`demo/`](demo) | The app in one file, 24 sample rides, and a starter for the engineer page |
| [`crates/`](crates) | Analysis tool and hub, in Rust |
| [`web/`](web) | Review page and engineer page, in React |
| [`hardware/`](hardware/rider-node) | Rider node: firmware, circuit, PCB files, parts list, simulation and photos |
| [`tests/`](tests) | Browser and system tests, and the Python version used as the answer key |
| [`results/`](results) | Output of every test on real traffic, and the predictions we wrote first |
| [`docs/`](docs) | Method, results, impact, pilot plan, architecture and sources |
| [`submission/`](submission) | Idea document and pitch deck |

<br>

<img src="docs/images/sections/1.svg" alt="Section 1 of 8" width="100%">

## 1. Theme and problem

**Theme 02: Protecting Two-Wheeler Riders and Pedestrians**<br>
Road Safety Innovation Challenge and Hackathon 2027

> [!IMPORTANT]
> **The problem:** a dangerous spot on an Indian road is officially listed only after people have been badly hurt there, even though riders steer around it every day and nobody records that.

<img src="web/images/bengaluru-pothole.webp" alt="A broken road with a large pothole in Munnekollala, Bengaluru" width="100%">

*Munnekollala, Bengaluru, 2021. Photo: [Gangaasoonu](https://commons.wikimedia.org/wiki/File:Roads_deformed_T_munnekollala_Bengaluru.jpg), [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), cropped.*

### The numbers

| **46.2%** | **9,438** | **+53%** | **10 deaths** |
|:---:|:---:|:---:|:---:|
| of people killed on Indian roads in 2024 were on two-wheelers | people killed by potholes, 2020 to 2024 | rise in yearly pothole deaths, from 1,555 in 2020 to 2,385 in 2024 | or 5 serious crashes in 3 years, before a place counts as an official black spot |

Where each number comes from: [docs/SOURCES.md](docs/SOURCES.md).

### Why today's methods miss it

| Method | Why it is not enough |
|---|---|
| Official black spot list | Needs crashes first. It looks back, not ahead |
| Bump sensors in vehicles | Need someone to **hit** the hazard. A rider who dodges it leaves no signal |
| Counting swerves | Flags every busy road, because more riders always means more swerves |

<br>

<img src="docs/images/sections/2.svg" alt="Section 2 of 8" width="100%">

## 2. Solution overview

Pothole detectors wait for a wheel to **hit** something. PathChinh looks for the riders who **avoided** it.

### What it does

1. **Records** each time a rider moves 60 cm or more to the side, from camera tracks or from a small box on the bike.
2. **Compares** each rider with their own riding on the rest of the road.
3. **Asks an engineer to look** when many riders move aside at the same place.
4. **Warns riders with a beep**, only at hazards an engineer has confirmed.
5. **Measures the place again** after the repair, to see if riders now go straight.

![The engineer page: 24 rides arrive, one section stands out, an engineer records a pothole, and the section is confirmed](docs/images/demo-hub.gif)

*The real engineer page, recorded with our 24 simulated sample rides.*

### Who uses it

| Who | How they use it | What they get |
|---|---|---|
| **Road engineers** and city road departments | Open the review page, visit the flagged section, record what they found | A short list of places to check, with numbers behind each one |
| **Two-wheeler riders**, such as delivery riders | Carry the rider node and ride as normal | A beep before a confirmed hazard |
| **Pedestrians** | Nothing to do | Riders who dodge a hazard steer towards the road edge, where people walk. Fixing the hazard removes the dodge. We have not measured this |

### What is new

| | Bump sensor | Counting swerves | **PathChinh** |
|---|:---:|:---:|:---:|
| Needs someone to hit the hazard | Yes | No | **No** |
| Blames a road for being busy | No | Yes | **No** |
| Compares each rider with | Nobody | Nobody | **Themselves** |

A rider who weaves everywhere does not count against a place. Only a change from their own riding does. How this differs from earlier research: [closest earlier work](docs/SOURCES.md#closest-earlier-work).

### Try it yourself: you are the engineer

You can visit one road today. Every yellow line is a rider who moved sideways. **Where do you go?**

![Road A has 100 riders with swerves spread along it. Road B has 20 riders who all swerve at one place](docs/images/quiz.png)

<details>
<summary><b>I would go to Road A</b></summary>
<br>

Most people count swerves, and Road A has more: 33 against 20. But they are spread along the whole road. That is what a busy road looks like. **PathChinh flags nothing here.**

</details>

<details>
<summary><b>I would go to Road B</b></summary>
<br>

**Correct.** All 20 riders held their line until zone 3, then all 20 moved. Something is there. PathChinh flags zone 3 and asks you to look.

![Zone 3 flagged on the review page](docs/images/review-road.png)

</details>

*Both roads are simulated and come with the app. [Open the live demo](https://path-chinh.vercel.app/) and follow any rider yourself.*

<br>

<img src="docs/images/sections/3.svg" alt="Section 3 of 8" width="100%">

## 3. How it works

### 3.1 Approach

![1, a rider moves aside by 60 cm or more. 2, each rider is compared with themselves. 3, an engineer looks. 4, riders hear a beep at confirmed hazards until they are repaired](docs/images/how-it-works.png)

A place is flagged only when **all three** are true:

| Rule | Limit | Why |
|---|---|---|
| Enough riders | 15 or more can be compared there | A few riders prove nothing |
| A clear difference | At least 5 more riders per 100 move aside there than those same riders do elsewhere | Ignores tiny differences |
| Not luck | 5% chance or less, after correcting for the number of sections | Uses a Poisson-binomial test with Bonferroni correction |

Fewer than 15 riders gives **needs more riders**, never "safe". No machine learning is used, so every flag can be explained with these three numbers. Full method: [docs/METHOD.md](docs/METHOD.md).

<details>
<summary><b>Example: why one swerve means nothing</b></summary>
<br>

This real rider in Delhi moved 86 cm with nobody close by. But only 30 of the 1,049 riders compared in that zone moved aside. That is about as often as the same riders did elsewhere on the road, so PathChinh flags nothing.

![Replay of rider 4120 from a real recording in Delhi](docs/images/demo-rider.gif)

*Data: Ali, Rao, Bhaskar and Chatterjee, [DEL_4](https://doi.org/10.5281/zenodo.17948345), CC BY 4.0. We chose a road rectangle, normalised the positions and calculated the shifts.*

</details>

### 3.2 Architecture

```mermaid
flowchart TB
  V["Camera or drone tracks (CSV)"] --> C["pathchinh analyse"]
  N["Rider node on the bike (ESP32)"] -- "ride file over WiFi" --> H["pathchinh serve (hub)"]
  C --> S["Matched-rider test"]
  H --> S
  S --> R["Review page (offline)"]
  S --> E["Engineer page"]
  E -- "confirmed hazards only" --> B["Rider node beeps"]
```

There are two ways in and one test. Camera tracks and rider nodes both answer the same question: did this rider move 60 cm or more in this section?

### 3.3 Software components

| Part | Built with | Where |
|---|---|---|
| Matched-rider test, swerve detector, ride matching, simulator | Rust | [`crates/pathchinh-core`](crates/pathchinh-core) |
| Command line tool and hub server | Rust, axum | [`crates/pathchinh`](crates/pathchinh) |
| Review page and engineer page | React, esbuild | [`web/src`](web/src) |
| Local web server | Node.js, no packages | [`web/server.mjs`](web/server.mjs) |
| Rider node firmware | C++, Arduino core for ESP32 | [`hardware/rider-node/firmware`](hardware/rider-node/firmware/pathchinh_node) |
| First version, kept as the answer key | Python | [`tests/reference/`](tests/reference) |

More detail: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

### 3.4 The rider node and its circuit

<img src="docs/images/prototype.gif" alt="The ESP32, motion sensor and GPS drop into their sockets on the PathChinh board, then the board turns around once" width="100%">

A small box for the bike. The motion sensor gives the turn rate 50 times a second, and GPS gives speed and position once a second. Turn rate added up gives heading. Heading times speed, added up, gives the sideways distance. The node keeps only moves shaped like a side-step, and sends the ride when parked on known WiFi.

| Our circuit board | Our firmware in the simulator |
|:---:|:---:|
| <img src="web/images/pcb.webp" alt="The bare PathChinh board from above" width="420"> | <img src="web/images/wokwi.webp" alt="The PathChinh firmware running on a simulated ESP32 in Wokwi" width="420"> |
| 98 × 62 mm, 2 layers. 0 errors in KiCad's checks | A 1.00 m test move reads as 1.04 m |

| ESP32 pin | Connects to | Purpose |
|---|---|---|
| GPIO21, GPIO22 | MPU6050 SDA, SCL | Motion sensor, with 4.7 kΩ pull-ups |
| GPIO16, GPIO17 | NEO-6M TX, RX | GPS |
| GPIO25 | Buzzer | Warning beep, through a transistor on the board |
| GPIO2 | LED | Alert light |
| GPIO0 | Button | Tap for a bench ride, hold 2 seconds to send the ride |

**Design files:** [schematic (PDF)](hardware/rider-node/pcb/fabrication/PathChinh_RiderNode_schematic.pdf) · [KiCad project](hardware/rider-node/pcb) · [gerbers](hardware/rider-node/pcb/fabrication/PathChinh_RiderNode_gerbers.zip) · [wiring guide](hardware/rider-node/WIRING.md)

<details>
<summary><b>Photos of the hand-wired rig we start from</b></summary>
<br>

| Assembled rig | Hand-wired underside |
|:---:|:---:|
| <img src="hardware/rider-node/photos/assembled-rig.jpg" alt="Two-deck rig with a camera on top and the ESP32, motion sensor, clock and GPS below" width="380"> | <img src="hardware/rider-node/photos/hand-wired-underside.jpg" alt="Underside of the rig with blue hand-soldered wires" width="380"> |

*This rig is from IPDS, our earlier project. The rider node uses the same ESP32, motion sensor and GPS, with the same pins. It does not use the camera.*

</details>

> [!NOTE]
> The board pictures are computer images made from our real KiCad design. **The board has not been manufactured yet**, the new firmware has not run on the real rig, and the node has not been on a moving bike.

### 3.5 Privacy and safety

- The hub keeps yes or no answers for each section, not GPS tracks. A node has a label such as `node-01`, not a person's name.
- Nodes and engineers have different keys. A node can send rides, but it cannot confirm a hazard.
- One rider counts once per road, however many rides they send.
- Simulated and real rides cannot be mixed on one road.
- Data travels over plain HTTP, for a trusted local network. A public pilot needs HTTPS.

<br>

<img src="docs/images/sections/4.svg" alt="Section 4 of 8" width="100%">

## 4. Setup and run

| Option | You need | What you see |
|---|---|---|
| [**A. Open the app**](#a-open-the-app) | A browser | The review page, with real and simulated roads |
| [**B. Run the firmware online**](#b-run-the-firmware-online) | A browser | The rider node measuring a sideways move |
| [**C. Run the full system**](#c-run-the-full-system) | Rust and Node.js | Rides in, a flag, a site visit, a warning out |
| [**D. Use your own tracks**](#d-use-your-own-tracks) | Rust | Your road on the review page |
| [**E. Build the rider node**](#e-build-the-rider-node) | The parts in [section 5](#5-data-or-components) | The hardware |

### A. Open the app

Open **[path-chinh.vercel.app](https://path-chinh.vercel.app/)**. To use it without internet, download [`demo/PathChinh.html`](demo/PathChinh.html) and open it in any modern browser.

### B. Run the firmware online

1. Open the [Wokwi project](https://wokwi.com/projects/484359004953500673) and press play.
2. In the serial box send `b` to start a bench ride, `d` to add one dodge, then `p`.

### C. Run the full system

**1. Install** [Rust](https://rustup.rs) 1.82 or newer and [Node.js](https://nodejs.org) 20 or newer.

**2. Get the code and build it:**

```bash
git clone https://github.com/SanTiwari07/PathChinh.git
cd PathChinh
cargo build --release
```

**3. Start it:**

```bash
cd web
npm start
```

**4. Try it with the 24 sample rides:**

1. Open `http://localhost:3000` for the review page.
2. Open the **Engineer page** link printed in the terminal.
3. Choose **Add ride files** and select everything in [`demo/sample-rides`](demo/sample-rides).
4. One section stands out, 400 to 500 m. Click it and record a visit.
5. The confirmed hazard is now listed for riders at `http://localhost:3000/api/cautions`.

Without Node.js, run `./target/release/pathchinh serve` from the main folder to start the hub alone. On Windows, the submission ZIP also has a ready-made program: double-click `demo/start-engineer-page.bat`.

### D. Use your own tracks

Any tracker that writes ID, vehicle type, x, y and time will do. After building as in option C, run this from the main folder. It uses the real 120-second sample in this repository:

```bash
./target/release/pathchinh analyse tests/reference/data/NDA_1_first120s.csv --bounds -20 120 44 58 --out my-road
./target/release/pathchinh build --run my-road/review.json --out my-road.html
```

Then open `my-road.html`. The four numbers after `--bounds` mark the road in metres: entry, exit, low edge, high edge. This sample has 34 motorcycles and no section is flagged.

### E. Build the rider node

1. **Wire it** by hand with the [wiring guide](hardware/rider-node/WIRING.md), or order the [PCB](hardware/rider-node/pcb/README.md#before-you-order).
2. In the Arduino IDE, install the **esp32** boards package (3.x) and the **TinyGPSPlus** library.
3. Copy `credentials.example.h` to `credentials.h` in the [firmware folder](hardware/rider-node/firmware/pathchinh_node). Fill in your WiFi, the hub address and the node key that the hub prints.
4. Open `pathchinh_node.ino`, choose **ESP32 Dev Module** and upload.
5. Open the Serial Monitor at 115200 baud. The self-test runs at start.

To receive rides over WiFi, start the hub with `./target/release/pathchinh serve --host 0.0.0.0`.

<details>
<summary><b>Run all the checks</b></summary>
<br>

```bash
cargo test                          # Rust, including exact match with the Python version
./target/release/pathchinh bench    # simulated roads with known answers
node tests/note.test.mjs            # inspection notes
node tests/server.mjs               # Node server
python tests/browser.py             # review page in Chrome (needs: pip install playwright)
python tests/hub.py                 # node, hub, engineer, warning, repair
```

GitHub runs all of these on every push. [See the latest runs](https://github.com/SanTiwari07/PathChinh/actions/workflows/checks.yml).

</details>

<br>

<img src="docs/images/sections/5.svg" alt="Section 5 of 8" width="100%">

## 5. Data or components

### 5.1 Datasets

| Data | Size | Licence | Used for |
|---|---|---|---|
| [DEL_4](https://doi.org/10.5281/zenodo.17948345), Delhi | 67 min, 1,184 motorcycles | CC BY 4.0 | Real traffic test |
| [NDA_1](https://doi.org/10.5281/zenodo.19699810), Noida | 41 min, 736 motorcycles | CC BY 4.0 | Real traffic test |
| [NDA_2](https://doi.org/10.5281/zenodo.19699810), Noida | 41 min, 626 motorcycles | CC BY 4.0 | Real traffic test |
| [`demo/sample-rides`](demo/sample-rides) | 24 rides | Ours, simulated | Demo of the hub |
| Practice roads A and B | 100 and 20 riders | Ours, simulated | Demo and tests |

DEL_4, NDA_1 and NDA_2 are by Yawar Ali, K. Ramachandra Rao, Ashish Bhaskar and Niladri Chatterjee. The full recordings are not copied here; download them from the links. This repository holds only a [120-second sample](tests/reference/data) of NDA_1 and [our results](results/README.md).

**Trained models:** none. PathChinh uses statistics, so there is nothing to train or label for a new city.

### 5.2 Components and cost for one rider node

| Component | Job | Qty | Price |
|---|---|:---:|---:|
| ESP32 DevKit, 38 pins | Runs the firmware, sends rides over WiFi | 1 | ₹381 |
| NEO-6M GPS module with antenna | Position and speed | 1 | ₹269 |
| MPU6050 motion sensor (GY-521) | Turn rate and jolts | 1 | ₹235 |
| Buzzer, two 4.7 kΩ resistors, wire, box | Warning beep, wiring and case | 1 set | ₹150, our estimate |
| **Total** | | | **₹1,035** |

Shop prices seen on 25 December 2026. The circuit board and its small parts, delivery and labour are not included. [Price sources](hardware/rider-node/parts.csv) · [full PCB parts list](hardware/rider-node/pcb/fabrication/PathChinh_RiderNode_BOM.csv)

**For a pilot:** 30 nodes cost ₹31,050 in parts. The hub runs on a laptop. The camera route needs no new hardware if a camera already covers the road. [Pilot plan, cost and scale](docs/PILOT.md)

### 5.3 Libraries and credits

| Used in | Libraries |
|---|---|
| Analysis and hub | axum, tokio, clap, serde, csv, sha2 and others in [`Cargo.toml`](crates/pathchinh/Cargo.toml) |
| Pages | React, esbuild |
| Firmware | Arduino core for ESP32, TinyGPSPlus |
| Fonts | Newsreader and DM Sans, Open Font License |

Road photographs are from Wikimedia Commons, [credited here](web/images/README.md).

<br>

<img src="docs/images/sections/6.svg" alt="Section 6 of 8" width="100%">

## 6. Results

| **2,546** | **286 of 300** | **2 of 60** | **640 of 640** |
|:---:|:---:|:---:|:---:|
| real motorcycles tested, no section flagged | planted hazards found when 15% of riders dodge | simulated roads with nothing wrong, still flagged. Plain counting: 60 of 60 | simulated dodges of up to 2 s found by the node |

We keep three kinds of evidence apart: **real** traffic, real traffic with **planted** hazards, and **simulation**. [Full results](docs/RESULTS.md)

### 6.1 Real traffic

**Conditions:** three full public recordings from the Delhi region. We [wrote the settings and predictions down](results/PREREGISTRATION.md) before running them.

| Recording | Motorcycles | Length | Sections flagged |
|---|---:|---:|---:|
| DEL_4 | 1,184 | 67 min | 0 of 5 |
| NDA_1 | 736 | 41 min | 0 of 5 |
| NDA_2 | 626 | 41 min | 0 of 5 |

Heavy mixed traffic alone does not set the test off. But nobody has surveyed these roads for hazards, so we cannot say whether "no signal" was right. We had predicted a flag near the merge in NDA_1, and that prediction was wrong.

![The Delhi recording on the review page: 1,184 riders, no zone flagged](docs/images/review-delhi.png)

*Real traffic in Delhi. 1,184 riders and no zone flagged.*

### 6.2 Planted hazards in real traffic

**Conditions:** we added a 1 m dodge to some of the real riders in one section. 300 runs per row: 3 roads, 5 sections, 20 repeats.

| Riders who dodge | Right section found | Next section also flagged | Any other section flagged |
|---:|---:|---:|---:|
| 5% | 26 of 300 | 8 | 0 |
| 10% | 203 of 300 | 31 | 0 |
| **15%** | **286 of 300** | 64 | 0 |
| 20% | 300 of 300 | 111 | 0 |
| 30% | 300 of 300 | 191 | 0 |

The next section is often flagged too, because riders are still returning to their line.

### 6.3 Simulated roads with known answers

| Test | PathChinh | Plain counting |
|---|---:|---:|
| Roads with nothing wrong, wrongly flagged | **2 of 60** | 60 of 60 |
| Roads with a planted cluster, found | **60 of 60** | not measured |

### 6.4 Rider node

**Conditions:** the firmware's own estimator, run on a PC with simulated bike motion, sensor noise and vibration. No real ride is involved.

| Test | Result |
|---|---|
| 1 m dodges taking 0.8 to 2 s, at 18 to 54 km/h | 640 of 640 found, off by 4 to 12 cm on average |
| 1 m dodges taking 3 s | 136 of 160 found |
| 180 minutes with no dodge: straight, bends, heavy vibration | 0 false swerves |
| 40 pothole hits | 40 logged as jolts, none as swerves |
| 1.00 m test move in the Wokwi ESP32 simulator | Reads as 1.04 m |
| Circuit board in KiCad 10 | 0 errors, 0 warnings |

[All node tests](hardware/rider-node/TESTING.md)

### 6.5 The whole system together

**Conditions:** 24 simulated riders on an 800 m road with one hazard at 440 m. The hub flags only the 400 to 500 m section and places the warning at 433 m. The Rust code also gives the same text output as our first Python version on every test file.

### 6.6 Where it fails

| Case | What happens |
|---|---|
| Every rider hits the hazard, or the whole road is bad | **Missed.** Nobody stands out from their own riding |
| Few riders dodge | **Usually missed.** At 5% of riders, only 26 of 300 were found |
| Slow drifts on camera tracks | **Missed.** 0 of 40 found when a 1 m shift takes 1.5 s or longer |
| Riding below 14 km/h with the node | **Left out.** The node cannot measure swerves that slowly |
| A parked van or a pothole? | **It cannot tell.** That is why a person looks |

> [!WARNING]
> **Not tested yet:** the node on a moving bike, night, rain, hills, rural roads, or any road where the true hazards are known. No reduction in crashes has been measured. "No signal" does not mean "safe".

<details>
<summary><b>More screens</b></summary>
<br>

![Home page with all the roads](docs/images/review-home.png)

![Device page](docs/images/review-device.png)

</details>

<br>

<img src="docs/images/sections/7.svg" alt="Section 7 of 8" width="100%">

## 7. Demo and pitch links

| | Link | What it is |
|---|---|---|
| **Demo video** | [Google Drive](https://drive.google.com/file/d/1Q6tqXu3xvljrSMaBh_DOL3H36gjYQQhk/view?usp=sharing) · [YouTube copy](https://youtu.be/xvmOzI2lL3U) | 1 min 55 s. We hide a hazard in real Delhi traffic. Try to find it before PathChinh does |
| **Pitch deck** | [PDF](submission/PathChinh-pitch-deck.pdf) · [PowerPoint](submission/PathChinh-pitch-deck.pptx) | The idea, evidence, pilot and cost |
| **Idea document** | [PDF](submission/PathChinh-idea-document.pdf) · [slides](submission/PathChinh-idea-submission.pptx) | The written submission, covering all eight points |
| **Live demo** | [path-chinh.vercel.app](https://path-chinh.vercel.app/) | The review page, nothing to install |
| **Firmware demo** | [Wokwi project](https://wokwi.com/projects/484359004953500673) | The rider node on a simulated ESP32 |

**Read more:** [road safety impact](docs/IMPACT.md) · [8-week pilot, cost and scale](docs/PILOT.md) · [sources](docs/SOURCES.md)

<br>

<img src="docs/images/sections/8.svg" alt="Section 8 of 8" width="100%">

## 8. Team

We are two students from **Pune Institute of Computer Technology (PICT), Pune**.

<table>
  <tr>
    <td width="50%" align="center" valign="top">
      <br>
      <img src="https://github.com/Shambhavi500.png?size=240" width="120" height="120" alt="Shambhavi Patil"><br>
      <h3>Shambhavi Patil</h3>
      <b>Software, pitch and scalability</b><br><br>
      <a href="https://github.com/Shambhavi500"><img src="https://img.shields.io/badge/GitHub-Shambhavi500-23282a?logo=github&logoColor=white" alt="Shambhavi Patil on GitHub"></a><br>
      <a href="https://www.linkedin.com/in/shambhavi-patil05/"><img src="https://img.shields.io/badge/LinkedIn-shambhavi--patil05-0a66c2" alt="Shambhavi Patil on LinkedIn"></a><br>
      <a href="https://shambhaviportfolio-three.vercel.app/"><img src="https://img.shields.io/badge/Portfolio-Visit-0b5d43" alt="Shambhavi Patil's portfolio"></a>
      <br><br>
    </td>
    <td width="50%" align="center" valign="top">
      <br>
      <img src="https://github.com/SanTiwari07.png?size=240" width="120" height="120" alt="Sanskar Tiwari"><br>
      <h3>Sanskar Tiwari</h3>
      <b>Electronics and embedded systems</b><br><br>
      <a href="https://github.com/SanTiwari07"><img src="https://img.shields.io/badge/GitHub-SanTiwari07-23282a?logo=github&logoColor=white" alt="Sanskar Tiwari on GitHub"></a><br>
      <a href="https://www.linkedin.com/in/santiwari07"><img src="https://img.shields.io/badge/LinkedIn-santiwari07-0a66c2" alt="Sanskar Tiwari on LinkedIn"></a><br>
      <a href="https://santiwari07.qzz.io"><img src="https://img.shields.io/badge/Portfolio-Visit-0b5d43" alt="Sanskar Tiwari's portfolio"></a>
      <br><br>
    </td>
  </tr>
  <tr>
    <td valign="top">
      <b>Built</b>
      <ul>
        <li><b>Software:</b> <a href="crates">analysis tool and hub</a>, <a href="web">review and engineer pages</a></li>
        <li><b>Method and results:</b> <a href="docs/METHOD.md">method</a>, <a href="docs/RESULTS.md">results</a></li>
        <li><b>Demo and pitch:</b> <a href="https://drive.google.com/file/d/1Q6tqXu3xvljrSMaBh_DOL3H36gjYQQhk/view?usp=sharing">demo video</a>, <a href="submission">pitch deck and idea document</a></li>
        <li><b>Scalability and delivery:</b> <a href="docs/PILOT.md">pilot, cost and scale</a>, <a href="docs/IMPACT.md">impact</a></li>
        <li><b>Documentation:</b> this README and <a href="docs">docs</a></li>
      </ul>
    </td>
    <td valign="top">
      <b>Built</b>
      <ul>
        <li><b>Circuit:</b> <a href="hardware/rider-node/WIRING.md">sensor wiring</a> and <a href="hardware/rider-node/pcb/fabrication/PathChinh_RiderNode_schematic.pdf">schematic</a></li>
        <li><b>Circuit board:</b> <a href="hardware/rider-node/pcb">PCB layout and gerbers</a> in KiCad</li>
        <li><b>Firmware:</b> <a href="hardware/rider-node/firmware/pathchinh_node">ESP32 code and swerve estimator</a></li>
        <li><b>Simulation and tests:</b> <a href="hardware/rider-node/simulation">Wokwi</a> and <a href="hardware/rider-node/TESTING.md">node tests</a></li>
        <li><b>Components:</b> <a href="hardware/rider-node/parts.csv">parts and prices</a></li>
      </ul>
    </td>
  </tr>
</table>

**Earlier work we build on:** the sensor circuit, rig photos and some KiCad symbols come from [IPDS](https://github.com/SanTiwari07/PotHoleDetection) (MIT). The firmware, estimator, hub, method and circuit board layout here are new.

---

## हिन्दी में पढ़ें

**पथचिह्न**: पथ यानी रास्ता, चिह्न यानी निशान।

दोपहिया सवार हर दिन ख़तरों से बचकर निकलते हैं, पर यह बात कहीं दर्ज नहीं होती। पथचिह्न इसे दर्ज करता है।

1. यह देखता है कि सवार कहाँ 60 सेमी या उससे ज़्यादा बगल में हटते हैं।
2. हर सवार की तुलना उसकी अपनी सवारी से होती है। इसलिए सिर्फ़ भीड़ होने से कोई सड़क ख़तरनाक नहीं मानी जाती।
3. जहाँ कई सवार एक ही जगह हटते हैं, वहाँ इंजीनियर जाकर देखता है।
4. इंजीनियर ख़तरे की पुष्टि करे, तभी सवारों को बीप से चेतावनी मिलती है।

**अभी बाक़ी है:** सर्किट बोर्ड अभी बना नहीं है और चलती बाइक पर परीक्षण नहीं हुआ है। दुर्घटनाएँ कम होने का प्रमाण अभी हमारे पास नहीं है।

---

Licence: [MIT](LICENSE).
