"""The drawings in the idea document, as plain SVG line art. Charts read the repository's own data files.
1000 drawing units are the full text width, so 20 units is about 9.6 pt.
Strong yellow marks a rider who moved aside. Pale yellow marks a check or a place to inspect."""
import csv, glob, math, random
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INK, SOFT, GREY, PALE, MARK = "#141a17", "#56605b", "#b3bab6", "#efefef", "#efae00"
FOREST, MINT, WASH = "#0b5d43", "#e4f0ea", "#fff1c9"


def svg(w, h, body, label):
    return (f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{escape(label)}"><defs>'
            f'<marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
            f'<path d="M0 1 10 5 0 9z" fill="{INK}"/></marker></defs>{body}</svg>')


def t(x, y, s, size=17, w=400, c=INK, a="middle"):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{w}" fill="{c}" text-anchor="{a}">{escape(s)}</text>'


def rect(x, y, w, h, fill="none", stroke="none", dash="", sw=1.3):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>'


def box(x, y, w, h, title, sub=(), dash="", sw=1.3, size=17.5, small=15.5, fill=""):
    """A box with centred lines. The build checks that the text stays inside."""
    title = [title] if isinstance(title, str) else list(title)
    sub = [sub] if isinstance(sub, str) else list(sub)
    th, sh = size * 1.22, small * 1.32
    gap = 3 if sub else 0
    top = y + (h - (len(title) * th + gap + len(sub) * sh)) / 2
    out = [t(x + w / 2, top + th * (i + .8), s, size, 700 if sub else 400) for i, s in enumerate(title)]
    base = top + len(title) * th + gap
    out += [t(x + w / 2, base + sh * (i + .78), s, small) for i, s in enumerate(sub)]
    return f'<g data-box="1">{rect(x, y, w, h, fill or (MINT if sw > 2 else "#fff"), FOREST, dash, min(sw, 1.8))}{"".join(out)}</g>'


def go(*pts, dash=False, both=False, head=True, w=1.3):
    d = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
    return (f'<path d="{d}" fill="none" stroke="{INK}" stroke-width="{w}"' + (' stroke-dasharray="6 4"' if dash else "")
            + (' marker-end="url(#a)"' if head else "") + (' marker-start="url(#a)"' if both else "") + "/>")


def line(pts, c, w=2.0, o=1.0):
    return f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" fill="none" stroke="{c}" stroke-width="{w}" stroke-opacity="{o}" stroke-linejoin="round"/>'


def rule(x1, y1, x2, y2, c=GREY, w=1.0, dash=""):
    return f'<path d="M{x1:.1f} {y1:.1f}L{x2:.1f} {y2:.1f}" stroke="{c}" stroke-width="{w}"' + (f' stroke-dasharray="{dash}"' if dash else "") + "/>"


def before_after():
    b = []
    rows = (("Today", 0, ["Road surface", "breaks"], ["Riders swerve", "around it"], ["A rider crashes", "and is hurt"], ["The place is", "listed"], ["Repair"]),
            ("With PathChinh", 130, ["Road surface", "breaks"], ["Riders swerve", "around it"], ["The pattern", "is noticed"], ["An engineer", "visits"], ["Repair"]))
    for name, y, *cells in rows:
        b.append(t(0, y + 16, name, 17, 700, a="start"))
        for i, c in enumerate(cells):
            b.append(box(i * 206, y + 28, 176, 62, c, sw=1.8 if i in (2, 3) else 1.3, fill=(MINT if y else PALE) if i in (2, 3) else ""))
            if i < 4:
                b.append(go((i * 206 + 176, y + 59), (i * 206 + 204, y + 59)))
    return svg(1000, 224, "".join(b), "Today a place is listed after a crash. With PathChinh it is noticed from the swerves")


def hidden_timeline():
    y, b = 82, []
    b.append(go((20, y), (985, y), w=1.6))
    rng = random.Random(5)
    for i in range(44):
        x = 158 + 7.6 * i + rng.uniform(-2, 2)
        b.append(line([(x + 2, y - 11), (x + 6, y + 11)], MARK, 2.4))
    for x, s1, s2 in ((80, "Surface", "breaks"), (560, "First rider", "is hurt"), (735, "Five serious crashes", "or ten deaths"), (915, "Black spot", "is listed")):
        b.append(f'<circle cx="{x}" cy="{y}" r="7" fill="{INK}"/>' + t(x, y + 38, s1) + t(x, y + 60, s2))
    b.append(t(325, y + 38, "Riders swerve every day.") + t(325, y + 60, "Nobody records it."))
    b.append(t(325, 22, "PathChinh works here", 17, 700) + go((325, 32), (325, y - 16)))
    b.append(t(915, 22, "Records start here", 17, 700) + go((915, 32), (915, y - 11)))
    return svg(1000, 150, "".join(b), "Riders swerve long before the first crash, but the place is listed only after five serious crashes or ten deaths")


def scene():
    """Traffic keeps left, so a rider going right has the road edge at the top."""
    b = [rule(0, 52, 1000, 52, INK, 1.6), rule(0, 262, 1000, 262, INK, 1.6)]
    b += [rule(x, 160, x + 55, 160, GREY, 3) for x in range(15, 1000, 115)]
    b.append(rect(330, 178, 250, 64, "#fff", INK) + rect(585, 182, 58, 56, "#fff", INK) + t(455, 216, "truck"))
    rng = random.Random(8)
    hole = " ".join(f"{560 + 40 * math.cos(a) * j:.1f},{84 + 21 * math.sin(a) * j:.1f}" for a, j in [(i * math.tau / 15, rng.uniform(.82, 1.12)) for i in range(15)])
    b.append(f'<polygon points="{hole}" fill="{PALE}" stroke="{INK}" stroke-width="1.3"/>' + t(505, 89, "broken edge", a="end"))
    f = lambda x: 92 + 50 * math.exp(-((x - 555) / 105) ** 2)
    b.append(line([(x, f(x)) for x in range(20, 970, 8)], MARK, 3.4))
    for x, n in ((170, "1"), (556, "2"), (880, "3")):
        b.append(f'<circle cx="{x}" cy="{f(x):.0f}" r="12" fill="#fff" stroke="{INK}" stroke-width="1.6"/>' + t(x, f(x) + 6, n, 16, 700))
    b.append(t(0, 32, "footpath", 17, 400, SOFT, "start"))
    return svg(1000, 266, "".join(b), "A rider swerves around a broken edge, towards a truck")


def architecture():
    b = []
    for n, y, h in (("Sense", 0, 104), ("Collect", 126, 84), ("Analyse", 232, 186), ("Decide", 440, 104), ("Act", 566, 84)):
        b.append(t(0, y + h / 2 + 6, n, 17, 400, SOFT, "start"))
        if y:
            b.append(rule(0, y - 11, 88, y - 11))
    b.append(box(110, 6, 400, 92, "Bike box (ESP32)", ["Motion sensor 50 times a second, GPS once", "a second. Finds side-steps on the device"]))
    b.append(box(600, 6, 280, 92, "Road camera or drone", ["Any tracker that writes", "vehicle positions"], dash="6 4"))
    b.append(box(110, 136, 400, 64, "Ride file over WiFi", "Sent when parked, checked with a node key"))
    b.append(box(600, 136, 280, 64, "Track file (CSV)", "Read by the analysis program"))
    b.append(go((310, 98), (310, 134)) + go((740, 98), (740, 134)))
    b.append(go((180, 200), (180, 240)) + go((740, 200), (740, 220), (270, 220), (270, 240)))
    b.append(box(110, 242, 230, 72, "1. Place on the road", "Cut into sections"))
    b.append(box(380, 242, 230, 72, "2. Yes or no", "Did this rider swerve?"))
    b.append(box(650, 242, 230, 72, "3. Same riders", "Compare with own rate"))
    b.append(box(650, 340, 230, 68, "4. Three checks", "Riders, difference, luck", fill=WASH))
    b.append(box(110, 340, 460, 68, "Hub store", "Yes or no for each section, and site visits. No GPS tracks"))
    b.append(go((340, 278), (378, 278)) + go((610, 278), (648, 278)) + go((765, 314), (765, 338)) + go((495, 314), (495, 338)))
    b.append(box(110, 446, 400, 92, "Engineer page", ["Shows the flag and the numbers.", "The engineer records what is there"], fill=MINT))
    b.append(box(600, 446, 280, 92, "Review page", ["One file, works offline.", "Replays any rider"]))
    b.append(go((690, 408), (690, 428), (310, 428), (310, 444)) + go((765, 408), (765, 444)))
    b.append(box(110, 576, 230, 68, "Rider warning", "Beep at confirmed places"))
    b.append(box(380, 576, 230, 68, "Repair", "Done by the road team"))
    b.append(box(650, 576, 230, 68, "Measure again", "The count restarts"))
    b.append(go((225, 538), (225, 574)) + go((450, 538), (450, 574)) + go((610, 610), (648, 610)))
    b.append(go((880, 610), (930, 610), (930, -14), (310, -14), (310, 4)))
    b.append(f'<g transform="translate(958 310) rotate(90)">{t(0, 6, "New rides show whether the repair worked", 16, 400, SOFT)}</g>')
    return svg(1000, 664, f'<g transform="translate(0 16)">{"".join(b)}</g>', "System architecture in five layers: sense, collect, analyse, decide, act, with a loop back to new rides")


def signals():
    """An ideal 1 m side-step in 1.5 s at 8 m/s, worked out from the formula on the page."""
    v, T0, T1, n = 8.0, 1.0, 2.5, 351
    ts = [i * .01 for i in range(n)]
    pos = [0 if x < T0 else 1 if x > T1 else (lambda u: u - math.sin(2 * math.pi * u) / (2 * math.pi))((x - T0) / (T1 - T0)) for x in ts]
    head = [math.degrees(math.asin((pos[min(i + 1, n - 1)] - pos[max(i - 1, 0)]) / .02 / v)) for i in range(n)]
    turn = [(head[min(i + 1, n - 1)] - head[max(i - 1, 0)]) / .02 for i in range(n)]
    b = []
    for k, (name, ys, lo, hi, marks) in enumerate((("Turn rate, degrees a second", turn, -24, 24, (-20, 0, 20)), ("Heading, degrees", head, -12, 12, (-10, 0, 10)), ("Sideways distance, m", pos, -.2, 1.2, (0, .6, 1)))):
        x0 = k * 350
        X, Y = lambda s: x0 + 46 + s / 3.5 * 236, lambda u: 160 - (u - lo) / (hi - lo) * 124
        b.append(t(x0 + 46, 18, name, 16.5, 400, a="start"))
        for m in marks:
            b.append(rule(x0 + 46, Y(m), x0 + 282, Y(m), SOFT if m == .6 else GREY, 1, "6 4" if m == .6 else "") + t(x0 + 38, Y(m) + 5, f"{m:g}", 15, 400, SOFT, "end"))
        if k == 2:
            b.append(t(x0 + 50, Y(.6) - 7, "60 cm limit", 15, 400, SOFT, "start"))
        b.append(line([(X(a), Y(u)) for a, u in zip(ts, ys)], MARK if k == 2 else INK, 2.6))
        b += [t(X(s), 184, f"{s} s", 15, 400, SOFT) for s in (0, 1, 2, 3)]
    return svg(1000, 190, "".join(b), "Turn rate added up gives heading. Heading times speed, added up, gives sideways distance")


def noida():
    tr = {}
    for r in csv.DictReader(open(ROOT / "tests/reference/noida/tracks.csv", encoding="utf-8")):
        if r["kind"] == "motorcycle":
            tr.setdefault(r["track"], []).append((float(r["s"]) * 1000, 34 + (1 - float(r["x"])) * 130))
    hit = {r["track"] for r in csv.DictReader(open(ROOT / "tests/reference/noida/observations.csv", encoding="utf-8")) if r["status"] not in ("no_trigger", "uncertain") and "shift" in r["status"]}
    assert (len(tr), len(hit)) == (34, 2)
    b = [rule(x, 26, x, 172, GREY, 1, "3 4") for x in (200, 400, 600, 800)] + [rule(0, 26, 1000, 26, INK, 1.6), rule(0, 172, 1000, 172, INK, 1.6)]
    for k in sorted(tr, key=lambda k: k in hit):
        b.append(line(tr[k][::3] + tr[k][-1:], MARK if k in hit else "#8a8a8a", 3.2 if k in hit else 1.1))
    b += [t(x + 100, 18, f"Zone {i + 1}", 15.5, 400, SOFT) for i, x in enumerate(range(0, 1000, 200))]
    return svg(1000, 175, "".join(b), "34 real motorcycle paths in Noida. Two shifted by 60 cm or more")


def circuit():
    b = [box(375, 14, 250, 252, "ESP32", ["Runs the swerve estimator", "Stores the ride in flash", "Shows a status page", "Talks to the hub by WiFi"], size=20, fill=MINT)]
    left = ((0, "MPU6050", "Turn rate and jolts", ("GPIO21", "GPIO22")), (103, "NEO-6M GPS", "Speed and position", ("GPIO16", "GPIO17")), (206, "Button", "Start, or send ride", ("GPIO0",)))
    for y, h, s, p in left:
        b.append(box(0, y, 225, 72, h, s) + go((225, y + 36), (373, y + 36)) + t(299, y + 28, p[0], 15, 400, SOFT) + (t(299, y + 54, p[1], 15, 400, SOFT) if len(p) > 1 else ""))
    for y, h, s, p in ((0, "Buzzer", "Beep before a hazard", "GPIO25"), (103, "Alert light", "Same signal, by eye", "GPIO2"), (206, "Hub", "Ride up, warnings down", "WiFi")):
        hub = h == "Hub"
        b.append(box(775, y, 225, 72, h, s, dash="6 4" if hub else "") + go((627 if hub else 625, y + 36), (773, y + 36), both=hub) + t(701, y + 28, p, 15, 400, SOFT))
    b.append(box(395, 304, 210, 58, "5 V supply", "USB or bike power") + go((500, 304), (500, 268)))
    return svg(1000, 366, "".join(b), "Block diagram of the bike box: sensors on the left feed the ESP32, which drives a buzzer and light and talks to the hub")


def rides():
    grid = []
    for f in sorted(glob.glob(str(ROOT / "demo/sample-rides/*.csv"))):
        rows = [l.strip().split(",") for l in open(f, encoding="utf-8")]
        fix = [(float(r[1]), float(r[3]) * 111319.49) for r in rows if r[0] == "fix"]
        hit = set()
        for r in rows:
            if r[0] == "swerve":
                hit.add(int(min(fix, key=lambda p: abs(p[0] - float(r[1])))[1] // 100))
        grid.append(hit)
    counts = [sum(s in g for g in grid) for s in range(8)]
    assert (len(grid), counts) == (24, [5, 7, 6, 0, 11, 3, 0, 1]), counts
    return grid, counts


def matrix():
    grid, counts = rides()
    b, x0, c, y0 = [], 130, 25, 30
    b += [t(x0 + j * c + c / 2, 20, str(j + 1), 13.5, 400, SOFT) for j in range(24)]
    for s in range(8):
        y, hot = y0 + s * c, s == 4
        b.append(t(0, y + 18, f"{s * 100}–{s * 100 + 100} m", 16, 700 if hot else 400, a="start"))
        b += [rect(x0 + j * c, y, c, c, MARK if s in g else "#fff", GREY, sw=1) for j, g in enumerate(grid)]
        b.append(t(800, y + 18, f"{counts[s]} of 24", 16, 700 if hot else 400) + t(930, y + 18, "Inspect" if hot else "No signal", 16, 700 if hot else 400, INK if hot else SOFT))
    b.append(t(0, 20, "Section", 15, 400, SOFT, "start") + t(800, 20, "Moved aside", 15, 400, SOFT) + t(930, 20, "Result", 15, 400, SOFT))
    b.append(rect(x0, y0 + 4 * c, 24 * c, c, "none", INK, sw=2))
    return svg(1000, y0 + 8 * c + 4, "".join(b), "Grid of 24 simulated riders and 8 road sections. Eleven riders moved aside in the 400 to 500 metre section")


def decision():
    b, x = [box(110, 0, 340, 44, "All rides through one section")], 110
    qs = ((78, ["15 or more riders", "to compare?"], "Needs more riders", "Never shown as “safe”"),
          (182, ["5 or more extra riders in 100,", "against their own usual rate?"], "No signal", "Riders do not stand out here"),
          (286, ["Chance of luck 5% or less,", "after correction?"], "No signal", "This could be chance"))
    for i, (y, q, no, why) in enumerate(qs):
        b.append(go((x + 170, y - 34), (x + 170, y - 2)) + (t(x + 184, y - 12, "yes", 15.5, 400, SOFT, "start") if i else ""))
        b.append(box(x, y, 340, 70, q) + go((x + 340, y + 35), (x + 448, y + 35)) + t(x + 394, y + 27, "no", 15.5, 400, SOFT) + box(x + 450, y, 300, 70, no, why))
    b.append(go((x + 170, 356), (x + 170, 388)) + t(x + 184, 378, "yes", 15.5, 400, SOFT, "start") + box(x, 390, 340, 62, "Inspect", "Ask an engineer to look", fill=WASH, sw=1.8))
    return svg(1000, 456, "".join(b), "A section is marked inspect only after three checks pass")


def sequence():
    who = (("Rider", 80), ("Bike box", 280), ("Hub", 500), ("Engineer", 710), ("Road team", 910))
    b = [rule(x, 40, x, 520) + box(x - 80, 0, 160, 40, n) for n, x in who]
    X = dict(who)
    def msg(y, p, q, s, dash=False):
        x1, x2 = X[p], X[q]
        return go((x1, y), (x2 - (2 if x2 > x1 else -2), y), dash=dash) + t((x1 + x2) / 2, y - 8, s, 15.5)
    def own(y, p, s):
        w = len(s) * 7.9 + 24
        return f'<g data-box="1">{rect(X[p] - w / 2, y - 18, w, 30, "#fff", INK)}{t(X[p], y + 3, s, 15.5)}</g>'
    b += [msg(80, "Rider", "Bike box", "rides as usual"), own(112, "Bike box", "logs each side-step"), msg(166, "Bike box", "Hub", "ride file, when parked"),
          own(198, "Hub", "compares 15 or more riders"), msg(252, "Hub", "Engineer", "inspect 400–500 m"), msg(300, "Engineer", "Hub", "hazard found, after visit"),
          msg(346, "Hub", "Bike box", "confirmed places"), msg(392, "Bike box", "Rider", "beep before it"), msg(392, "Engineer", "Road team", "asks for repair", True),
          msg(436, "Road team", "Engineer", "repair done", True), msg(472, "Engineer", "Hub", "repaired"), own(506, "Hub", "count restarts, warning stops")]
    return svg(1000, 524, "".join(b), "Sequence from a ride to a repair between rider, bike box, hub, engineer and road team")


def states():
    b = [box(0, 50, 190, 66, "Collecting", "Rides come in"), box(340, 50, 190, 66, "Inspect", "Waits for a visit", fill=WASH),
         box(710, 0, 290, 66, "Hazard confirmed", "Riders are warned", fill=MINT), box(710, 100, 290, 66, "Nothing found", "Flag closed, no warning")]
    b.append(go((190, 83), (338, 83)) + t(264, 74, "3 checks pass", 15.5, 400, SOFT))
    b.append(go((530, 74), (610, 74), (610, 33), (708, 33)) + go((530, 92), (610, 92), (610, 133), (708, 133)))
    b.append(t(660, 25, "visit", 15.5, 400, SOFT) + t(660, 125, "visit", 15.5, 400, SOFT))
    b.append(go((855, 0), (855, -20), (95, -20), (95, 48)) + t(475, -28, "repaired: count restarts from zero", 15.5, 400, SOFT))
    return svg(1000, 214, f'<g transform="translate(0 46)">{"".join(b)}</g>', "States of a road section: collecting, inspect, hazard confirmed or nothing found, then collecting again after repair")


def roads_ab():
    b = []
    for k, (n, note, riders, y0) in enumerate((("Road A: 100 riders, 33 moved aside", "Not flagged", 34, 0), ("Road B: 20 riders, 20 moved aside", "Zone 3 flagged", 20, 158))):
        rng = random.Random(7 + k)
        mid = y0 + 83
        b.append(t(0, y0 + 18, n, 17, 700, a="start") + t(1000, y0 + 18, note, 17, 700, a="end"))
        b += [rule(x, mid - 53, x, mid + 53, GREY, 1, "3 4") for x in (200, 400, 600, 800)] + [rule(0, mid + s, 1000, mid + s, INK, 1.6) for s in (-53, 53)]
        for i in range(riders):
            y = mid + (rng.uniform(-44, 44) if not k else rng.uniform(-9, 9))
            hit = bool(k) or i % 3 == 0
            c0 = rng.uniform(90, 900) if not k else rng.uniform(475, 520)
            d = (1 if rng.random() > .5 else -1) * (22 if not k else 28)
            if abs(y + d - mid) > 48:
                d = -d
            b.append(line([(x, y + (d / (1 + math.exp(-(x - c0) / 14)) if hit else 0)) for x in range(2, 1000, 8)], MARK if hit else "#8a8a8a", 2.2 if hit else 1.1))
    return svg(1000, 298, "".join(b), "Road A is busy and its swerves are spread out. On Road B every rider swerves at one place")


def deaths():
    b = []
    for i, (y, n) in enumerate(((2020, 1555), (2021, 1481), (2022, 1856), (2023, 2161), (2024, 2385))):
        x, h = 10 + i * 94, n / 2385 * 165
        b.append(rect(x + 20, 205 - h, 46, h, FOREST) + t(x + 43, 196 - h, f"{n:,}", 18) + t(x + 43, 230, str(y), 17, 400, SOFT))
    b.append(rule(5, 205, 480, 205, INK, 1.3))
    return svg(485, 238, "".join(b), "People killed in pothole crashes: 1,555 in 2020, 1,481, 1,856, 2,161, and 2,385 in 2024")


def found():
    tot = {}
    for f in glob.glob(str(ROOT / "results/*/planted.csv")):
        for r in csv.DictReader(open(f, encoding="utf-8")):
            if r["method"] == "matched-v1":
                a = tot.setdefault(int(r["share_percent"]), [0, 0])
                a[0] += int(r["found"]); a[1] += int(r["runs"])
    assert {k: v[0] for k, v in tot.items()} == {5: 26, 10: 203, 15: 286, 20: 300, 30: 300}, tot
    b = []
    for i, s in enumerate(sorted(tot)):
        n, m = tot[s]
        h, x = n / m * 165, 10 + i * 94
        b.append(rect(x + 20, 205 - h, 46, h, MARK) + t(x + 43, 196 - h, str(n), 18) + t(x + 43, 230, f"{s}%", 17, 400, SOFT))
    b.append(rule(5, 205, 480, 205, INK, 1.3))
    return svg(485, 238, "".join(b), "Planted hazards found in 300 runs: 26 at 5 percent of riders, 203 at 10, 286 at 15, 300 at 20 and 30")


def who():
    b = [box(370, 112, 260, 76, "PathChinh hub", "One small program on a laptop", sw=2.4)]
    b += [box(0, 0, 290, 88, "City road department", ["Owns the hub,", "plans the repairs"]), box(710, 0, 290, 88, "Road engineer", ["Visits each flag,", "confirms or closes it"]),
          box(0, 212, 290, 88, "Delivery riders", ["Carry the box on", "their daily routes"]), box(710, 212, 290, 88, "Our team", ["Sets up the boxes,", "trains the engineer"])]
    b += [go((290, 44), (440, 44), (440, 110)), go((560, 112), (560, 44), (708, 44), both=True), go((290, 256), (440, 256), (440, 190), both=True), go((710, 256), (560, 256), (560, 190))]
    b += [t(365, 36, "runs", 15.5, 400, SOFT), t(634, 36, "flags, visits", 15.5, 400, SOFT), t(365, 278, "rides, beeps", 15.5, 400, SOFT), t(634, 278, "supports", 15.5, 400, SOFT)]
    return svg(1000, 304, "".join(b), "Who does what around the hub: city road department, road engineer, delivery riders and our team")


def gantt():
    b, x0, cw = [], 270, 90
    b += [t(x0 + w * cw + cw / 2, 18, f"Week {w + 1}", 15.5, 400, SOFT) for w in range(8)] + [rule(x0 + w * cw, 28, x0 + w * cw, 262) for w in range(9)]
    for i, (n, s, a, d) in enumerate((("Test", "one bike, closed ground", 0, 2), ("Survey", "engineer lists hazards", 2, 1), ("Ride", "30 volunteers, as usual", 3, 3), ("Compare", "open the sealed list", 6, 1), ("Repair", "then measure again", 7, 1))):
        y = 32 + i * 46
        b.append(t(0, y + 17, n, 17, 700, a="start") + t(0, y + 36, s, 15.5, 400, SOFT, "start") + rect(x0 + a * cw, y + 8, d * cw, 24, FOREST))
    return svg(1000, 264, "".join(b), "Eight-week pilot plan: test, survey, ride, compare, repair")


def future():
    b = []
    cols = (("Where rides come from", ("Bike box", "Runs in a simulator", 1), ("Track files", "Working", 1), ("Phone app", "No extra hardware", 0), ("City road cameras", "Live tracks", 0)),
            ("Where they are compared", ("Hub on a laptop", "Working", 1), ("City server", "Encrypted, many roads", 0), ("Weather and time", "Rain, night, season", 0), ("Second detector", "For slow drifts", 0)),
            ("Who acts on them", ("Engineer page", "Working", 1), ("District map", "All roads together", 0), ("Repair tickets", "Straight to the road team", 0), ("Map warnings", "Confirmed places only", 0)))
    for k, (h, *items) in enumerate(cols):
        x = k * 360
        b.append(t(x + 140, 18, h, 17, 400, SOFT))
        b += [box(x, 34 + i * 74, 280, 60, n, s, dash="" if now else "6 4", sw=1.8 if now else 1.2, fill=MINT if now else "") for i, (n, s, now) in enumerate(items)]
    b.append(go((280, 175), (358, 175)) + go((640, 175), (718, 175)))
    return svg(1000, 320, "".join(b), "Solid boxes are built, dashed boxes are planned")


def ground(inner):
    """The page background, in millimetres: riders' lines on a road, bending around a hazard. `inner` is None for
    the cover, or 0 to 1 for how far through the document the page is."""
    rng, b = random.Random(4), [rect(0, 0, 210, 297, "#fcfdf9")]
    def lane(x, y0, push, wide, c, w):
        am, ph = rng.uniform(.3, .9), rng.uniform(0, 6)
        return line([(x + am * math.sin(y / 34 + ph) + push * math.exp(-((y - y0) / wide) ** 2), y) for y in range(-6, 304, 3)], c, w)
    if inner is None:
        cx, cy = 128, 254
        for i in range(44):
            x = i * 4.9 + rng.uniform(-1.4, 1.4)
            side = 1 if x > cx else -1
            b.append(lane(x, cy + rng.uniform(-3, 3), side * max(0, 29 - abs(x - cx) * .62), rng.uniform(26, 33), "#cfe4d8" if i % 6 == 2 else "#ffe7a3", rng.uniform(.4, .9)))
        ring = " ".join(f"{cx + 13 * k * math.cos(a):.1f},{cy + 17 * k * math.sin(a):.1f}" for a, k in [(i * math.tau / 17, rng.uniform(.82, 1.1)) for i in range(17)])
        b.append(f'<polygon points="{ring}" fill="#cfe4d8"/><polygon points="{ring}" fill="#a9cbb9" transform="translate({cx * .42:.1f} {cy * .42:.1f}) scale(.58)"/>')
        b.append('<defs><linearGradient id="fade" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fcfdf9" stop-opacity=".62"/><stop offset=".9" stop-color="#fcfdf9" stop-opacity=".62"/>'
                 '<stop offset="1" stop-color="#fcfdf9" stop-opacity="0"/></linearGradient></defs><rect width="210" height="250" fill="url(#fade)"/>')
    else:
        y0 = 40 + inner * 215
        for i, c in enumerate(("#ffe7a3", "#ffe7a3", "#cfe4d8", "#ffe7a3")):
            b.append(lane(195.5 + i * 3.4, y0, (-3.2, -2.2, 1.6, 2.4)[i], 13, c, .6))
        b.append(f'<ellipse cx="200.4" cy="{y0:.1f}" rx="1.9" ry="3.4" fill="#cfe4d8"/>')
    return f'<svg viewBox="0 0 210 297">{"".join(b)}</svg>'


ALL = {f.__name__: f for f in (before_after, hidden_timeline, scene, architecture, signals, noida, circuit, matrix, decision, sequence, states, roads_ab, deaths, found, who, gantt, future)}
