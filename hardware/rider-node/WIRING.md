# Wiring

This table is for wiring by hand. The [PathChinh PCB](pcb/README.md) makes all these connections for you.

| Module pin | ESP32 pin | Note |
|---|---|---|
| MPU6050 VCC | 3V3 | |
| MPU6050 GND | GND | |
| MPU6050 SDA | GPIO21 | 4.7 kΩ to 3V3 |
| MPU6050 SCL | GPIO22 | 4.7 kΩ to 3V3 |
| MPU6050 AD0 | 3V3 | Address 0x69. The firmware also finds 0x68 |
| NEO-6M VCC | 3V3 | |
| NEO-6M GND | GND | |
| NEO-6M TX | GPIO16 | 9600 baud |
| NEO-6M RX | GPIO17 | |
| Buzzer + | GPIO25 | Optional. By hand, use a small 3.3 V active buzzer. The PCB drives a louder 5 V one through a transistor |
| Buzzer − | GND | |
| LED | GPIO2 | Already on many ESP32 boards |
| Button | GPIO0 | The BOOT button |

The rig in the photos also carries a DS3231 clock at 0x68. The node does not need it, but it can stay: that is why the MPU6050 uses 0x69.

**Mounting:** flat, component side up. Fix it firmly under the seat or on the tank, not on the handlebar, which turns by itself.

**Power:** 5 V into the USB port, or into J1 on the PCB. Not both at once.

Schematic: [PDF](pcb/fabrication/PathChinh_RiderNode_schematic.pdf). Board: [render](pcb/fabrication/board_top.png), [gerbers](pcb/fabrication/PathChinh_RiderNode_gerbers.zip), [notes](pcb/README.md).
