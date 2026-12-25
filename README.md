<p align="center">
  <img src="docs/images/banner.jpg" alt="पथचिह्न, PathChinh. Riders steer around danger. We find where. Yellow rider lines bend around the PathChinh circuit board.">
</p>

<p align="center">
  <b>पथ</b> means path. <b>चिह्न</b> means mark. <b>PathChinh</b> reads the marks riders leave when they steer around danger.
</p>

<p align="center">
  <a href="https://github.com/SanTiwari07/PathChinh/actions/workflows/checks.yml"><img src="https://github.com/SanTiwari07/PathChinh/actions/workflows/checks.yml/badge.svg" alt="Software checks"></a>
  <a href="https://github.com/SanTiwari07/PathChinh/actions/workflows/pcb.yml"><img src="https://github.com/SanTiwari07/PathChinh/actions/workflows/pcb.yml/badge.svg" alt="Circuit board checks"></a>
  <a href="https://path-chinh.vercel.app/"><img src="https://img.shields.io/badge/Live_demo-Open_the_app-0b5d43?logo=vercel&logoColor=white" alt="Open the live demo"></a>
  <a href="https://youtu.be/xvmOzI2lL3U"><img src="https://img.shields.io/badge/Demo_video-1_min_55_s-c4302b?logo=youtube&logoColor=white" alt="Watch the demo video on YouTube"></a>
  <a href="https://wokwi.com/projects/484359004953500673"><img src="https://img.shields.io/badge/Firmware-Run_on_Wokwi-0b5d43?logo=arduino&logoColor=white" alt="Run the firmware on Wokwi"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/Licence-MIT-0b5d43" alt="MIT licence"></a>
</p>

<p align="center">
  <a href="crates/pathchinh/"><img src="https://img.shields.io/badge/Rust-1.82+-23282a?logo=rust&logoColor=white" alt="Rust 1.82 or newer"></a>
  <a href="web/"><img src="https://img.shields.io/badge/React-19-23282a?logo=react&logoColor=ffc629" alt="React 19"></a>
  <a href="web/"><img src="https://img.shields.io/badge/Node.js-20+-23282a?logo=nodedotjs&logoColor=ffc629" alt="Node.js 20 or newer"></a>
  <a href="hardware/rider-node/"><img src="https://img.shields.io/badge/ESP32-rider_node-23282a?logo=espressif&logoColor=ffc629" alt="ESP32 rider node"></a>
  <a href="hardware/rider-node/pcb/"><img src="https://img.shields.io/badge/KiCad-10-23282a?logo=kicad&logoColor=ffc629" alt="KiCad 10"></a>
  <a href="https://www.hardlabs.io/boards/santiwari07--potholedetection"><img src="https://img.shields.io/badge/HardLabs-our_earlier_board-0b5d43" alt="Our earlier board, IPDS, on HardLabs"></a>
</p>

<p align="center">
  <a href="#you-are-the-engineer">Play</a> ·
  <a href="#watch-it-work">Watch</a> ·
  <a href="#meet-the-rider-node">Hardware</a> ·
  <a href="#4-setup-and-run">Run it</a> ·
  <a href="#6-results-and-where-it-fails">Results</a> ·
  <a href="#हिन्दी-में-पढ़ें">हिन्दी</a>
</p>

## You are the engineer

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

*Both roads are simulated and come with the app. **[Open the live demo](https://path-chinh.vercel.app/)** and follow any rider yourself. To use it without internet, download [`PathChinh.html`](PathChinh.html).*

## Watch it work

**[▶ Watch the demo video](https://youtu.be/xvmOzI2lL3U)** (1 min 55 s). We hide a hazard in real Delhi traffic. See if you can find it before PathChinh does.

![The engineer page: 24 rides arrive, one section stands out, an engineer records a pothole, and the section is confirmed](docs/images/demo-hub.gif)

*The real engineer page, recorded with our 24 simulated sample rides.*

## Meet the rider node

<img src="docs/images/prototype.gif" alt="The ESP32, motion sensor and GPS drop into their sockets on the PathChinh board, then the board turns around once" width="100%">

A small board for the bike. It feels a sideways move of 60 cm or more, notes where it happened, and sends the ride when parked. If an engineer has confirmed a hazard ahead, it beeps.

| Our circuit board | Our firmware in the simulator |
|:---:|:---:|
| <img src="web/images/pcb.webp" alt="The bare PathChinh board from above" width="420"> | <img src="web/images/wokwi.webp" alt="The PathChinh firmware running on a simulated ESP32 in Wokwi" width="420"> |
| 98 × 62 mm. Passes KiCad's checks with 0 errors. [Files](hardware/rider-node/pcb/README.md) | A 1.00 m test move reads as 1.04 m. [Run it on Wokwi](https://wokwi.com/projects/484359004953500673) |

> [!NOTE]
> The board pictures are computer images made from our real KiCad design. **The board has not been manufactured yet**, and the node has not been on a moving bike.

---

## 1. Theme and problem

**Theme 02: Protecting Two-Wheeler Riders and Pedestrians.** Road Safety Innovation Challenge and Hackathon 2027.

<img src="web/images/bengaluru-pothole.webp" alt="A broken road with a large pothole in Munnekollala, Bengaluru" width="100%">

*Munnekollala, Bengaluru, 2021. Photo: [Gangaasoonu](https://commons.wikimedia.org/wiki/File:Roads_deformed_T_munnekollala_Bengaluru.jpg), [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), cropped.*

| **46.2%** | **9,438** | **10 deaths** |
|:---:|:---:|:---:|
| of people killed on Indian roads in 2024 were on two-wheelers | people killed by potholes, 2020 to 2024 | or 5 serious crashes in 3 years, before a place counts as an official black spot |

People have to be hurt before the place is listed. Yet riders steer around it every day, and nobody writes that down. [Sources](docs/SOURCES.md)

## 2. Solution overview

Pothole detectors wait for a wheel to **hit** something. PathChinh looks for the riders who **avoided** it.

| | Bump sensor | Counting swerves | **PathChinh** |
|---|---|---|---|
| Needs someone to hit the hazard | Yes | No | **No** |
| Blames a road for being busy | No | Yes | **No** |
| Compares each rider with | Nobody | Nobody | **Themselves** |

- **Novel part:** a rider who weaves everywhere does not count against a place. Only a change from their own riding does.
- **Two ways in:** tracks from a camera or drone, or the small box on the bike.
- **A person decides.** PathChinh asks for a visit. Only a hazard an engineer has confirmed reaches riders.

## 3. How it works

![1, a rider moves aside by 60 cm or more. 2, each rider is compared with themselves. 3, an engineer looks. 4, riders hear a beep at confirmed hazards until they are repaired](docs/images/how-it-works.png)

A place is flagged only when **all three** are true:

- 15 or more riders can be compared there
- at least 5 more riders per 100 move aside there than those same riders do elsewhere
- the chance of that being luck is 5% or less, after correcting for the number of sections

One swerve means nothing. This real rider in Delhi moved 86 cm with nobody close by, but only 30 of the 1,049 riders compared in that zone moved aside. That is about as often as the same riders did elsewhere on the road, so PathChinh flags nothing.

![Replay of rider 4120 from a real recording in Delhi](docs/images/demo-rider.gif)

*Data: Ali, Rao, Bhaskar and Chatterjee, [DEL_4](https://doi.org/10.5281/zenodo.17948345), CC BY 4.0. We chose a road rectangle, normalised the positions and calculated the shifts.*

After a repair, the same section is measured again, to see if riders now ride straight. More: [method](docs/METHOD.md), [architecture](docs/ARCHITECTURE.md).

## 4. Setup and run

| You have | Do this |
|---|---|
| **1 minute** | Open the [live demo](https://path-chinh.vercel.app/), or download [`PathChinh.html`](PathChinh.html) and open it in any modern browser |
| **2 minutes** | Press play on the [Wokwi project](https://wokwi.com/projects/484359004953500673) and see the firmware run |
| **5 minutes** | Run everything together, below |

**Everything together, with 24 sample rides.** Install [Rust](https://rustup.rs) and [Node.js](https://nodejs.org) 20 or newer, then:

```bash
cargo build --release
cd web
npm start
```

Open `http://localhost:3000` for the review page. For the engineer page, open the link it prints, choose **Add ride files** and select everything in `examples/rides`. One section stands out. Click it and record a visit. `/api/cautions` at the same address now lists it for riders.

The submission ZIP includes a ready-made Windows program, so Rust is not needed there. Without Node, `./target/release/pathchinh serve` runs the hub alone.

<details>
<summary><b>Use your own camera tracks</b></summary>
<br>

```bash
./target/release/pathchinh analyse tracks.csv --bounds ENTRY EXIT LOW HIGH --out my-road
./target/release/pathchinh build --run my-road/review.json --out my-road.html
```

</details>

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

</details>

<details>
<summary><b>Build the node, or change the pages</b></summary>
<br>

- Rider node: [flashing steps](hardware/rider-node/README.md#flash-it) and [wiring](hardware/rider-node/WIRING.md)
- Pages: a React app in [`web/`](web/README.md)

</details>

## 5. Data and parts

| Data | Licence | Used for |
|---|---|---|
| Ali, Rao, Bhaskar and Chatterjee, vehicle trajectories from Noida and Delhi: [NDA_1, NDA_2](https://doi.org/10.5281/zenodo.19699810), [DEL_4](https://doi.org/10.5281/zenodo.17948345) | CC BY 4.0 | Real traffic. Raw files are not copied here |
| `examples/rides`, practice roads | Ours, simulated | Demo and tests |

| Parts for one node | Price |
|---|---:|
| ESP32 | ₹381 |
| NEO-6M GPS | ₹269 |
| MPU6050 motion sensor | ₹235 |
| Buzzer, resistors, wire, box, our estimate | ₹150 |
| **Total** | **₹1,035** |

Without the circuit board, delivery or labour. [Price sources](hardware/rider-node/parts.csv)

**Built with:** Rust (axum, tokio, clap, serde, csv, sha2 and others in [`Cargo.toml`](crates/pathchinh/Cargo.toml)), the Arduino core for ESP32, and TinyGPSPlus. The pages are built with React and esbuild, and served by Node.js. Fonts are Newsreader and DM Sans, under the Open Font License. Road photographs are from Wikimedia Commons, [credited here](web/images/README.md); the hardware pictures are our own computer renders. No machine learning model is used.

## 6. Results, and where it fails

| Test | Result |
|---|---|
| Real traffic: 2,546 motorcycles, 3 recordings | No section flagged. No hazard labels exist to check this against |
| 1 m dodges planted in those real tracks, 15% of riders | Right section found in 286 of 300 runs. Never flagged anywhere but that section or the next one |
| Same, only 5% of riders | 26 of 300. Rare dodges are missed |
| Roads with nothing wrong, simulated | 2 of 60 wrongly flagged. Plain counting: 60 of 60 |
| Node estimator, simulated dodges up to 2 s | 640 of 640 found, usually within 12 cm |
| Rust against the Python version | Same text output on every fixture |

![The Delhi recording on the review page: 1,184 riders, no zone flagged](docs/images/review-delhi.png)

*Real traffic in Delhi. 1,184 riders and no zone flagged.*

<details>
<summary><b>More screens</b></summary>
<br>

![Home page with all the roads](docs/images/review-home.png)

![Device page](docs/images/review-device.png)

</details>

> [!IMPORTANT]
> **It misses** hazards that every rider hits, that few riders dodge, or that riders drift past slowly, and roads that are bad from end to end.
> **It cannot tell** a pothole from a parked van.
> **Not tested yet:** the node on a moving bike, night, rain, rural roads, or any road with known hazards. No crash reduction has been measured.

[Full results](docs/RESULTS.md)

## 7. Demo and pitch

- Idea document and pitch deck: [`submission/`](submission/)
- Live demo of the review page: [path-chinh.vercel.app](https://path-chinh.vercel.app/)
- Demo video, 1 min 55 s: [youtu.be/xvmOzI2lL3U](https://youtu.be/xvmOzI2lL3U)
- [Impact](docs/IMPACT.md) and [pilot plan](docs/PILOT.md)

## 8. Team

**Shambhavi Patil** and **Sanskar Tiwari**, Pune Institute of Computer Technology.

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
