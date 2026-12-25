# Demo video, 1 min 55 s

The idea: we hide a hazard in real traffic, ask the viewer to find it, then let PathChinh find it.

| Time | On screen | From this repository |
|---|---|---|
| 0:00–0:10 | Real Delhi traffic from a drone. 1,184 riders. "We hid a danger here. Where?" | `pathchinh analyse … --hide 1` |
| 0:10–0:22 | Two-wheeler deaths, 2,385 pothole deaths, the five-crash black spot rule | `docs/SOURCES.md` |
| 0:22–0:38 | Why counting swerves fails. Riders are compared with themselves | `docs/METHOD.md`, real tracks |
| 0:38–1:01 | The review page flags zone 2. `answer.txt` says zone 2. Then 286 of 300, and the weak 26 of 300 | `demo/PathChinh.html` |
| 1:01–1:17 | The board and its price. The Wokwi simulation reads a 1.00 m move as 1.04 m | `hardware/rider-node/` |
| 1:17–1:34 | 24 simulated rides, a site visit, a rider warning, a repair | `pathchinh serve` |
| 1:34–1:55 | The pilot, a scenario, what is not tested, and the answer | `docs/PILOT.md`, `docs/IMPACT.md`, `docs/RESULTS.md` |

## Say these plainly

- The hidden dodges and the 24 rides are simulated. The film labels both.
- The board is a computer picture. It has not been made.
- The box has not been tested on a moving bike, at night, in rain or on rural roads.

## Before submitting

- [ ] Both of you watch it with sound. Check every number against `docs/RESULTS.md`.
- [x] Upload it to [Google Drive](https://drive.google.com/file/d/1Q6tqXu3xvljrSMaBh_DOL3H36gjYQQhk/view?usp=sharing) and set it to "Anyone with the link can view".
- [x] Add the link to `README.md`, section 7.
