# Results

**Demo video:** [watch on Google Drive](https://drive.google.com/file/d/1Q6tqXu3xvljrSMaBh_DOL3H36gjYQQhk/view?usp=sharing), 1 min 55 s.

Everything here runs from this repository. Three kinds of evidence, kept apart: real traffic, real traffic with planted hazards, and simulation.

## 1. Real Indian traffic: nothing flagged

We wrote the settings down [before running](../results/PREREGISTRATION.md) three full public recordings from the Delhi region.

| Recording | Motorcycles in view | Length | Sections flagged |
|---|---:|---:|---:|
| DEL_4 | 1,184 | 67 min | 0 of 5 |
| NDA_1 | 736 | 41 min | 0 of 5 |
| NDA_2 | 626 | 41 min | 0 of 5 |

The result is the same at 45 and 75 cm. The closest was NDA_2 section 2: 5.1 riders per 100 shifted against 2.6 elsewhere. That is unlikely to be luck (adjusted p = 0.024) but below our 5-point minimum, so it is not flagged.

We expected NDA_1 to be flagged near its merge. It was not. No hazard survey exists for these roads, so we cannot say whether "no signal" was right. It does show that heavy mixed traffic alone does not set the test off.

## 2. Hazards planted in the real tracks

We added a 1 m dodge to a random share of the real riders in one section. 300 runs per row: 3 roads, 5 sections, 20 repeats.

| Riders who dodge | Hazard section flagged | Next section also flagged | Any other section flagged |
|---:|---:|---:|---:|
| 5% | 26 of 300 | 8 | 0 |
| 10% | 203 of 300 | 31 | 0 |
| 15% | 286 of 300 | 64 | 0 |
| 20% | 300 of 300 | 111 | 0 |
| 30% | 300 of 300 | 191 | 0 |

The next section is often flagged too because riders are still returning to their line. The traffic is real; the dodges are ours.

## 3. Simulated roads with known answers

`pathchinh bench`:

| Test | Result |
|---|---|
| Planted cluster found | 60 of 60 |
| Roads with no cluster, wrongly flagged | 2 of 60 |
| The same empty roads under a plain "count the swerves" rule | 60 of 60 wrongly flagged |

## 4. Rider node

The estimator found 640 of 640 simulated 1 m dodges that took up to 2 seconds, with no false swerves in 180 simulated minutes. Details in [TESTING.md](../hardware/rider-node/TESTING.md).

End to end: 24 simulated riders, one hazard at 440 m on an 800 m road. The hub flags only the 400–500 m section and places the warning at 433 m.

## Where it fails

- **Slow drifts.** On camera tracks the detector misses 1 m shifts that take 1.5 s or longer (0 of 40). We built one that sees them, but it raised false flags on real tracks, so it stays out of the product.
- **Rare dodges.** If only 1 rider in 20 avoids a hazard, we usually miss it.
- **Hazards everyone hits,** and roads that are bad from end to end.
- **It cannot name the cause.** A parked van and a pothole look the same. That is why a person looks.
- **Not tested:** the node on a real bike, night, rain, hills, rural roads, or any road where the true hazards are known.
