"""Write PathChinh_RiderNode.kicad_sch from one short parts-and-wires list.

Run inside KiCad 10 (needs its stock symbol libraries): python3 tools/make_schematic.py
"""
import pathlib, re, uuid

from kicad import SHARE

HERE = pathlib.Path(__file__).resolve().parent.parent
STOCK = SHARE / "symbols"
NAME = "PathChinh_RiderNode"
uid = lambda s: str(uuid.uuid5(uuid.NAMESPACE_URL, "pathchinh/rider-node/" + s))
ROOT = uid("root")


def cut(text, name):
    """Return the whole (symbol "name" ...) expression."""
    i, depth = text.index(f'(symbol "{name}"'), 0
    quoted = False
    for j in range(i, len(text)):
        c = text[j]
        if c == '"' and text[j - 1] != "\\":
            quoted = not quoted
        if quoted:
            continue
        depth += (c == "(") - (c == ")")
        if depth == 0:
            return text[i : j + 1]


def pins(sym):
    found = re.findall(r'\(pin \w+ \w+\s*\(at ([-\d.]+) ([-\d.]+) \d+\).*?\(number "([^"]*)"', sym, re.S)
    return {n: (float(x), float(y)) for x, y, n in found}


# --- symbols -----------------------------------------------------------------
own = (HERE / "PathChinh.kicad_sym").read_text(encoding="utf8")
LIB = {"PathChinh:" + n: cut(own, n) for n in ("ESP32_DevKitC_38", "GY-521_MPU6050", "GY-NEO6MV2", "NPN_SOT23")}
for lib, name in [("Device", "R"), ("Device", "C"), ("Device", "D"), ("Device", "D_Schottky"), ("Device", "LED"),
                  ("Device", "Buzzer"), ("Switch", "SW_Push"), ("Connector", "Screw_Terminal_01x02"),
                  ("power", "+3V3"), ("power", "+5V"), ("power", "GND"), ("power", "PWR_FLAG")]:
    LIB[f"{lib}:{name}"] = cut((STOCK / f"{lib}.kicad_sym").read_text(encoding="utf8"), name)

# --- drawing helpers ---------------------------------------------------------
out, count = [], [0]
F = "(effects (font (size 1.27 1.27))%s)"
g = lambda v: f"{v:.4f}".rstrip("0").rstrip(".") if "." in f"{v:.4f}" else str(v)


def turn(x, y, rot, mirror):
    if mirror:
        x = -x
    for _ in range(int(rot) // 90):
        x, y = -y, x
    return x, y


def symbol(lib, ref, value, at, rot=0, fp="", mirror=False, ref_at=None, val_at=None, sheet="", hide=False, desc=""):
    X, Y = at
    power = lib.startswith("power:")
    ref_at, val_at = ref_at or (0, -5), val_at or (0, 5)
    j = lambda o: " (justify left)" if o[0] > 0 and not power else ""
    # KiCad draws fields relative to the symbol's own angle, so undo that here to keep text level.
    a = 90 if rot in (90, 270) else 0
    s = f'(symbol (lib_id "{lib}") (at {g(X)} {g(Y)} {rot}){" (mirror y)" if mirror else ""} (unit 1)\n'
    flag = "no" if power else "yes"
    s += f'  (exclude_from_sim no) (in_bom {flag}) (on_board {flag}) (dnp no)\n  (uuid "{uid(ref)}")\n'
    hid = " (hide yes)"
    s += f'  (property "Reference" "{ref}" (at {g(X+ref_at[0])} {g(Y+ref_at[1])} {a}) {F % (j(ref_at) + (hid if power else ""))})\n'
    s += f'  (property "Value" "{value}" (at {g(X+val_at[0])} {g(Y+val_at[1])} {a}) {F % (j(val_at) + (hid if hide else ""))})\n'
    s += f'  (property "Footprint" "{fp}" (at {g(X)} {g(Y)} 0) {F % hid})\n'
    s += f'  (property "Datasheet" "{sheet}" (at {g(X)} {g(Y)} 0) {F % hid})\n'
    s += f'  (property "Description" "{desc}" (at {g(X)} {g(Y)} 0) {F % hid})\n'
    P = pins(LIB[lib])
    s += "  " + "".join(f'(pin "{n}" (uuid "{uid(ref + "." + n)}"))' for n in P) + "\n"
    s += f'  (instances (project "{NAME}" (path "/{ROOT}" (reference "{ref}") (unit 1)))))'
    out.append(s)
    where = {}
    for n, (px, py) in P.items():
        dx, dy = turn(px, py, rot, mirror)
        where[n] = (round(X + dx, 4), round(Y - dy, 4))
    return where


def wire(*pts):
    for a, b in zip(pts, pts[1:]):
        count[0] += 1
        out.append(f'(wire (pts (xy {g(a[0])} {g(a[1])}) (xy {g(b[0])} {g(b[1])})) (stroke (width 0) (type default)) (uuid "{uid("w%d" % count[0])}"))')


def dot(x, y):
    out.append(f'(junction (at {g(x)} {g(y)}) (diameter 0) (color 0 0 0 0) (uuid "{uid("j%s,%s" % (x, y))}"))')


def label(name, at, rot, shape="bidirectional"):
    count[0] += 1
    j = {0: "left", 90: "left", 180: "right"}[rot]
    out.append(f'(global_label "{name}" (shape {shape}) (at {g(at[0])} {g(at[1])} {rot}) (fields_autoplaced yes) {F % f" (justify {j})"} (uuid "{uid("l%d" % count[0])}"))')


def power(name, at, rot=0):
    count[0] += 1
    n = f"#{'FLG' if name == 'PWR_FLAG' else 'PWR'}{count[0]:03d}"
    away = {0: (0, -4.3), 90: (-6.2, 0), 180: (0, 4.3), 270: (6.2, 0)}[rot]
    if name == "GND":
        away = {0: (0, 5), 90: (6.2, 0), 180: (0, -5), 270: (-6.2, 0)}[rot]
    symbol("power:" + name, n, name, at, rot, val_at=away)


def stub(at, side, name, kind="label", shape="bidirectional"):
    """A short wire from a pin to a label or a power symbol. side is -1 for left, 1 for right."""
    end = (at[0] + 5.08 * side, at[1])
    wire(at, end)
    if kind == "label":
        label(name, end, 0 if side > 0 else 180, shape)
    elif name == "GND":
        power(name, end, 270 if side < 0 else 90)
    else:
        power(name, end, 90 if side < 0 else 270)


def leave(at):
    out.append(f'(no_connect (at {g(at[0])} {g(at[1])}) (uuid "{uid("n%s,%s" % at)}"))')


def section(title, x0, y0, x1, y1, note=""):
    out.append(f'(rectangle (start {x0} {y0}) (end {x1} {y1}) (stroke (width 0.15) (type dash)) (fill (type none)) (uuid "{uid("r" + title)}"))')
    out.append(f'(text "{title}" (exclude_from_sim no) (at {x0+2} {y0+4} 0) (effects (font (size 2 2) (bold yes)) (justify left)) (uuid "{uid("t" + title)}"))')
    if note:
        out.append(f'(text "{note}" (exclude_from_sim no) (at {x0+2} {y1-3} 0) (effects (font (size 1.27 1.27)) (justify left bottom)) (uuid "{uid("s" + title)}"))')


R0805, C0805 = "Resistor_SMD:R_0805_2012Metric", "Capacitor_SMD:C_0805_2012Metric"
SOCKET = "Connector_PinSocket_2.54mm:PinSocket_1x%02d_P2.54mm_Vertical"

# --- 5 V input ---------------------------------------------------------------
section("5 V input", 12.7, 15.24, 86.36, 60.96, "From the bike's USB socket or a power bank.\\nD1 stops current flowing back out of J1.")
j1 = symbol("Connector:Screw_Terminal_01x02", "J1", "5V_IN", (27.94, 33.02), mirror=True, ref_at=(0, -4), val_at=(0, 7),
            fp="TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal", desc="2-pin screw terminal, 5.08 mm")
d1 = symbol("Device:D_Schottky", "D1", "SS14", (50.8, 33.02), 180, ref_at=(0, -4), val_at=(0, 4), fp="Diode_SMD:D_SMA", desc="Schottky diode, 1 A, 40 V")
wire(j1["1"], d1["2"]); label("VIN_EXT", (40.64, 33.02), 90, "passive")
wire(d1["1"], (63.5, 33.02), (73.66, 33.02)); power("+5V", (63.5, 33.02)); dot(63.5, 33.02); power("PWR_FLAG", (73.66, 33.02))
wire(j1["2"], (38.1, 35.56), (38.1, 43.18), (66.04, 43.18)); power("GND", (38.1, 43.18)); dot(38.1, 43.18); power("PWR_FLAG", (66.04, 43.18))

# --- ESP32 -------------------------------------------------------------------
section("Controller", 91.44, 15.24, 167.64, 109.22, "Plugs into two 19-pin sockets, rows 25.4 mm apart.\\nFirmware: ../firmware/pathchinh_node")
u1 = symbol("PathChinh:ESP32_DevKitC_38", "U1", "ESP32-DevKitC_38pin", (129.54, 55.88), ref_at=(0, -27.2), val_at=(0, 27.2),
            fp="PathChinh:ESP32_DevKitC_38_Socket", sheet="https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32/esp32-devkitc/user_guide.html",
            desc="ESP32-DevKitC, 38 pins")
used = {"1": ("+3V3", "p"), "9": ("BUZZER", "output"), "14": ("GND", "p"), "19": ("+5V", "p"), "20": ("GND", "p"), "22": ("SCL", "output"),
        "25": ("SDA", "bidirectional"), "26": ("GND", "p"), "30": ("GPS_RX", "output"), "31": ("GPS_TX", "input"),
        "33": ("BUTTON", "input"), "34": ("LED", "output")}
for n, at in u1.items():
    if n not in used:
        leave(at)
        continue
    name, shape = used[n]
    side = -1 if int(n) < 20 else 1
    stub(at, side, name, "power" if shape == "p" else "label", shape if shape != "p" else "")

# --- sensors -----------------------------------------------------------------
section("Motion sensor", 172.72, 15.24, 233.68, 60.96, "AD0 is tied high: address 0x69.")
u2 = symbol("PathChinh:GY-521_MPU6050", "U2", "GY-521_MPU6050", (208.28, 36.83), ref_at=(1.27, -12.9), val_at=(1.27, 13.2), fp=SOCKET % 8,
            desc="MPU6050 motion sensor module")
stub(u2["1"], -1, "+3V3", "p"); stub(u2["2"], -1, "GND", "p"); stub(u2["3"], -1, "SCL", shape="input"); stub(u2["4"], -1, "SDA")
leave(u2["5"]); leave(u2["6"]); stub(u2["7"], -1, "+3V3", "p"); leave(u2["8"])

section("GPS", 172.72, 66.04, 233.68, 109.22, "9600 baud. Names are from the\\nmodule's side: its RX hears the ESP32.")
u3 = symbol("PathChinh:GY-NEO6MV2", "U3", "GY-NEO6MV2", (208.28, 83.82), ref_at=(1.27, -7.9), val_at=(1.27, 8.2), fp=SOCKET % 4,
            desc="u-blox NEO-6M GPS module")
stub(u3["1"], -1, "+3V3", "p"); stub(u3["2"], -1, "GPS_RX", shape="input"); stub(u3["3"], -1, "GPS_TX", shape="output"); stub(u3["4"], -1, "GND", "p")

section("I2C pull-ups", 238.76, 15.24, 284.48, 60.96)
for ref, x, net in (("R1", 251.46, "SDA"), ("R2", 269.24, "SCL")):
    r = symbol("Device:R", ref, "4.7k", (x, 34.29), ref_at=(2.2, -1.27), val_at=(2.2, 1.27), fp=R0805, desc="I2C pull-up")
    wire(r["1"], (x, 27.94)); power("+3V3", (x, 27.94))
    wire(r["2"], (x, 43.18), (x + 2.54, 43.18)); label(net, (x + 2.54, 43.18), 0)

section("Supply smoothing", 238.76, 66.04, 284.48, 109.22, "C1 at U2, C2 at U1, C3 at U3.")
for ref, x, v in (("C1", 246.38, "100nF"), ("C2", 259.08, "10uF"), ("C3", 271.78, "100nF")):
    c = symbol("Device:C", ref, v, (x, 85.09), ref_at=(2.2, -2.2), val_at=(2.2, 2.4), fp=C0805, desc="Ceramic capacitor, 10 V or more")
    wire(c["1"], (x, 77.47)); power("+3V3", (x, 77.47)); wire(c["2"], (x, 92.71)); power("GND", (x, 92.71))

# --- buzzer ------------------------------------------------------------------
section("Buzzer driver", 12.7, 66.04, 86.36, 157.48, "A GPIO pin should not feed the buzzer directly, so Q1 switches it.\\nR4 keeps it silent while the ESP32 starts. D2 absorbs the coil's kick.")
q = symbol("PathChinh:NPN_SOT23", "Q1", "MMBT3904", (55.88, 106.68), ref_at=(5.5, -1.27), val_at=(5.5, 1.5), fp="Package_TO_SOT_SMD:SOT-23", desc="NPN transistor, SOT-23")
r3 = symbol("Device:R", "R3", "1k", (40.64, 106.68), 90, ref_at=(0, -2.6), val_at=(0, 2.6), fp=R0805, desc="Base resistor")
wire(r3["1"], (34.29, 106.68)); label("BUZZER", (34.29, 106.68), 180, "input")
wire(r3["2"], (48.26, 106.68), q["1"]); dot(48.26, 106.68)
r4 = symbol("Device:R", "R4", "10k", (48.26, 114.3), ref_at=(-6.6, -1.27), val_at=(-6.6, 1.27), fp=R0805, desc="Holds the buzzer off at start-up")
wire((48.26, 106.68), r4["1"]); wire(r4["2"], (48.26, 121.92)); power("GND", (48.26, 121.92))
wire(q["2"], (58.42, 121.92)); power("GND", (58.42, 121.92))
d2 = symbol("Device:D", "D2", "1N4148W", (58.42, 88.9), 270, ref_at=(-6, -1.27), val_at=(-7.6, 1.27), fp="Diode_SMD:D_SOD-123", desc="Flyback diode")
wire(q["3"], (58.42, 96.52), d2["2"]); dot(58.42, 96.52)
wire(d2["1"], (58.42, 81.28), (58.42, 80.01)); power("+5V", (58.42, 80.01)); dot(58.42, 81.28)
bz = symbol("Device:Buzzer", "BZ1", "5V_active_buzzer", (73.66, 88.9), ref_at=(1.5, -5.4), val_at=(-3, 10.4), fp="Buzzer_Beeper:Buzzer_12x9.5RM7.6", desc="Active buzzer, 12 mm, 5 V, about 30 mA")
wire((58.42, 81.28), (68.58, 81.28), (68.58, bz["1"][1]), bz["1"])
wire((58.42, 96.52), (68.58, 96.52), (68.58, bz["2"][1]), bz["2"])

# --- light and button --------------------------------------------------------
section("Light and button", 91.44, 114.3, 167.64, 157.48, "GPIO0 is also the ESP32's BOOT pin. Held down at\\npower-on, it starts flashing mode, so press it later.\\nTap: practice ride. Hold 2 s: send the ride.")
r5 = symbol("Device:R", "R5", "330", (116.84, 127), 90, ref_at=(0, -2.6), val_at=(0, 2.6), fp=R0805, desc="LED resistor")
wire(r5["1"], (109.22, 127)); label("LED", (109.22, 127), 180, "input")
d3 = symbol("Device:LED", "D3", "Red", (132.08, 127), 180, ref_at=(0, -4.2), val_at=(0, 3.8), fp="LED_THT:LED_D3.0mm", desc="3 mm LED")
wire(r5["2"], d3["2"]); wire(d3["1"], (144.78, 127)); power("GND", (144.78, 127), 90)
sw = symbol("Switch:SW_Push", "SW1", "Button", (124.46, 139.7), ref_at=(0, -4.4), val_at=(0, 2.2), fp="Button_Switch_THT:SW_PUSH_6mm", desc="6 mm push button")
wire(sw["1"], (109.22, 139.7)); label("BUTTON", (109.22, 139.7), 180, "output")
wire(sw["2"], (144.78, 139.7)); power("GND", (144.78, 139.7), 90)

# --- write the sheet --------------------------------------------------------
defs = "\n".join(re.sub(r'^\(symbol "', f'(symbol "{k.split(":")[0]}:', v, count=1) for k, v in LIB.items())
sch = f"""(kicad_sch (version 20250610) (generator "eeschema") (generator_version "10.0")
(uuid "{ROOT}")
(paper "A4")
(title_block (title "PathChinh rider node") (date "2026-12-25") (rev "A") (company "Team PathChinh")
  (comment 1 "Notices when a motorcycle dodges something, and logs where") (comment 2 "github.com/SanTiwari07/PathChinh"))
(lib_symbols
{defs}
)
{chr(10).join(out)}
(sheet_instances (path "/" (page "1")))
(embedded_fonts no)
)
"""
(HERE / f"{NAME}.kicad_sch").write_text(sch, encoding="utf8", newline="\n")

print("schematic written")
