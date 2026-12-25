# Tests

## On a PC

The tests compile the firmware's own `swerve.h` and feed it simulated bike motion with sensor noise, vibration, sensor offset, natural wander and GPS speed error. The simulated dodge deliberately has a different shape from the one the estimator fits. **No real ride is involved.**

```bash
cd hardware/rider-node/host-tests
g++ -std=c++17 -O2 -D_USE_MATH_DEFINES -o test_swerve test_swerve.cpp && ./test_swerve
```

Results from random rides not used while tuning (`./test_swerve 40000`, saved in [results.txt](host-tests/results.txt)):

| Simulated case | Result |
|---|---|
| 1 m dodge, 0.8 to 2.0 s across, 18 to 54 km/h | 640 of 640 found, distance off by 4 to 12 cm on average |
| 1 m dodge taking 3 s | 136 of 160 found |
| Less tidy dodges (uneven, or straight back with no pause) | 120 of 120 found |
| 60 minutes riding straight | 0 false swerves |
| 60 minutes on a steady bend | 0 false swerves |
| 60 minutes with four times the vibration | 0 false swerves |
| 40 street corners | 0 false swerves |
| 40 small dodges of 0.3 m | 1 counted by mistake |
| 40 pothole hits | 40 logged as jolts, none as swerves |

## In the Wokwi ESP32 simulator

[Log](simulation/wokwi-run.txt), 25 Dec 2026. The sensor is found, a 1.00 m test move reads as 1.04 m, storage works, and no readings are missed. A bench ride with one invented dodge gives a ride file with the swerve in it.

![Wokwi run](simulation/wokwi-run.png)

The simulator found two faults that the PC tests could not:

- One estimator step took 31 ms, but has only 20 ms. Working out the curve shapes once brought it to 5 to 9 ms.
- Doing decimal maths in two tasks at once sometimes gave corrupt values. All of it now runs in one task. We do not know whether a real board would have shown this.

## On the real rig: to do

| Step | Pass if | Result |
|---|---|---|
| Flash, open Serial Monitor | Self-test shows motion sensor, storage and estimator ok | |
| Leave it by a window for 5 minutes | GPS shows 4 or more satellites | |
| Bench ride, board still for a minute | No swerves logged | |
| Bench ride, turn left 8 degrees and back, 10 times | At least 8 logged, all to the left | |
| Tap the box hard on the table while riding | A jolt is logged | |
| Set the hub address, hold BOOT 2 s | The ride appears on the hub page | |

**Before any road test:** closed ground, helmet, one person riding and another watching. The rider never looks at the box or dodges on purpose near traffic.
