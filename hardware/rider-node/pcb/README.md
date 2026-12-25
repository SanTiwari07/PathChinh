# PathChinh rider node: PCB, rev A

**Demo video:** [watch on Google Drive](https://drive.google.com/file/d/1Q6tqXu3xvljrSMaBh_DOL3H36gjYQQhk/view?usp=sharing), 1 min 55 s.

One board for the whole node. The ESP32, motion sensor and GPS plug into sockets. The buzzer, light and button are on the board.

![The board with its modules plugged in](fabrication/board_assembled.png)

*A computer picture, made in Blender from the KiCad file by [`render_assembled.py`](tools/render_assembled.py).*

| | |
|---|---|
| **State** | **Designed and checked in KiCad. Not manufactured or tested yet** |
| Size | 98 × 62 mm, 2 layers, 1.6 mm, four M3 holes |
| Tracks | 0.3 mm or wider, 0.8 mm for 5 V |
| Made with | KiCad 10 |
| Order it | [Gerbers and drill files](fabrication/PathChinh_RiderNode_gerbers.zip) |
| Read it | [Schematic PDF](fabrication/PathChinh_RiderNode_schematic.pdf), [parts list](fabrication/PathChinh_RiderNode_BOM.csv) |

![Top view](fabrication/board_top.png)

## Checks

| KiCad 10.0.9 check | Result |
|---|---|
| Electrical rules (ERC) | 0 errors, 0 warnings |
| Layout rules (DRC) | 0 errors, 0 warnings |
| Unconnected pads | 0 |
| Schematic against board | 0 differences |

GitHub runs the same checks each time a board file changes: [`pcb` workflow](https://github.com/SanTiwari07/PathChinh/actions/workflows/pcb.yml). To run them yourself: `sh tools/check.sh`.

These checks find wiring and spacing mistakes. They do not prove the board works. That needs a real one.

## Connections

These are the pins the [firmware](../firmware/pathchinh_node/pathchinh_node.ino) uses.

| ESP32 pin | Goes to |
|---|---|
| GPIO21, GPIO22 | Motion sensor SDA, SCL, with 4.7 kΩ pull-ups R1 and R2 |
| GPIO16, GPIO17 | GPS TX, GPS RX |
| GPIO25 | Buzzer, through transistor Q1 |
| GPIO2 | Alert light D3 |
| GPIO0 | Button SW1. Tap for a bench ride, hold for 2 seconds to send the ride |
| 3V3 | Both modules, and AD0 on the motion sensor, so its address is 0x69 |
| 5V | J1 through diode D1 |

## Why it is drawn this way

- **Q1 drives the buzzer.** A 5 V buzzer is louder, and it can draw more than an ESP32 pin should supply. R4 keeps it quiet while the ESP32 starts.
- **No copper under the ESP32 antenna**, on either side. Copper there weakens WiFi.
- **Ground fills both sides** and the two are joined all over.
- **It is under 100 mm**, a common limit for the cheapest PCB offers.

## Before you order

1. **Measure your ESP32.** The two pin rows must be 25.4 mm apart. Some boards are 22.86 mm and will not fit.
2. **Compare the pin names** printed on your sensor and GPS with the names on the board. Some sellers use another order.
3. Print the board at full size and lay your parts on it.
4. Solder C1 and C3 before the U2 and U3 sockets. They sit under the modules.
5. Use J1 **or** the USB port for power, not both.

Any PCB maker's default settings will do: 2 layers, 1.6 mm, 1 oz copper. You also need two 1×19 sockets, one 1×8 and one 1×4, all 2.54 mm.

## Change it

Open `PathChinh_RiderNode.kicad_pro` in KiCad 10.

The files were drawn by three short scripts in [`tools/`](tools): the schematic, the placement and the track router. `sh tools/build.sh` redraws the board, checks it and exports everything again. It overwrites changes made by hand in KiCad.

## Credit

The ESP32 socket and the module symbols come from our earlier [IPDS board](https://www.hardlabs.io/boards/santiwari07--potholedetection) (MIT, see [LICENSE-IPDS](../LICENSE-IPDS)). The schematic, layout and tracks are new. IPDS had a clock chip this node does not need, and no buzzer, light or button.
