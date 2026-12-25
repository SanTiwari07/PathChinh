# Rider node

**Demo video:** [watch on Google Drive](https://drive.google.com/file/d/1Q6tqXu3xvljrSMaBh_DOL3H36gjYQQhk/view?usp=sharing), 1 min 55 s.

A small box for the bike. It notices when the rider moves sideways by 60 cm or more, notes where, and sends the ride to the hub when parked. If an engineer has confirmed a hazard ahead, it beeps.

![The PathChinh node with its ESP32, motion sensor and GPS plugged in](pcb/fabrication/board_assembled.png)

*A computer picture made in Blender from our KiCad board. The board has not been made yet.*

## Status

| | State |
|---|---|
| Swerve estimator | Tested on a PC with simulated bike motion. [Results](TESTING.md) |
| Firmware | Compiles for the ESP32 with no warnings (Arduino core 3.3.12). Runs in the Wokwi simulator. [Log](simulation/wokwi-run.txt) |
| Circuit | Same sensors, pins and addresses as the IPDS rig in the photos |
| PCB | [New board for PathChinh](pcb/README.md), gerbers included. 0 errors and 0 warnings in KiCad. **Not manufactured yet.** The photos show a hand-wired rig |
| New firmware on the real rig | **Not done yet** |
| Test on a moving bike | **Not done yet** |

## How it works

1. The motion sensor gives the turn rate 50 times a second. GPS gives speed and position once a second.
2. Turn rate added up is heading. Heading times speed, added up, is sideways distance.
3. A side-step has a clear shape: turn out, turn back, carry on in the same direction. The node keeps only moves with that shape.
4. A hard vertical knock is logged separately as a jolt. That is a rider who hit the hazard instead of avoiding it.
5. After 30 seconds parked on known WiFi, the ride goes to the hub and the list of confirmed hazards comes back.

One swerve means nothing: riders weave for many reasons. The hub compares at least 15 riders with their own behaviour on the rest of the road before it asks anyone to look.

![The rig from our earlier project](photos/assembled-rig.jpg)

*The assembled rig from our earlier project, IPDS. The rider node uses the ESP32, MPU6050 and GPS from its lower deck. It does not use the camera.*

## Folders

| Folder | Contents |
|---|---|
| [`firmware/`](firmware/pathchinh_node) | Arduino sketch and `swerve.h`, the estimator |
| [`host-tests/`](host-tests) | Tests that run the same `swerve.h` on a PC, and the sample ride generator |
| [`simulation/`](simulation) | Files for Wokwi |
| [`pcb/`](pcb) | The PathChinh board: KiCad project, gerbers, schematic PDF, parts list |
| [`photos/`](photos) | The IPDS build |
| [`parts.csv`](parts.csv) | Parts and prices, about ₹1,035 per bike |
| [`WIRING.md`](WIRING.md) | Pin by pin |

## Flash it

1. In the Arduino IDE install the **esp32** boards package (3.x) and the **TinyGPSPlus** library.
2. Copy `credentials.example.h` to `credentials.h`. Fill in your WiFi, the hub address and the node key the hub prints.
3. Open `firmware/pathchinh_node/pathchinh_node.ino`, choose **ESP32 Dev Module** and upload.
4. Open the Serial Monitor at 115200 baud. The self-test runs at start and again when you send `t`.

Join the hotspot `PathChinh-node-01` and open http://192.168.4.1 for the live page.

### Bench ride, no bike needed

Press **BOOT** (or SW1 on the PCB) or send `b`. The node pretends to ride at 8 m/s along the simulated demo road. Keep the board still for 3 seconds, then turn it about 8 degrees to the left and back within a second or so. The page shows the sideways distance. Send `d` to add one invented dodge instead. Every bench ride is marked simulated, and the hub never mixes it with real rides.

### Wokwi

1. Open the [PathChinh Wokwi project](https://wokwi.com/projects/484359004953500673).
2. Start it. In the serial box send `b`, then `d`, then `p`.

The project holds the files in [`simulation/`](simulation). After a firmware change, run `make_sketch.py` and paste the new `sketch.ino` in.

The simulation has no GPS part; the bench ride supplies the position.

## Limits

- It cannot see swerves below 4 m/s (14 km/h), and stays silent while the road bends. Sections ridden slowly are left out.
- The box must sit flat, with the sensor facing up.
- GPS is good to a few metres, which suits 100 m sections. It does not place the hazard exactly.
- Data travels to the hub over plain HTTP. Use it on a trusted network. A public pilot needs HTTPS.

## Credit

The sensor circuit, the photos and some KiCad symbols come from [IPDS](https://github.com/SanTiwari07/PotHoleDetection) (MIT, see [LICENSE-IPDS](LICENSE-IPDS)) by Sanskar Tiwari, Swarali Bansod, Eshwari Kognole and Shruti Shinde. IPDS looked for potholes with a camera. Its own board is [on HardLabs](https://www.hardlabs.io/boards/santiwari07--potholedetection). The firmware, estimator, hub, method and PCB here are new. Libraries: TinyGPSPlus by Mikal Hart; Arduino core for ESP32 by Espressif.
