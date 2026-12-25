"""End-to-end check of the hub: nodes upload, an engineer decides, riders get the caution.

    cargo build --release
    python tests/hub.py [folder for screenshots]
"""
import json, subprocess, sys, tempfile, urllib.error, urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
EXE = next(p for p in (ROOT / "target/release/pathchinh.exe", ROOT / "target/release/pathchinh") if p.exists())
SHOTS = Path(sys.argv[1]) if len(sys.argv) > 1 else None
URL, KEY = "http://127.0.0.1:8099", "test-engineer-key"
RIDES = sorted((ROOT / "demo/sample-rides").glob("*.csv"))
passed = 0


def check(ok, what):
    global passed
    if not ok:
        raise SystemExit(f"FAIL {what}")
    passed += 1
    print("ok  ", what)


def call(path, key=None, body=None, kind="text/csv"):
    request = urllib.request.Request(URL + path, body.encode() if body is not None else None)
    if body is not None:
        request.add_header("Content-Type", kind)
    if key:
        request.add_header("Authorization", "Bearer " + key)
    try:
        with urllib.request.urlopen(request) as r:
            return r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()


def start(data):
    p = subprocess.Popen([EXE, "serve", "--port", "8099", "--data", data, "--key", KEY], cwd=ROOT, stdout=subprocess.PIPE, text=True, encoding="utf8")
    for line in p.stdout:
        if line.startswith("Key for nodes"):
            node = line.split()[-1]
        if line.startswith("Press"):
            return p, node


def decide(section, outcome, key=KEY):
    return call("/api/decisions", key, json.dumps({"section": section, "outcome": outcome, "by": "Test", "note": "Test"}), "application/json")


with tempfile.TemporaryDirectory() as data, sync_playwright() as play:
    server, node_key = start(data)
    try:
        ride = RIDES[0].read_text()
        check(call("/api/state")[0] == 401 and call("/api/rides", "wrong", ride)[0] == 401, "no key, no access")
        check(call("/api/rides", node_key, "hello")[0] == 400, "a damaged ride is refused")
        check(call("/api/rides", node_key, ride.replace(",0.1.0,1", ",0.1.0,0", 1))[0] == 422, "a real ride cannot join a simulated road")
        check(call("/api/rides", node_key, ride)[0] == 201, "a node can send a ride")
        again = call("/api/rides", node_key, ride)
        check(again[0] == 200 and not json.loads(again[1])["new"], "sending it twice counts once")
        check(decide(5, "hazard", node_key)[0] == 401, "a node cannot confirm a hazard")
        check(decide(5, "hazard")[0] == 409, "one ride is not enough to confirm")

        browser = play.chromium.launch(channel="chrome")
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        problems = []
        page.on("pageerror", lambda e: problems.append(str(e)))
        page.on("console", lambda m: m.type == "error" and problems.append(m.text))
        page.goto(f"{URL}/#{KEY}")
        page.get_by_role("heading", name="Collecting rides").wait_for()
        check(KEY not in page.url, "the key leaves the address bar")
        page.set_input_files("#files", [str(p) for p in RIDES])
        page.get_by_role("heading", name="One section stands out").wait_for()
        check("23 added. 1 already here." in page.inner_text("#status"), "24 rides give 24 riders")
        page.locator('[data-pick="4"]').click()
        check(page.locator("#answer").count() == 0, "a quiet section offers nothing to confirm")
        page.locator('[data-pick="5"]').click()
        if SHOTS:
            page.screenshot(path=SHOTS / "hub-flagged.png", full_page=True)
        check(call("/api/cautions")[1] == "", "riders are not warned before a site visit")
        page.fill("#by", "Demo engineer")
        page.fill("#note", "Simulated visit: broken edge <b>40 cm</b> wide on the left.")
        page.get_by_role("button", name="Save visit").click()
        page.locator(".note", has_text="Hazard confirmed by Demo engineer").wait_for()
        check("<b>40 cm</b>" in page.inner_text(".note"), "typed text is shown as text")
        lat, lon = map(float, call("/api/cautions")[1].split(","))
        check(lat == 0 and abs(lon * 111194.93 - 440) < 15, f"the caution lands within 15 m of the hazard ({lon * 111194.93:.0f} m, truth 440 m)")
        if SHOTS:
            page.screenshot(path=SHOTS / "hub-confirmed.png", full_page=True)

        server.kill(), server.wait()
        server, _ = start(data)
        check(call("/api/cautions")[1] != "", "the decision survives a restart")

        page.reload()
        page.locator('[data-pick="5"]').click()
        page.fill("#by", "Demo engineer")
        page.fill("#note", "Simulated repair.")
        page.get_by_role("button", name="Save").click()
        page.locator(".note", has_text="Repaired by Demo engineer").wait_for()
        state = json.loads(call("/api/state", KEY)[1])
        check(call("/api/cautions")[1] == "" and state["sections"][4]["riders"] == 0, "a repair ends the warning and restarts the count")
        check(state["sections"][3]["riders"] == 24, "other sections keep their riders")
        page.set_viewport_size({"width": 390, "height": 844})
        check(page.evaluate("document.documentElement.scrollWidth") <= 390, "fits a 390 px phone")
        if SHOTS:
            page.screenshot(path=SHOTS / "hub-phone.png", full_page=True)
        check(not problems, f"no browser errors {problems}")
        browser.close()
    finally:
        server.kill()
        server.wait()
print(f"{passed} checks passed")
