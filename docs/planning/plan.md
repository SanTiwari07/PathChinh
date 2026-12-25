# Plan

**Deadline:** 26 December 2026, 11:59 pm IST. Internal target: 6 pm IST.

**Theme 02:** Protecting Two-Wheeler Riders and Pedestrians.

## The idea in three lines

1. A rider who dodges a hazard never triggers an impact sensor. The *swerve* is the clue.
2. Busy roads have more swerves simply because they have more riders, so raw counts mislead.
3. PathChinh compares each rider with **their own** behaviour on the rest of the road. A section is
   flagged only when riders who ride straight elsewhere keep moving sideways there.

## Two sensors, one statistic

| Input | Measures | Covers |
|---|---|---|
| Fixed camera or drone trajectories | Lateral position, metres | One site, every rider |
| Rider node (ESP32 + MPU6050 + NEO-6M) | Yaw rate × speed, integrated to metres | Every road that rider uses |

Both use the same 60 cm rule and the same matched-rider screen.

## Work packages

| # | Package | Output |
|---|---|---|
| A | Freeze the Python reference | `tests/reference/` |
| B | Rust core with exact parity | `crates/pathchinh-core` |
| C | Rust CLI and hub server | `crates/pathchinh` |
| D | Review interface (PC-01 to PC-04) | `web/`, `demo/PathChinh.html` |
| E | Full NDA_1, NDA_2 and DEL_4 runs | `results/` |
| F | Rider node: firmware, simulation, PCB, tests | `hardware/rider-node` |
| G | README, docs, idea, deck, video script | `docs/`, `submission/` |

## Cut order if time runs out

Hub dashboard polish, then the slow-shift detector, then the caution buzzer. Never cut the offline
HTML, the parity tests or the limits section.
