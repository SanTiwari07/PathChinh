"""Make dist/PathChinh-PoC.zip: the committed files, sorted into clear folders for a reviewer.

    PathChinh/  START-HERE.txt  README.md  LICENSE
                demo/  software/  hardware/  results/  docs/  submission/

Links and commands in the Markdown files are rewritten to match, and the build stops if a link is broken.
Files that a reviewer does not need (planning notes, old drafts, editing sources) stay on GitHub only."""
import io, posixpath, re, subprocess, tarfile, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dist/PathChinh-PoC.zip"
GITHUB = "https://github.com/SanTiwari07/PathChinh"
VIDEO = "https://drive.google.com/file/d/1Q6tqXu3xvljrSMaBh_DOL3H36gjYQQhk/view?usp=sharing"

SOFTWARE = ("crates", "web", "ui", "contracts", "tests", "examples", "reference",
            "Cargo.toml", "Cargo.lock", "rustfmt.toml", "PathChinh.html")
SUBMIT = ("submission/PathChinh-idea-document.pdf", "submission/PathChinh-pitch-deck.pdf")
# Papers and pages of the first draft. The Rust tests need only the code and the CSV files.
LEFT_OUT = ("reference/ANALYSIS.md", "reference/TESTS.txt", "reference/baseline.html", "reference/planner")


def place(path):
    """Where a repository file or folder goes in the ZIP. None means it stays on GitHub only."""
    top = path.split("/")[0]
    if path.startswith(LEFT_OUT) or posixpath.basename(path) == ".gitignore":
        return None
    if top == "reference" and path.endswith((".html", ".pdf")):
        return None
    if path in ("README.md", "LICENSE") or path in SUBMIT or path == "submission" or top in ("docs", "results"):
        return path
    if top in SOFTWARE:
        return "software/" + path
    if path.startswith("hardware/rider-node"):
        return "hardware" + path[len("hardware/rider-node"):]
    return None


def relink(text, path):
    """Point every relative link in a Markdown file at the new place of its target."""
    here = posixpath.dirname(place(path))

    def new(link):
        if re.match(r"[a-z]+:|#", link):
            return link
        target, mark, anchor = link.partition("#")
        old = posixpath.normpath(posixpath.join(posixpath.dirname(path), target))
        goal = "demo/PathChinh.html" if old == "PathChinh.html" else place(old)
        if goal is None:
            return f"{GITHUB}/blob/main/{old}{mark}{anchor}"
        return posixpath.relpath(goal, here or ".") + mark + anchor

    text = re.sub(r"\]\(([^)\s]+)\)", lambda m: f"]({new(m[1])})", text)
    return re.sub(r'\b(src|href)="([^"]+)"', lambda m: f'{m[1]}="{new(m[2])}"', text)


def swap(text, pairs):
    for old, fresh in pairs:
        assert text.count(old) == 1, f"Expected once, found {text.count(old)} times: {old}"
        text = text.replace(old, fresh)
    return text


FOLDERS = """## What is in this ZIP

| Folder | Contents |
|---|---|
| [`demo/`](demo) | The app in one file, a starter for the engineer page, and 24 sample rides |
| [`software/`](software) | Source code in Rust and React, tests, and sample data |
| [`hardware/`](hardware) | Rider node: firmware, circuit, PCB files, parts list, simulation and photos |
| [`results/`](results) | Output of every test on real traffic, and the predictions we wrote first |
| [`docs/`](docs) | Method, results, impact, pilot plan, architecture and sources |
| [`submission/`](submission) | Idea document and pitch deck |

"""

README = [
    ("## Contents\n", FOLDERS + "## Contents\n"),
    ("To use it without internet, download [`PathChinh.html`](demo/PathChinh.html) and open it in any modern browser.",
     "To use it without internet, open [`demo/PathChinh.html`](demo/PathChinh.html) in any modern browser."),
    ("### C. Run the full system\n",
     "### C. Run the full system\n\n**On Windows, nothing to install:** double-click [`demo/start-engineer-page.bat`](demo/start-engineer-page.bat), "
     "open the engineer link it prints, and add the files in [`demo/sample-rides`](demo/sample-rides). To build it yourself:\n"),
    ("**2. Get the code and build it:**", "**2. Open a terminal in this folder and build the code:**"),
    (f"git clone {GITHUB}.git\ncd PathChinh\ncargo build", "cd software\ncargo build"),
    ("run `./target/release/pathchinh serve` from the main folder to start the hub alone. "
     "The submission ZIP includes a ready-made Windows program, so Rust is not needed there.",
     "run `./target/release/pathchinh serve` from the `software` folder to start the hub alone."),
    ("run this from the main folder. It uses", "run this from the `software` folder. It uses"),
    ("start the hub with `./target/release/pathchinh serve --host 0.0.0.0`.",
     "start the hub from the `software` folder with `./target/release/pathchinh serve --host 0.0.0.0`."),
    ("```bash\ncargo test ", "```bash\ncd software\ncargo test "),
]

START = f"""PATHCHINH
Riders steer around danger. We find where.

Road Safety Innovation Challenge and Hackathon 2027, CoERS, IIT Madras
Theme 02: Protecting Two-Wheeler Riders and Pedestrians
Shambhavi Patil and Sanskar Tiwari, Pune Institute of Computer Technology


FIRST: extract the whole ZIP. Do not run files from inside it.


SEE IT IN ONE MINUTE
  Open  demo/PathChinh.html  in a browser. Nothing to install, no internet needed.

RUN THE FULL SYSTEM (Windows, nothing to install)
  1. Double-click  demo/start-engineer-page.bat
     Windows may warn that the program is unsigned. If so: More info, Run anyway.
  2. Open the engineer link that it prints.
  3. Choose "Add ride files" and select every file in  demo/sample-rides
  4. The section from 400 to 500 m stands out. Click it and record a visit.
  The sample rides are simulated.

WHAT IS IN EACH FOLDER
  demo/         The app, a starter for the engineer page, sample rides
  software/     Source code, tests and sample data
  hardware/     Firmware, circuit, PCB files, parts list, simulation, photos
  results/      Output of every test on real traffic
  docs/         Method, results, impact, pilot plan, sources
  submission/   Idea document and pitch deck

READ NEXT
  README.md covers all eight required sections. It is easier to read online:
  {GITHUB}

LINKS
  Demo video   {VIDEO}
  Live demo    https://path-chinh.vercel.app/
  Simulator    https://wokwi.com/projects/484359004953500673

NOT DONE YET
  The circuit board has not been made, and the box has not been on a moving bike.
"""

BAT = """@echo off
title PathChinh hub
cd /d "%~dp0"
if not exist "..\\software\\pathchinh.exe" (
  echo Please extract the whole ZIP first, then run this file again.
  pause
  exit /b 1
)
echo PathChinh hub
echo Open the engineer link below, then add the files in the sample-rides folder.
echo Close this window to stop.
echo.
"..\\software\\pathchinh.exe" serve
pause
"""


def build():
    if subprocess.run(["git", "status", "--porcelain"], cwd=ROOT, capture_output=True, text=True).stdout.strip():
        raise SystemExit("Commit your changes first. The ZIP holds committed files only.")
    subprocess.run(["cargo", "build", "--release"], cwd=ROOT, check=True)
    tar = subprocess.run(["git", "-c", "core.autocrlf=false", "archive", "HEAD"], cwd=ROOT, capture_output=True, check=True).stdout

    files = {}
    with tarfile.open(fileobj=io.BytesIO(tar)) as t:
        for item in t:
            if not item.isfile() or place(item.name) is None:
                continue
            data = t.extractfile(item).read()
            if item.name.endswith(".md"):
                text = relink(data.decode(), item.name)
                if item.name == "README.md":
                    text = swap(text, README)
                if item.name == "hardware/rider-node/TESTING.md":
                    text = swap(text, [("cd hardware/rider-node/host-tests", "cd hardware/host-tests")])
                if item.name == "README.md" or item.name.startswith("docs/"):
                    text = re.sub(r"`(crates|web|ui|examples|reference)/", r"`software/\1/", text)
                    text = text.replace("`hardware/rider-node", "`hardware")
                data = text.encode()
            files[place(item.name)] = data
    files["demo/PathChinh.html"] = files["software/PathChinh.html"]
    for name in [n for n in files if n.startswith("software/examples/rides/")]:
        files["demo/sample-rides/" + posixpath.basename(name)] = files[name]
    files["demo/start-engineer-page.bat"] = BAT.replace("\n", "\r\n").encode()
    files["software/pathchinh.exe"] = (ROOT / "target/release/pathchinh.exe").read_bytes()
    files["START-HERE.txt"] = START.replace("\n", "\r\n").encode()

    folders = {posixpath.dirname(n)[:i] for n in files for i in range(len(posixpath.dirname(n)) + 1)}
    for name in [n for n in files if n.endswith(".md")]:
        for link in re.findall(r'\]\(([^)\s]+)\)|\b(?:src|href)="([^"]+)"', files[name].decode()):
            link = (link[0] or link[1]).partition("#")[0]
            if link and not re.match(r"[a-z]+:", link):
                goal = posixpath.normpath(posixpath.join(posixpath.dirname(name), link))
                assert goal in files or goal in folders, f"Broken link in {name}: {link}"

    OUT.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name in sorted(files):
            z.writestr("PathChinh/" + name, files[name])
    with zipfile.ZipFile(OUT) as z:
        assert z.testzip() is None
    print(f"{OUT}  {OUT.stat().st_size / 1e6:.1f} MB, {len(files)} files, every link checked")


build()
