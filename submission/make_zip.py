"""Make dist/PathChinh-PoC.zip for reviewers: the committed files, plus START-HERE.txt and the Windows program.

Same folders as the repository. Files a reviewer does not need (planning notes, first drafts, editing sources,
the 23 MB animated deck) stay on GitHub, and links to them point there. The build stops if a link is broken."""
import io, posixpath, re, subprocess, tarfile, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dist/PathChinh-PoC.zip"
GITHUB = "https://github.com/SanTiwari07/PathChinh"
VIDEO = "https://drive.google.com/file/d/1Q6tqXu3xvljrSMaBh_DOL3H36gjYQQhk/view?usp=sharing"

LEFT_OUT = re.compile(r"""
    (.*/)?\.(git.*|rustfmt\.toml)(/|$)
  | docs/planning(/|$)
  | tests/reference/(first-draft(/|$) | .*\.html)
  | submission/(README\.md | make_zip\.py | idea(/|$) | .*\.pptx)
  | web/vercel\.json
""", re.X)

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
  crates/       Analysis tool and hub, in Rust
  web/          Review page and engineer page, in React
  hardware/     Firmware, circuit, PCB files, parts list, simulation, photos
  tests/        Browser and system tests, and the Python answer key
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
CLONE = f"**2. Get the code and build it:**\n\n```bash\ngit clone {GITHUB}.git\ncd PathChinh\n"
LOCAL = "**2. Open a terminal in this folder and build the code:**\n\n```bash\n"
LINK = re.compile(r'(\]\(|\b(?:src|href)=")([^)"\s]+)')


def main():
    if subprocess.run(["git", "status", "--porcelain"], cwd=ROOT, capture_output=True, text=True).stdout.strip():
        raise SystemExit("Commit your changes first. The ZIP holds committed files only.")
    subprocess.run(["cargo", "build", "--release"], cwd=ROOT, check=True)
    tar = subprocess.run(["git", "-c", "core.autocrlf=false", "archive", "HEAD"], cwd=ROOT, capture_output=True, check=True).stdout
    with tarfile.open(fileobj=io.BytesIO(tar)) as t:
        everything = {i.name: t.extractfile(i).read() for i in t if i.isfile()}
    files = {n: d for n, d in everything.items() if not LEFT_OUT.match(n)}
    files["demo/pathchinh.exe"] = (ROOT / "target/release/pathchinh.exe").read_bytes()
    files["START-HERE.txt"] = START.replace("\n", "\r\n").encode()

    def exists(path, names):
        return path in names or any(n.startswith(path + "/") for n in names)

    for name in [n for n in files if n.endswith(".md")]:
        def check(match):
            link = match[2]
            if re.match(r"[a-z]+:|#", link):
                return match[0]
            target, mark, anchor = link.partition("#")
            goal = posixpath.normpath(posixpath.join(posixpath.dirname(name), target))
            if exists(goal, files):
                return match[0]
            assert exists(goal, everything), f"Broken link in {name}: {link}"
            return f"{match[1]}{GITHUB}/blob/main/{goal}{mark}{anchor}"

        text = LINK.sub(check, files[name].decode())
        if name == "README.md":
            assert text.count(CLONE) == 1, "The clone step in README.md has changed"
            text = text.replace(CLONE, LOCAL)
        files[name] = text.encode()

    OUT.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name in sorted(files):
            z.writestr("PathChinh/" + name, files[name])
    with zipfile.ZipFile(OUT) as z:
        assert z.testzip() is None
    print(f"{OUT}  {OUT.stat().st_size / 1e6:.1f} MB, {len(files)} files, every link checked")


main()
