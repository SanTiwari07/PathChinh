"""Every drawing in the idea document, as SVG. Charts read the repository's own data files.
1000 drawing units are the full text width of the page, so 20 units is about 10 pt."""
import csv, glob, math, random
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INK, SOFT, LINE = "#18221d", "#56625b", "#d5d9d1"
GREEN, DEEP, MIST, SAGE = "#0b5d43", "#06402e", "#e7f0e9", "#9db0a5"
YELLOW, CREAM, RED, BLUSH, ROAD = "#ffc629", "#fff4d3", "#a5342a", "#f8e9e6", "#22282b"


def svg(w, h, body, label):
    return (f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{escape(label)}"><defs>'
            f'<marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
            f'<path d="M0 0 10 5 0 10z" fill="{INK}"/></marker></defs>{body}</svg>')


def t(x, y, s, size=18, w=400, c=INK, a="middle"):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{w}" fill="{c}" text-anchor="{a}">{escape(s)}</text>'


def rect(x, y, w, h, fill="#fff", stroke="none", r=10, dash="", sw=1.6):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>'


def box(x, y, w, h, title, sub=(), fill="#fff", stroke=GREEN, c=INK, size=19, small=16, dash="", sc=None):
    """A box with centred lines. The build checks that the text stays inside."""
    title = [title] if isinstance(title, str) else list(title)
    sub = [sub] if isinstance(sub, str) else list(sub)
    th, sh = size * 1.22, small * 1.32
    gap = 5 if sub and title else 0
    top = y + (h - (len(title) * th + gap + len(sub) * sh)) / 2
    out = [t(x + w / 2, top + th * (i + .8), s, size, 700, c) for i, s in enumerate(title)]
    base = top + len(title) * th + gap
    out += [t(x + w / 2, base + sh * (i + .78), s, small, 400, sc or (SOFT if c == INK else c)) for i, s in enumerate(sub)]
    return f'<g data-box="1">{rect(x, y, w, h, fill, stroke, dash=dash)}{"".join(out)}</g>'


def go(*pts, dash=False, both=False, c=INK, head=True, w=2):
    d = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
    return (f'<path d="{d}" fill="none" stroke="{c}" stroke-width="{w}"' + (' stroke-dasharray="7 5"' if dash else "")
            + (' marker-end="url(#a)"' if head else "") + (' marker-start="url(#a)"' if both else "") + "/>")


def line(pts, c, w=2, o=1):
    return f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" fill="none" stroke="{c}" stroke-width="{w}" stroke-opacity="{o}" stroke-linecap="round" stroke-linejoin="round"/>'


def column(x, y, w, h, c):
    """A chart column: rounded at the top, square on the baseline."""
    r = min(5, h)
    return f'<path d="M{x:.1f} {y + h:.1f}v{-(h - r):.1f}q0 {-r} {r} {-r}h{w - 2 * r:.1f}q{r} 0 {r} {r}v{h - r:.1f}z" fill="{c}"/>'


def pothole(cx, cy, s, seed=3):
    rng = random.Random(seed)
    def ring(k):
        return " ".join(f"{cx + s * k * 1.35 * math.cos(a) * j:.1f},{cy + s * k * .8 * math.sin(a) * j:.1f}"
                        for a, j in [(i * math.tau / 15, rng.uniform(.82, 1.12)) for i in range(15)])
    return (f'<polygon points="{ring(1)}" fill="#4a4038"/><polygon points="{ring(.78)}" fill="#2e2621"/>'
            f'<polygon points="{ring(.45)}" fill="#171210"/>')


def bike(x, y, a=0, s=1.0, c="#fff"):
    """A motorcycle and rider from above, riding to the right."""
    return (f'<g transform="translate({x:.1f} {y:.1f}) rotate({a:.1f}) scale({s})"><rect x="-22" y="-3.5" width="44" height="7" rx="3.5" fill="#0e1214"/>'
            f'<rect x="8" y="-11" width="4" height="22" rx="2" fill="#0e1214"/><ellipse cx="-3" cy="0" rx="9" ry="11" fill="{c}"/><circle cx="0" cy="0" r="6" fill="{YELLOW}"/></g>')


ICONS = {
    "notice": "M4 20c6 0 4-8 8-8s2-8 8-8M16 4h4v4",
    "compare": "M12 4v16M7 20h10M12 6 5 8M12 6l7 2M2 14l3-6 3 6a3 3 0 0 1-6 0zM16 14l3-6 3 6a3 3 0 0 1-6 0z",
    "flag": "M6 21V4M6 4h12l-3 4 3 4H6",
    "inspect": "M10.5 3a7.5 7.5 0 1 1 0 15 7.5 7.5 0 0 1 0-15zM16 16l5 5M7.5 10.5l2 2 4-4",
    "repair": "M14 6a4.5 4.5 0 0 0-6 6L3 17l4 4 5-5a4.5 4.5 0 0 0 6-6l-3 3-3-1-1-3z",
    "again": "M4 12a8 8 0 0 1 14-5l2 2M20 4v5h-5M20 12a8 8 0 0 1-14 5l-2-2M4 20v-5h5",
    "bell": "M6 17V11a6 6 0 0 1 12 0v6l2 2H4zM10 21h4",
    "city": "M4 21V8l7-4v17M11 21V10h9v11M2 21h20M7 10v1M7 14v1M15 14h1M15 17h1",
    "box": "M3 8l9-5 9 5v9l-9 5-9-5zM3 8l9 5 9-5M12 13v9",
    "people": "M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM2 21c0-5 3-7 7-7s7 2 7 7M17 11a3 3 0 1 0-1-6M18 14c3 0 4 2 4 6",
}


def icon(name, cx, cy, s=2, c=GREEN, w=1.9):
    return f'<path transform="translate({cx - 12 * s:.1f} {cy - 12 * s:.1f}) scale({s})" d="{ICONS[name]}" fill="none" stroke="{c}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>'


# ---------- pictures ----------

def cover():
    W, H, cx, cy = 2100, 1180, 1310, 590
    rng = random.Random(11)
    b = [f'<rect width="{W}" height="{H}" fill="{ROAD}"/>', f'<rect width="{W}" height="58" fill="#8d958c"/><rect y="{H - 58}" width="{W}" height="58" fill="#8d958c"/>']
    b += [f'<rect x="{i * 70}" y="{y}" width="35" height="16" fill="{c}"/>' for y in (58, H - 74) for i in range(31) for c in ("#d9d6c6",)]
    b.append(f'<rect x="{cx - 260}" y="74" width="520" height="{H - 148}" fill="#fff" opacity=".07"/>')
    b += [f'<rect x="{x}" y="{cy - 5}" width="80" height="10" fill="#e9e6da" opacity=".55"/>' for x in range(20, W, 190) if abs(x + 40 - cx) > 230]
    b.append(pothole(cx, cy, 62))
    riders = []
    for i in range(46):
        base = cy + rng.gauss(0, 190)
        base = min(max(base, 190), H - 130)
        side = 1 if base > cy else -1
        push = max(0, 128 - abs(base - cy)) * .98 + (14 if abs(base - cy) < 190 else 0)
        c0, wd, ph, am = cx + rng.gauss(0, 26), rng.uniform(170, 235), rng.uniform(0, 6), rng.uniform(3, 9)
        f = lambda x, base=base, side=side, push=push, c0=c0, wd=wd, ph=ph, am=am: base + am * math.sin(x / 260 + ph) + side * push * math.exp(-((x - c0) / wd) ** 2)
        b.append(line([(x, f(x)) for x in range(-20, W + 21, 14)], YELLOW, 3.4, .28 + .45 * rng.random()))
        riders.append((base, f))
    riders.sort(key=lambda r: r[0])
    for k, x in ((4, 420), (11, 1700), (15, 860), (20, 1255), (27, 300), (31, 1560), (37, 1010), (42, 1840)):
        f = riders[k][1]
        b.append(bike(x, f(x), math.degrees(math.atan2(f(x + 8) - f(x - 8), 16)), 1.55))
    b.append(f'<path d="M{cx - 260} 120v-26h520v26" fill="none" stroke="#fff" stroke-width="4"/>')
    b.append(rect(cx - 172, 104, 344, 56, YELLOW, r=28) + t(cx, 142, "Something is here", 32, 700))
    return svg(W, H, "".join(b), "A road from above. Rider lines bend around a pothole").replace("<svg ", '<svg preserveAspectRatio="xMidYMid slice" ')


def before_after():
    b = []
    for x, head, fill, stroke, steps in (
        (0, "Today", BLUSH, RED, ["Road surface breaks", "Riders swerve around it", "Nobody records it", "Riders crash and are hurt", "Place is listed, then repaired"]),
        (540, "With PathChinh", MIST, GREEN, ["Road surface breaks", "Riders swerve around it", "PathChinh notices the pattern", "Engineer visits and confirms", "Repaired before a serious crash"])):
        b.append(rect(x, 0, 460, 430, fill, r=14) + t(x + 230, 38, head, 23, 700))
        for i, s in enumerate(steps):
            hot = i in (2, 3)
            y = 60 + i * 73
            b.append(box(x + 40, y, 380, 50, s, fill=stroke if hot else "#fff", c="#fff" if hot else INK, stroke=stroke))
            if i < 4:
                b.append(go((x + 230, y + 50), (x + 230, y + 71)))
    return svg(1000, 430, "".join(b), "Today a hazard is recorded after a crash. With PathChinh it is noticed from swerves")


def share():
    b, x = [], 0
    for v, name, c, tc in ((46.2, "Two-wheeler riders", GREEN, "#fff"), (20.6, "Pedestrians", YELLOW, INK), (33.2, "All others", "#c9d1ca", INK)):
        w = v * 10
        b.append(rect(x + 1, 30, w - 2, 62, c, r=5) + t(x + 16, 70, f"{v}%", 26, 700, tc, "start") + t(x + 2, 120, name, 18, 600, a="start"))
        x += w
    b.append(go((0, 18), (668, 18), both=True) + rect(210, 4, 250, 27, "#fff", r=0) + t(334, 24, "Theme 02: 66.8%", 19, 700))
    return svg(1000, 130, "".join(b), "Share of people killed on Indian roads in 2024: two-wheeler riders 46.2 percent, pedestrians 20.6 percent, others 33.2 percent")


def hidden_timeline():
    y, b = 150, []
    b.append(f'<rect x="150" y="{y - 58}" width="350" height="116" fill="{CREAM}"/>')
    b.append(go((20, y), (985, y), w=3))
    rng = random.Random(5)
    for i in range(44):
        x = 158 + 7.6 * i + rng.uniform(-2, 2)
        b.append(line([(x + 2, y - 11), (x + 7, y + 11)], "#c79100", 3))
    for x, s1, s2, c in ((80, "Surface", "breaks", INK), (560, "First rider", "is hurt", RED), (735, "5 serious crashes", "or 10 deaths", RED), (915, "Black spot", "is listed", INK)):
        b.append(f'<circle cx="{x}" cy="{y}" r="11" fill="{c}" stroke="#fff" stroke-width="3"/>' + t(x, y + 42, s1, 17, 600) + t(x, y + 63, s2, 17, 600))
    b.append(t(325, y + 42, "Riders swerve every day.", 17, 600) + t(325, y + 63, "Nobody writes it down.", 17, 600))
    b.append(rect(218, 14, 214, 44, GREEN, r=22) + t(325, 42, "PathChinh acts here", 18, 700, "#fff") + go((325, 58), (325, y - 18)))
    b.append(t(825, 42, "Today's system acts here", 18, 700, RED) + go((915, 54), (915, y - 18)))
    b.append(t(985, y + 100, "Not to scale", 15, 400, SOFT, "end"))
    return svg(1000, 255, "".join(b), "Timeline. Riders swerve long before the first crash, but the place is listed only after five serious crashes or ten deaths")


def hours():
    b = []
    for i, (n, v) in enumerate((("12 pm to 3 pm", 14.8), ("3 pm to 6 pm", 17.4), ("6 pm to 9 pm", 20.8))):
        x, h = 40 + i * 145, v * 9
        b.append(column(x + 32, 230 - h, 50, h, YELLOW if i == 2 else SAGE) + t(x + 57, 218 - h, f"{v}%", 23, 700) + t(x + 57, 258, n, 18))
    b.append(f'<path d="M30 230H470" stroke="{SOFT}" stroke-width="1.5"/>')
    return svg(490, 270, "".join(b), "Share of road accidents in 2024: 12 to 3 pm 14.8 percent, 3 to 6 pm 17.4 percent, 6 to 9 pm 20.8 percent")


def scene():
    """Traffic keeps left, so a rider going right has the road edge at the top."""
    b = [rect(0, 0, 1000, 330, ROAD, r=12), f'<rect width="1000" height="72" fill="#b9beb3"/><rect y="70" width="1000" height="8" fill="#e4e1d3"/>']
    b += [f'<rect x="{x}" y="206" width="60" height="6" fill="#e9e6da" opacity=".7"/>' for x in range(20, 1000, 120)]
    b.append(rect(330, 228, 250, 72, "#8f9a94", r=6) + rect(585, 232, 62, 64, "#dfe4de", r=8) + t(455, 271, "Truck", 19, 700))
    b.append(pothole(560, 108, 30, 8))
    b.append(line([(x, 116 + 62 * math.exp(-((x - 555) / 105) ** 2)) for x in range(20, 960, 10)], YELLOW, 5))
    b.append(bike(180, 116, 0, 1.25) + bike(556, 178, 0, 1.25) + bike(880, 116, 0, 1.25))
    for x in (260, 300, 700, 735, 770):
        b.append(f'<ellipse cx="{x}" cy="36" rx="9" ry="14" fill="{GREEN}"/><circle cx="{x}" cy="36" r="6.5" fill="#f0d8b8"/>')
    b.append(t(180, 158, "1  Rides straight", 18, 700, "#fff") + t(665, 246, "2  Swerves towards the truck", 18, 700, "#fff", "start")
             + t(885, 158, "3  Rides on", 18, 700, "#fff") + t(480, 42, "People walking", 18, 600))
    b.append(t(500, 104, "Broken edge", 17, 700, YELLOW, "end"))
    return svg(1000, 330, "".join(b), "A rider swerves around a broken edge, between people walking and a truck")


def steps():
    b = []
    rows = (("notice", "1  Notice", ["A rider moves", "60 cm or more", "to the side"]), ("compare", "2  Compare", ["With the same", "rider on the rest", "of the road"]),
            ("flag", "3  Flag", ["15 riders, a clear", "difference, and", "not by luck"]), ("inspect", "4  Inspect", ["An engineer", "visits and records", "what is there"]),
            ("repair", "5  Repair", ["Riders hear a", "beep until it", "is fixed"]))
    for i, (ic, h, sub) in enumerate(rows):
        x = i * 204
        b.append(rect(x, 0, 184, 232, MIST if i != 2 else CREAM, r=12) + f'<circle cx="{x + 92}" cy="48" r="33" fill="#fff"/>' + icon(ic, x + 92, 48, 1.75))
        b.append(t(x + 92, 116, h, 21, 700) + "".join(t(x + 92, 148 + 24 * k, s, 17.5, 400, SOFT) for k, s in enumerate(sub)))
        if i < 4:
            b.append(go((x + 184, 48), (x + 203, 48)))
    b.append(go((908, 232), (908, 272), (92, 272), (92, 236)) + rect(330, 256, 340, 32, "#fff", r=0) + t(500, 279, "Measure the same place again", 19, 700, GREEN))
    return svg(1000, 292, "".join(b), "Five steps: notice, compare, flag, inspect, repair, then measure again")


def architecture():
    b = []
    bands = (("Sense", 0, 132), ("Collect", 152, 108), ("Analyse", 280, 206), ("Decide", 506, 132), ("Act", 658, 112))
    for n, y, h in bands:
        b.append(rect(0, y, 1000, h, MIST if n != "Analyse" else CREAM, r=12) + f'<g transform="translate(30 {y + h / 2}) rotate(-90)">{t(0, 7, n, 20, 700, GREEN)}</g>')
    b.append(box(70, 18, 420, 96, "Bike box (ESP32)", ["Motion sensor 50 times a second, GPS once", "a second. Finds side-steps on the device"]))
    b.append(box(560, 18, 290, 96, "Road camera or drone", ["Any tracker that writes", "vehicle positions"], dash="7 5", stroke=SOFT))
    b.append(box(70, 170, 420, 72, "Ride file over WiFi", "Sent when parked. Checked with a node key"))
    b.append(box(560, 170, 290, 72, "Track file (CSV)", "Read by pathchinh analyse"))
    b.append(go((280, 114), (280, 168)) + go((705, 114), (705, 168)))
    b.append(go((150, 242), (150, 296)) + go((705, 242), (705, 268), (240, 268), (240, 296)))
    b.append(box(70, 298, 240, 76, "1  Place on the road", "Cut into sections"))
    b.append(box(340, 298, 240, 76, "2  Yes or no", "Did this rider swerve here?"))
    b.append(box(610, 298, 240, 76, "3  Matched riders", "Compare with own rate"))
    b.append(box(610, 398, 240, 70, "4  Three checks", "Riders, difference, luck", fill=YELLOW, stroke=YELLOW, sc=INK))
    b.append(box(70, 398, 420, 70, "Hub store", "Yes or no per section, and site visits. No GPS tracks", stroke=SOFT))
    b.append(go((310, 336), (338, 336)) + go((580, 336), (608, 336)) + go((730, 374), (730, 396)) + go((460, 374), (460, 396)))
    b.append(box(70, 524, 420, 96, "Engineer page", ["Sees the flag and the numbers, visits the", "place, records what is there. Own key"], fill=GREEN, c="#fff"))
    b.append(box(560, 524, 290, 96, "Review page", ["One file, works offline.", "Replays any rider"]))
    b.append(go((640, 468), (640, 494), (280, 494), (280, 522)) + go((730, 468), (730, 522)))
    b.append(box(70, 676, 240, 76, "Rider warning", "Beep at confirmed places"))
    b.append(box(340, 676, 240, 76, "Repair", "Done by the road team"))
    b.append(box(610, 676, 240, 76, "Measure again", "The count restarts"))
    b.append(go((190, 620), (190, 674)) + go((440, 620), (440, 674)) + go((580, 714), (608, 714)))
    b.append(t(204, 652, "hazard confirmed", 16, 600, SOFT, "start"))
    b.append(go((850, 714), (925, 714), (925, -14), (280, -14), (280, 16)))
    b.append(rect(938, 190, 30, 380, "#fff", r=8) + f'<g transform="translate(953 380) rotate(90)">{t(0, 6, "New rides show whether the repair worked", 17, 600, SOFT)}</g>')
    return svg(1000, 790, f'<g transform="translate(0 20)">{"".join(b)}</g>', "System architecture in five layers: sense, collect, analyse, decide, act, with a loop back to new rides")


def signals():
    """An ideal 1 m side-step in 1.5 s at 8 m/s, worked out from the formula on the page."""
    v, T0, T1, n = 8.0, 1.0, 2.5, 351
    ts = [i * .01 for i in range(n)]
    pos = [0 if x < T0 else 1 if x > T1 else (lambda u: u - math.sin(2 * math.pi * u) / (2 * math.pi))((x - T0) / (T1 - T0)) for x in ts]
    head = [math.degrees(math.asin((pos[min(i + 1, n - 1)] - pos[max(i - 1, 0)]) / .02 / v)) for i in range(n)]
    turn = [(head[min(i + 1, n - 1)] - head[max(i - 1, 0)]) / .02 for i in range(n)]
    b = []
    for k, (name, unit, ys, lo, hi, c) in enumerate((("Turn rate", "degrees a second", turn, -24, 24, GREEN), ("Heading", "degrees", head, -12, 12, GREEN), ("Sideways distance", "metres", pos, -.2, 1.2, "#c79100"))):
        x0 = k * 350
        X, Y = lambda s: x0 + 46 + s / 3.5 * 236, lambda u: 190 - (u - lo) / (hi - lo) * 130
        b.append(t(x0 + 46, 22, name, 20, 700, a="start") + t(x0 + 46, 44, unit, 16, 400, SOFT, "start"))
        marks = {0: (-20, 0, 20), 1: (-10, 0, 10), 2: (0, .6, 1)}[k]
        for m in marks:
            dash = k == 2 and m == .6
            b.append(f'<path d="M{x0 + 46} {Y(m):.1f}h236" stroke="{SOFT if dash else LINE}" stroke-width="{1.8 if dash else 1.2}"{" stroke-dasharray=\'7 5\'" if dash else ""}/>' + t(x0 + 38, Y(m) + 5, f"{m:g}", 15, 400, SOFT, "end"))
        if k == 2:
            b.append(t(x0 + 52, Y(.6) - 8, "60 cm rule", 15, 600, SOFT, "start"))
        b.append(line([(X(a), Y(u)) for a, u in zip(ts, ys)], c, 3.4))
        b += [t(X(s), 214, f"{s} s", 15, 400, SOFT) for s in (0, 1, 2, 3)]
        if k < 2:
            b.append(go((x0 + 292, 125), (x0 + 336, 125)))
    b.append(t(314, 100, "add up", 15, 600) + t(664, 82, "× speed,", 15, 600) + t(664, 100, "add up", 15, 600))
    return svg(1000, 222, "".join(b), "Turn rate added up gives heading. Heading times speed, added up, gives sideways distance")


def circuit():
    b = [box(355, 60, 290, 230, "ESP32", ["Runs the swerve estimator", "Stores the ride in flash", "Shows a status page", "Talks to the hub over WiFi"], fill=GREEN, c="#fff", size=26, small=17)]
    left = ((40, "MPU6050 motion sensor", "Turn rate and jolts", "I²C: GPIO21, GPIO22"), (145, "NEO-6M GPS", "Speed and position", "Serial: GPIO16, GPIO17"), (250, "Button", "Bench ride, send ride", "GPIO0"))
    for y, h, s, p in left:
        b.append(box(0, y, 225, 78, h if len(h) < 20 else ["MPU6050 sensor"], s) + go((225, y + 39), (353, y + 39)) + t(289, y + 30, p.split(": ")[-1].split(", ")[0], 15, 600, SOFT))
        if ", " in p:
            b.append(t(289, y + 58, p.split(", ")[1], 15, 600, SOFT))
    right = ((40, "Buzzer", "Beep before a hazard", "GPIO25"), (145, "Alert light", "Same signal, by eye", "GPIO2"), (250, "Hub", "Ride up, warnings down", "WiFi"))
    for y, h, s, p in right:
        b.append(box(775, y, 225, 78, h, s, stroke=GREEN if h != "Hub" else SOFT, dash="7 5" if h == "Hub" else "") + go((647 if h == "Hub" else 645, y + 39), (773, y + 39), both=h == "Hub") + t(709, y + 30, p, 15, 600, SOFT))
    b.append(box(395, 330, 210, 62, "5 V supply", "USB or bike power") + go((500, 330), (500, 292)))
    return svg(1000, 392, "".join(b), "Block diagram of the bike box: sensors on the left feed the ESP32, which drives a buzzer and light and talks to the hub")


def rides():
    grid = []
    for f in sorted(glob.glob(str(ROOT / "demo/sample-rides/*.csv"))):
        rows = [l.strip().split(",") for l in open(f, encoding="utf-8")]
        fix = [(float(r[1]), float(r[3]) * 111319.49) for r in rows if r[0] == "fix"]
        hit = set()
        for r in rows:
            if r[0] == "swerve":
                at = min(fix, key=lambda p: abs(p[0] - float(r[1])))[1]
                hit.add(int(at // 100))
        grid.append(hit)
    counts = [sum(s in g for g in grid) for s in range(8)]
    assert (len(grid), counts) == (24, [5, 7, 6, 0, 11, 3, 0, 1]), counts
    return grid, counts


def matrix():
    grid, counts = rides()
    b, x0, cw, ch, y0 = [], 118, 25, 30, 34
    for j in range(24):
        b.append(t(x0 + j * cw + 11, 22, str(j + 1), 14, 400, SOFT))
    for s in range(8):
        y = y0 + s * (ch + 5)
        hot = s == 4
        if hot:
            b.append(rect(0, y - 4, 1000, ch + 8, CREAM, r=6))
        b.append(t(6, y + 21, f"{s * 100}–{s * 100 + 100} m", 17, 700 if hot else 400, a="start"))
        for j, g in enumerate(grid):
            b.append(rect(x0 + j * cw, y, cw - 3, ch, YELLOW if s in g else "#e3e8e2", r=3))
        b.append(t(790, y + 21, f"{counts[s]} of 24", 17, 700 if hot else 400) + t(905, y + 21, "Inspect" if hot else "No signal", 17, 700 if hot else 400, INK if hot else SOFT))
    b.append(t(6, 22, "Section", 15, 600, SOFT, "start") + t(790, 22, "Swerved", 15, 600, SOFT) + t(905, 22, "Result", 15, 600, SOFT))
    y = y0 + 8 * (ch + 5) + 14
    b.append(rect(x0, y, 20, 18, YELLOW, r=3) + t(x0 + 28, y + 15, "this rider moved 60 cm or more here", 16, 400, a="start") + rect(x0 + 330, y, 20, 18, "#e3e8e2", r=3) + t(x0 + 358, y + 15, "rode straight", 16, 400, a="start"))
    return svg(1000, y + 24, "".join(b), "Grid of 24 simulated riders and 8 road sections. Eleven riders swerve in the 400 to 500 metre section")


def decision():
    b, x = [], 190
    b.append(box(x, 0, 330, 52, "All rides through one section", fill=MIST, stroke=MIST))
    qs = ((92, ["15 or more riders", "to compare?"], "Needs more riders", ["Never shown as “safe”"]),
          (212, ["5 or more extra riders in 100,", "against their own usual rate?"], "No signal", ["Riders do not stand out here"]),
          (332, ["Chance of luck 5% or less,", "after correction?"], "No signal", ["This could be chance"]))
    for i, (y, q, no, why) in enumerate(qs):
        b.append(go((x + 165, y - 40), (x + 165, y - 2)) + (t(x + 178, y - 14, "yes", 16, 700, GREEN, "start") if i else ""))
        b.append(box(x, y, 330, 80, q, stroke=GREEN) + go((x + 330, y + 40), (x + 428, y + 40)) + t(x + 378, y + 31, "no", 16, 700, RED))
        b.append(box(x + 430, y, 300, 80, no, why, stroke=SOFT, fill="#f4f5f2"))
        b.append(f'<circle cx="{x - 60}" cy="{y + 40}" r="25" fill="{GREEN}"/>' + t(x - 60, y + 47, str(i + 1), 21, 700, "#fff"))
    b.append(go((x + 165, 412), (x + 165, 448)) + t(x + 178, 436, "yes", 16, 700, GREEN, "start"))
    b.append(box(x, 450, 330, 66, "Inspect", "Ask an engineer to look", fill=YELLOW, stroke=YELLOW, sc=INK, size=22))
    return svg(1000, 520, "".join(b), "Decision flow: a section is marked inspect only after three checks pass")


def sequence():
    who = (("Rider", 80), ("Bike box", 280), ("Hub", 500), ("Engineer", 710), ("Road team", 910))
    b = [f'<path d="M{x} 46V558" stroke="{LINE}" stroke-width="3"/>' + box(x - 80, 0, 160, 46, n, fill=GREEN, c="#fff") for n, x in who]
    X = dict(who)
    def msg(y, p, q, s, dash=False):
        x1, x2 = X[p], X[q]
        k = 1 if x2 > x1 else -1
        w = len(s) * 8.3 + 14
        m = (x1 + x2) / 2
        return go((x1, y), (x2 - 3 * k, y), dash=dash) + rect(m - w / 2, y - 27, w, 21, "#fff", r=0) + t(m, y - 11, s, 16.5)
    def own(y, p, s, fill=CREAM):
        w = len(s) * 8.4 + 26
        return rect(X[p] - w / 2, y - 18, w, 32, fill, r=8) + t(X[p], y + 4, s, 16.5, 600)
    b += [msg(92, "Rider", "Bike box", "rides as usual"), own(126, "Bike box", "logs each side-step"),
          msg(186, "Bike box", "Hub", "ride file, when parked"), own(222, "Hub", "compares 15 or more riders"),
          msg(282, "Hub", "Engineer", "inspect 400–500 m"), msg(330, "Engineer", "Hub", "“hazard found”, after a visit"),
          msg(378, "Hub", "Bike box", "confirmed places"), msg(426, "Bike box", "Rider", "beep before it"),
          msg(426, "Engineer", "Road team", "asks for repair", True), msg(474, "Road team", "Engineer", "repair done", True),
          msg(510, "Engineer", "Hub", "“repaired”"), own(544, "Hub", "count restarts, warning stops", MIST)]
    return svg(1000, 565, "".join(b), "Sequence from a ride to a repair between rider, bike box, hub, engineer and road team")


def states():
    b = [box(0, 55, 190, 74, "Collecting", "Rides come in", fill=MIST, stroke=MIST), box(330, 55, 190, 74, "Inspect", "Waits for a visit", fill=YELLOW, stroke=YELLOW, sc=INK),
         box(690, 0, 310, 74, "Hazard confirmed", "Riders are warned", fill=GREEN, c="#fff"), box(690, 118, 310, 74, "Nothing found", "Flag closed, no warning", stroke=SOFT)]
    b.append(go((190, 92), (328, 92)) + t(259, 80, "3 checks pass", 16, 600))
    b.append(go((520, 80), (600, 80), (600, 37), (688, 37)) + go((520, 104), (600, 104), (600, 155), (688, 155)))
    b.append(t(612, 27, "visit", 16, 600, a="start") + t(612, 146, "visit", 16, 600, a="start"))
    b.append(go((845, 0), (845, -26), (95, -26), (95, 53)) + rect(320, -40, 300, 28, "#fff", r=0) + t(470, -19, "repaired: count restarts from zero", 16, 600))
    return svg(1000, 238, f'<g transform="translate(0 42)">{"".join(b)}</g>', "States of a road section: collecting, inspect, hazard confirmed or nothing found, then collecting again after repair")


def roads_ab():
    b = []
    for k, (n, riders, y0) in enumerate((("Road A: 100 riders, 33 swerves", 34, 0), ("Road B: 20 riders, 20 swerves", 20, 190))):
        rng = random.Random(7 + k)
        b.append(t(0, y0 + 20, n, 19, 700, a="start") + rect(0, y0 + 32, 1000, 118, ROAD, r=6))
        b += [f'<path d="M{x} {y0 + 32}v118" stroke="#fff" stroke-opacity=".25" stroke-width="1.5"/>' for x in (200, 400, 600, 800)]
        if k:
            b.append(f'<rect x="400" y="{y0 + 32}" width="200" height="118" fill="#fff" opacity=".13"/>')
        for i in range(riders):
            y = y0 + 91 + (rng.uniform(-44, 44) if not k else rng.uniform(-9, 9))
            hit = i % 3 == 0 if not k else True
            c0 = rng.uniform(90, 900) if not k else rng.uniform(475, 520)
            d = (1 if rng.random() > .5 else -1) * (22 if not k else 30)
            if abs(y + d - y0 - 91) > 50:
                d = -d
            pts = [(x, y + (d / (1 + math.exp(-(x - c0) / 14)) if hit else 0)) for x in range(4, 998, 8)]
            b.append(line(pts, YELLOW if hit else "#aab4ae", 2.4 if hit else 1.4, .9 if hit else .5))
    b.append(t(1000, 20, "A busy road. Nothing is flagged", 17, 600, SOFT, "end") + t(1000, 210, "Zone 3 is flagged", 17, 700, GREEN, "end"))
    return svg(1000, 345, "".join(b), "Road A is busy and its swerves are spread out. On Road B every rider swerves at one place")


def false_alarms():
    b = []
    for k, (n, bad) in enumerate((("Counting swerves", 60), ("PathChinh", 2))):
        x0 = k * 260
        b.append(t(x0, 20, n, 19, 700, a="start"))
        for i in range(60):
            b.append(rect(x0 + (i % 12) * 19, 34 + (i // 12) * 19, 16, 16, RED if i < bad else "#d3dcd5", r=3))
        b.append(t(x0, 158, f"{bad} of 60", 26, 700, a="start") + t(x0, 180, "wrongly flagged", 16, 400, SOFT, "start"))
    return svg(490, 188, "".join(b), "On 60 safe simulated roads, counting swerves flagged all 60 and PathChinh flagged 2")


def impact_chain():
    items = (("flag", "Hazard flagged", ["Before a", "serious crash"], "Correct flags"), ("inspect", "Confirmed", ["Engineer visits", "the place"], "Missed hazards"),
             ("repair", "Repaired", ["Road team fixes", "the surface"], "Repair time"), ("notice", "Riders go straight", ["Fewer sudden", "side moves"], "Effect of repair"), ("people", "Fewer hurt", ["The goal. Not", "measured yet"], ""))
    b = []
    for i, (ic, h, sub, m) in enumerate(items):
        x, last = i * 204, i == 4
        b.append(rect(x, 0, 184, 176, GREEN if last else MIST, r=12) + icon(ic, x + 92, 40, 1.7, "#fff" if last else GREEN) + t(x + 92, 92, h, 18.5, 700, "#fff" if last else INK))
        b.append("".join(t(x + 92, 120 + 23 * k, s, 17, 400, "#fff" if last else SOFT) for k, s in enumerate(sub)))
        if i < 4:
            b.append(go((x + 184, 88), (x + 203, 88)) + go((x + 92, 210), (x + 92, 179)) + rect(x + 6, 210, 172, 38, "#fff", YELLOW, r=8, sw=2.4) + t(x + 92, 235, m, 17, 700))
    b.append(t(908, 226, "Yellow: what we", 16, 400, SOFT) + t(908, 246, "measure in the pilot", 16, 400, SOFT))
    return svg(1000, 252, "".join(b), "Chain from a flag to fewer injuries, with four things we measure")


def deaths():
    v = ((2020, 1555), (2021, 1481), (2022, 1856), (2023, 2161), (2024, 2385))
    b = []
    for i, (y, n) in enumerate(v):
        x, h = 14 + i * 104, n / 2385 * 170
        b.append(column(x + 24, 214 - h, 48, h, RED if i == 4 else "#cfa9a3") + t(x + 48, 204 - h, f"{n:,}", 19, 700 if i == 4 else 400) + t(x + 48, 240, str(y), 18, 400, SOFT))
    b.append(f'<path d="M8 214H540" stroke="{SOFT}" stroke-width="1.5"/>')
    return svg(548, 248, "".join(b), "People killed in pothole crashes: 1,555 in 2020, 1,481, 1,856, 2,161, and 2,385 in 2024")


def fixed():
    w = 400
    p = 5036 / 13795
    return svg(w, 110, t(0, 26, "5,036 of 13,795", 27, 700, a="start") + rect(0, 44, w, 24, "#dfe4de", r=6) + rect(0, 44, w * p, 24, GREEN, r=6)
               + t(0, 92, "black spots with a finished long-term fix", 17, 400, SOFT, "start"), "5,036 of 13,795 black spots have a finished long-term fix")


def found():
    tot = {}
    for f in glob.glob(str(ROOT / "results/*/planted.csv")):
        for r in csv.DictReader(open(f, encoding="utf-8")):
            if r["method"] == "matched-v1":
                a = tot.setdefault(int(r["share_percent"]), [0, 0])
                a[0] += int(r["found"]); a[1] += int(r["runs"])
    assert tot[15] == [286, 300] and tot[5] == [26, 300], tot
    b = [f'<path d="M50 {230 - k * 1.7:.1f}H560" stroke="{LINE}" stroke-width="1.2"/>' + t(42, 236 - k * 1.7, f"{k}", 16, 400, SOFT, "end") for k in (0, 50, 100)]
    for i, s in enumerate(sorted(tot)):
        n, m = tot[s]
        h, x = n / m * 170, 70 + i * 100
        b.append(column(x + 16, 230 - h, 50, h, YELLOW if s == 15 else SAGE) + t(x + 41, 220 - h, str(n), 20, 700) + t(x + 41, 257, f"{s}%", 18, 400))
    b.append(t(300, 284, "Riders who swerve at the hazard", 17, 400, SOFT) + t(8, 22, "Hazards found, % of 300 runs (label: count)", 16, 400, SOFT, "start"))
    return svg(570, 290, "".join(b), "Planted hazards found in 300 runs: 26 at 5 percent of riders, 203 at 10, 286 at 15, 300 at 20 and 30")


def noida():
    tr = {}
    for r in csv.DictReader(open(ROOT / "tests/reference/noida/tracks.csv", encoding="utf-8")):
        if r["kind"] == "motorcycle":
            tr.setdefault(r["track"], []).append((float(r["s"]) * 1000, 34 + (1 - float(r["x"])) * 130))
    hit = {r["track"] for r in csv.DictReader(open(ROOT / "tests/reference/noida/observations.csv", encoding="utf-8")) if r["status"] not in ("no_trigger", "uncertain") and "shift" in r["status"]}
    b = [rect(0, 26, 1000, 146, ROAD, r=6)] + [f'<path d="M{x} 26v146" stroke="#fff" stroke-opacity=".25" stroke-width="1.5"/>' for x in (200, 400, 600, 800)]
    for k in sorted(tr, key=lambda k: k in hit):
        b.append(line(tr[k][::3] + tr[k][-1:], YELLOW if k in hit else "#b9c3bd", 3.2 if k in hit else 1.7, 1 if k in hit else .6))
    b += [t(x + 100, 18, f"Zone {i + 1}", 16, 400, SOFT) for i, x in enumerate(range(0, 1000, 200))]
    return svg(1000, 178, "".join(b), f"{len(tr)} real motorcycle paths in Noida. {len(hit)} shifted by 60 cm or more")


def who():
    b = [box(370, 150, 260, 90, "PathChinh hub", "One small program on a laptop", fill=GREEN, c="#fff", size=22)]
    for x, y, ic, h, sub in ((0, 0, "city", "City road department", ["Owns the hub", "Plans the repairs"]), (690, 0, "inspect", "Road engineer", ["Visits each flag", "Confirms or closes it"]),
                             (0, 270, "people", "Delivery riders", ["Carry the box on", "their daily routes"]), (690, 270, "box", "Our team", ["Sets up the boxes", "Trains the engineer"])):
        b.append(rect(x, y, 310, 120, MIST, r=12) + f'<circle cx="{x + 52}" cy="{y + 60}" r="33" fill="#fff"/>' + icon(ic, x + 52, y + 60, 1.7) + t(x + 96, y + 42, h, 18.5, 700, a="start")
                 + "".join(t(x + 96, y + 70 + 23 * i, s, 17, 400, SOFT, "start") for i, s in enumerate(sub)))
    b += [go((310, 60), (430, 60), (430, 148)), go((570, 150), (570, 60), (688, 60), both=True), go((310, 330), (430, 330), (430, 242), both=True), go((688, 330), (570, 330), (570, 242))]
    b += [t(372, 48, "runs", 16, 600), t(630, 48, "flags, visits", 16, 600), t(370, 354, "rides, beeps", 16, 600), t(628, 354, "supports", 16, 600)]
    return svg(1000, 392, "".join(b), "Who does what around the hub: city road department, road engineer, delivery riders and our team")


def cost():
    b, x = [], 0
    for v, n, c, tc in ((381, "ESP32", GREEN, "#fff"), (269, "GPS", "#5e8f7c", "#fff"), (235, "Motion sensor", SAGE, INK), (150, "Small parts*", "#d5ddd6", INK)):
        w = v / 1035 * 1000
        b.append(rect(x + 1, 0, w - 2, 50, c, r=5) + t(x + 14, 33, f"₹{v}", 21, 700, tc, "start") + t(x + 2, 76, n, 17, 600, a="start"))
        x += w
    return svg(1000, 84, "".join(b), "Parts for one bike box: ESP32 381 rupees, GPS 269, motion sensor 235, buzzer and small parts 150")


def gantt():
    b, x0, cw = [], 270, 90
    for w in range(8):
        b.append(t(x0 + w * cw + cw / 2, 20, f"Week {w + 1}", 16, 600, SOFT) + f'<path d="M{x0 + w * cw} 32V312" stroke="{LINE}" stroke-width="1.2"/>')
    b.append(f'<path d="M{x0 + 8 * cw} 32V312" stroke="{LINE}" stroke-width="1.2"/>')
    rows = (("Test", "one bike, closed ground", 0, 2, "8 of 10 swerves found"), ("Survey", "engineer lists hazards", 2, 1, "list sealed first"), ("Ride", "30 volunteers, as usual", 3, 3, "15 riders in most sections"),
            ("Compare", "open the sealed list", 6, 1, "half of flags are real"), ("Repair", "then measure again", 7, 1, "fewer riders swerve"))
    for i, (n, s, a, d, ok) in enumerate(rows):
        y = 40 + i * 55
        b.append(t(0, y + 20, n, 19, 700, a="start") + t(0, y + 41, s, 16, 400, SOFT, "start") + rect(x0 + a * cw + 3, y + 4, d * cw - 6, 36, YELLOW if n == "Ride" else GREEN, r=6))
        left, wide = a + d > 4, len(ok) * 8 + 56
        b.append(rect(x0 + a * cw - 4 - wide if left else x0 + (a + d) * cw + 4, y + 10, wide, 26, "#fff", r=0))
        b.append(t(x0 + a * cw - 8 if left else x0 + (a + d) * cw + 10, y + 28, ("Pass: " + ok), 16, 600, INK, "end" if left else "start"))
    return svg(1000, 316, "".join(b), "Eight-week pilot plan with a pass mark for each step")


def growth():
    b = []
    for x, y, h, head, sub in ((0, 150, 130, "One road", ["30 boxes, one laptop", "Proves the method"]), (345, 80, 200, "One district", ["Riders on daily routes", "Shared city server", "A repair list each week"]),
                               (690, 0, 280, "One state", ["Road cameras that", "already exist", "Districts compared", "New city: add the road", "line, no training"])):
        c, h0 = {0: MIST, 345: "#c4dbcd", 690: GREEN}[x], (h - 46 - 25 * len(sub)) / 2
        tc = "#fff" if x == 690 else INK
        b.append(rect(x, y, 310, h, c, r=12) + t(x + 155, y + h0 + 22, head, 23, 700, tc) + "".join(t(x + 155, y + h0 + 58 + 25 * i, s, 17.5, 400, tc) for i, s in enumerate(sub)))
    b.append(go((310, 215), (343, 215)) + go((655, 180), (688, 180)))
    return svg(1000, 284, "".join(b), "Growth from one road to one district to one state")


def future():
    b = []
    for x, h in ((0, "Where rides come from"), (355, "Where they are compared"), (710, "Who acts on them")):
        b.append(rect(x, 0, 290, 392, "#f4f6f3", r=12) + t(x + 145, 34, h, 19, 700))
    def now(x, y, h, s): return box(x + 18, y, 254, 72, h, s, fill=GREEN, c="#fff")
    def nxt(x, y, h, s): return box(x + 18, y, 254, 72, h, s, dash="7 5")
    b += [now(0, 54, "Bike box", "Runs in a simulator"), nxt(0, 138, "Phone app", "No extra hardware"), nxt(0, 222, "City road cameras", "Live tracks, no new poles"), now(0, 306, "Track files", "Working today"),
          now(355, 54, "Hub on a laptop", "Working today"), nxt(355, 138, "City server", "HTTPS, many roads"), nxt(355, 222, "Weather and time", "Rain, night, season"), nxt(355, 306, "Second detector", "For slow drifts"),
          now(710, 54, "Engineer page", "Working today"), nxt(710, 138, "District dashboard", "All roads on one map"), nxt(710, 222, "Repair tickets", "Straight to the road team"), nxt(710, 306, "Map warnings", "Confirmed places only")]
    b.append(go((290, 196), (353, 196)) + go((645, 196), (708, 196)))
    b.append(rect(250, 408, 34, 22, GREEN, r=5) + t(294, 425, "built", 17, 600, a="start") + rect(400, 408, 34, 22, "#fff", GREEN, r=5, dash="6 4") + t(444, 425, "planned, not built yet", 17, 600, a="start"))
    return svg(1000, 436, "".join(b), "Future system: what is built now and what is planned")


def roadmap():
    b = [go((10, 40), (990, 40), w=4, c=GREEN)]
    for i, (d, h, s) in enumerate((("Now", "Working PoC", ["Software works. Box", "code in a simulator"]), ("Jan 2027", "First box", ["Bench test, then one", "bike, closed ground"]), ("Feb to Apr", "Pilot", ["8 weeks. We publish", "the result either way"]),
                                   ("May to Aug", "Repair and repeat", ["Measure after repair,", "ride in rain and at night"]), ("After that", "Second city", ["Only if half our flags", "were real hazards"]))):
        x = 98 + i * 201
        b.append(f'<circle cx="{x}" cy="40" r="15" fill="{YELLOW if i == 0 else GREEN}" stroke="#fff" stroke-width="4"/>' + t(x, 84, d, 17, 600, SOFT) + t(x, 110, h, 20, 700) + "".join(t(x, 136 + 22 * k, q, 16, 400, SOFT) for k, q in enumerate(s)))
    return svg(1000, 166, "".join(b), "Roadmap from the working proof of concept to a second city")


ALL = {f.__name__: f for f in (cover, before_after, share, hidden_timeline, hours, scene, steps, architecture, signals, circuit, matrix, decision, sequence, states,
                               roads_ab, false_alarms, impact_chain, deaths, fixed, found, noida, who, cost, gantt, growth, future, roadmap)}
