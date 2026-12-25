"""Place the parts, route the tracks and write PathChinh_RiderNode.kicad_pcb.

Reads the nets from the schematic, so the two cannot disagree.
Run inside KiCad 10 after make_schematic.py: python3 tools/make_board.py
"""
import pathlib, subprocess, sys, tempfile

import pcbnew
from pcbnew import VECTOR2I, FromMM as mm

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from kicad import CLI, SHARE
from router import Router

HERE = pathlib.Path(__file__).resolve().parent.parent
NAME = "PathChinh_RiderNode"
STOCK = SHARE / "footprints"
W, H, X0, Y0 = 98.0, 62.0, 50.0, 50.0
P = lambda x, y: VECTOR2I(mm(X0 + x), mm(Y0 + y))

# reference: x, y, angle, (reference text x, y)
PLACE = {
    "U1": (23.5, 8, 0, (36.2, 24)),
    "U2": (60, 5, 0, (71.5, 5.2)),
    "U3": (60, 34.5, 0, (91, 27.5)),
    "J1": (6.3, 38, -90, (10.6, 47.6)),
    "D1": (17.4, 49, 90, (14.6, 52.6)),
    "C2": (18.2, 7.4, 90, (18.2, 4.6)),
    "BZ1": (5.2, 17.5, 0, (9, 10)),
    "D2": (9.6, 26.2, 0, (13.6, 26.2)),
    "Q1": (10.4, 30.8, 180, (6.6, 30.8)),
    "R4": (15.2, 32.6, 90, (15.2, 35.3)),
    "R3": (18.2, 29, 0, (18.2, 27.2)),
    "C1": (64, 6.3, 90, (66.5, 6.3)),
    "R1": (53.2, 19.4, 90, (53.2, 16.7)),
    "R2": (53.2, 11.8, 90, (53.2, 9.1)),
    "C3": (64, 35.6, 90, (66.5, 35.6)),
    "SW1": (56.5, 53.6, 0, (66.6, 57.7)),
    "R5": (76, 55.8, 0, (76, 57.7)),
    "D3": (84.2, 55.8, 180, (86.6, 58.6)),
}
HOLES = [(4, 4), (94, 4), (4, 58), (94, 58)]
ANTENNA = (26.5, 0, 46, 8.0)  # no copper on either side here
WIDTH = {"+5V": 0.8, "VIN_EXT": 0.8, "+3V3": 0.5}
ORDER = ["VIN_EXT", "SCL", "SDA", "GPS_RX", "GPS_TX", "LED", "BUTTON", "BUZZER"]
TEXT = [  # text, x, y, size, thickness
    ("PathChinh", 86, 12, 2.4, 0.4),
    ("Rider node  rev A", 86, 15.4, 1.1, 0.18),
    ("MOUNT FLAT", 86, 19, 1.1, 0.18),
    ("THIS SIDE UP", 86, 20.9, 1.1, 0.18),
    ("github.com/SanTiwari07/PathChinh", 36.2, 60, 0.9, 0.14),
    ("5V IN", 5, 47.6, 1.1, 0.18),
    ("+", 12.6, 38, 1.3, 0.2),
    ("-", 12.6, 43.1, 1.3, 0.2),
    ("BUZZER", 9, 20.6, 0.8, 0.12),
    ("HOLD: SEND RIDE", 71.1, 53.4, 0.9, 0.14),
    ("ALERT", 83, 53, 0.9, 0.14),
    ("MPU6050", 69.5, 23, 1, 0.15),
    ("NEO-6M GPS", 86.8, 49.6, 1, 0.15),
]
PINS = [(57.6, 5, 2.54, "VCC GND SCL SDA XDA XCL AD0 INT"), (57.6, 34.5, 2.54, "VCC RX TX GND")]
OUTLINES = [(58.4, 3.2, 74.6, 24.6), (58.4, 25.8, 94.4, 50.8)]


# --- read the schematic's netlist ---------------------------------------------
def parse(text):
    stack, word, quoted, i = [[]], "", False, 0
    while i < len(text):
        c = text[i]
        if quoted:
            if c == "\\":
                word += text[i + 1]; i += 1
            elif c == '"':
                stack[-1].append(word); word, quoted = "", False
            else:
                word += c
        elif c == '"':
            quoted = True
        elif c in "() \n\t\r":
            if word:
                stack[-1].append(word); word = ""
            if c == "(":
                stack.append([])
            elif c == ")":
                done = stack.pop(); stack[-1].append(done)
        else:
            word += c
        i += 1
    return stack[0][0]


get = lambda node, key: [n for n in node if isinstance(n, list) and n and n[0] == key]
one = lambda node, key: get(node, key)[0][1]
with tempfile.TemporaryDirectory() as tmp:
    netlist = pathlib.Path(tmp) / "board.net"
    subprocess.run([CLI, "sch", "export", "netlist", "-o", str(netlist), str(HERE / f"{NAME}.kicad_sch")], check=True)
    tree = parse(netlist.read_text(encoding="utf8"))
pad_net = {}
for net in get(get(tree, "nets")[0], "net"):
    for node in get(net, "node"):
        pad_net[(one(node, "ref"), one(node, "pin"))] = one(net, "name")

# --- board, parts and nets -----------------------------------------------------
board = pcbnew.CreateEmptyBoard()
title = board.GetTitleBlock()
title.SetTitle("PathChinh rider node"); title.SetDate("2026-12-25"); title.SetRevision("A"); title.SetCompany("Team PathChinh")
nets = {}
for name in sorted(set(pad_net.values())):
    nets[name] = pcbnew.NETINFO_ITEM(board, name)
    board.Add(nets[name])


def load(fpid):
    lib, name = fpid.split(":")
    fp = pcbnew.FootprintLoad(str(HERE / "PathChinh.pretty") if lib == "PathChinh" else str(STOCK / f"{lib}.pretty"), name)
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    return fp


for comp in get(get(tree, "components")[0], "comp"):
    ref = one(comp, "ref")
    x, y, angle, text = PLACE[ref]
    fp = load(one(comp, "footprint"))
    fp.SetReference(ref); fp.SetValue(one(comp, "value"))
    fp.SetPosition(P(x, y)); fp.SetOrientationDegrees(angle)
    fp.SetPath(pcbnew.KIID_PATH("/" + one(comp, "tstamps")))
    fp.SetSheetname("/"); fp.SetSheetfile(f"{NAME}.kicad_sch")
    for key, field in (("datasheet", "Datasheet"), ("description", "Description")):
        value = one(comp, key) if get(comp, key) else ""
        fp.SetField(field, "" if value == "~" else value)
        fp.GetField(field).SetVisible(False)
    r = fp.Reference()
    r.SetPosition(P(*text)); r.SetTextSize(VECTOR2I(mm(0.9), mm(0.9))); r.SetTextThickness(mm(0.14)); r.SetTextAngleDegrees(0)
    for pad in fp.Pads():
        n = pad_net.get((ref, pad.GetNumber()))
        if n:
            pad.SetNet(nets[n])
    board.Add(fp)
for k, (x, y) in enumerate(HOLES, 1):
    fp = load("MountingHole:MountingHole_3.2mm_M3")
    fp.SetReference(f"H{k}"); fp.SetValue("M3"); fp.SetPosition(P(x, y)); fp.SetBoardOnly(True)
    fp.Reference().SetVisible(False)
    board.Add(fp)

# --- outline and silkscreen ----------------------------------------------------
R = 3
edge = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_RECT)
edge.SetStart(P(0, 0)); edge.SetEnd(P(W, H)); edge.SetLayer(pcbnew.Edge_Cuts); edge.SetWidth(mm(0.1))
if hasattr(edge, "SetCornerRadius"):
    edge.SetCornerRadius(mm(R))
board.Add(edge)


def silk(s, x, y, size, thick, right=False):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s); t.SetPosition(P(x, y)); t.SetLayer(pcbnew.F_SilkS)
    t.SetTextSize(VECTOR2I(mm(size), mm(size))); t.SetTextThickness(mm(thick))
    if right:
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_RIGHT)
    board.Add(t)


for t in TEXT:
    silk(*t)
for x, y, pitch, names in PINS:
    for k, n in enumerate(names.split()):
        silk(n, x + 0.2, y + k * pitch, 0.8, 0.12, right=True)
for x0, y0, x1, y1 in OUTLINES:
    s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_RECT)
    s.SetStart(P(x0, y0)); s.SetEnd(P(x1, y1)); s.SetLayer(pcbnew.F_SilkS); s.SetWidth(mm(0.12))
    board.Add(s)

# --- route ---------------------------------------------------------------------
pads = []
for fp in board.GetFootprints():
    if fp.GetReference().startswith("H"):
        continue
    for pad in fp.Pads():
        b, c = pad.GetBoundingBox(), pad.GetPosition()
        layers = tuple(l for l, k in ((0, pcbnew.F_Cu), (1, pcbnew.B_Cu)) if pad.IsOnLayer(k))
        pads.append(dict(net=pad.GetNetname(), x=pcbnew.ToMM(c.x) - X0, y=pcbnew.ToMM(c.y) - Y0,
                         ring=0.6 if pad.GetNetname() == "GND" and len(layers) == 2 else 0,  # room for its ground spokes
                         w=pcbnew.ToMM(b.GetWidth()), h=pcbnew.ToMM(b.GetHeight()), layers=layers))
router = Router(W, H, pads, [ANTENNA], [(x, y, 3.3) for x, y in HOLES])
todo = [n for n in nets if n != "GND" and not n.startswith("unconnected")]
for n in sorted(todo, key=lambda n: (n.startswith("+"), ORDER.index(n) if n in ORDER else -1)):
    router.route(n, WIDTH.get(n, 0.3))
router.ground()
for net, layer, x0, y0, x1, y1, width in router.tracks:
    t = pcbnew.PCB_TRACK(board)
    t.SetStart(P(x0, y0)); t.SetEnd(P(x1, y1)); t.SetWidth(mm(width)); t.SetLayer((pcbnew.F_Cu, pcbnew.B_Cu)[layer]); t.SetNet(nets[net])
    board.Add(t)


def via(net, x, y):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(P(x, y)); v.SetWidth(mm(0.8)); v.SetDrill(mm(0.4)); v.SetNet(nets[net])
    board.Add(v)


for v in router.vias:
    via(*v)
# extra vias tie the two ground areas together
free = router._map("", 0.4, 0, via=True)
for y in range(3, int(H), 8):
    for x in range(3, int(W), 8):
        if not (76 < x < 96 and 9 < y < 22) and y < 58 and not free[round(y / 0.25) * router.nx + round(x / 0.25)]:
            via("GND", x, y)

# --- ground areas and the antenna's clear space ----------------------------------
def outline(zone, x0, y0, x1, y1):
    line = pcbnew.SHAPE_LINE_CHAIN()
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        line.Append(P(x, y))
    line.SetClosed(True)
    zone.Outline().AddOutline(line)


both = pcbnew.LSET(); both.AddLayer(pcbnew.F_Cu); both.AddLayer(pcbnew.B_Cu)
clear = pcbnew.ZONE(board)
clear.SetIsRuleArea(True); clear.SetZoneName("ESP32 antenna: no copper"); clear.SetLayerSet(both)
clear.SetDoNotAllowTracks(True); clear.SetDoNotAllowVias(True); clear.SetDoNotAllowPads(False); clear.SetDoNotAllowFootprints(False)
(clear.SetDoNotAllowZoneFills if hasattr(clear, "SetDoNotAllowZoneFills") else clear.SetDoNotAllowCopperPour)(True)
outline(clear, *ANTENNA)
board.Add(clear)
for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer); z.SetNet(nets["GND"]); z.SetZoneName("GND")
    z.SetLocalClearance(mm(0.3)); z.SetMinThickness(mm(0.25))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL); z.SetThermalReliefGap(mm(0.4)); z.SetThermalReliefSpokeWidth(mm(0.5))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    outline(z, 0.5, 0.5, W - 0.5, H - 0.5)
    board.Add(z)
board.BuildConnectivity()
pcbnew.ZONE_FILLER(board).Fill(board.Zones())
pcbnew.SaveBoard(str(HERE / f"{NAME}.kicad_pcb"), board, True)
length = sum(((a - c) ** 2 + (b - d) ** 2) ** 0.5 for _, _, a, b, c, d, _ in router.tracks)
print(f"{len(router.tracks)} track pieces, {length:.0f} mm, {len(router.vias)} signal and ground vias")
