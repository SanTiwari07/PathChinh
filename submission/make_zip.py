"""Make dist/PathChinh.zip from the committed files plus the ready-made Windows program."""
import subprocess, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXE = ROOT / "target/release/pathchinh.exe"
if subprocess.run(["git", "status", "--porcelain"], cwd=ROOT, capture_output=True, text=True).stdout.strip():
    raise SystemExit("Commit your changes first. The ZIP holds committed files only.")
subprocess.run(["cargo", "build", "--release"], cwd=ROOT, check=True)
out = ROOT / "dist/PathChinh.zip"
out.parent.mkdir(exist_ok=True)
subprocess.run(["git", "-c", "core.autocrlf=false", "archive", "--format=zip", "--prefix=PathChinh/", "-o", out, "HEAD"], cwd=ROOT, check=True)
START = """@echo off
cd /d "%~dp0"
echo PathChinh hub. Open the engineer link below, then add the files in examples\\rides.
echo.
"%~dp0pathchinh.exe" serve
pause
"""
with zipfile.ZipFile(out, "a", zipfile.ZIP_DEFLATED) as z:
    z.write(EXE, "PathChinh/pathchinh.exe")
    z.writestr("PathChinh/start-hub.bat", START.replace("\n", "\r\n"))
with zipfile.ZipFile(out) as z:
    assert z.testzip() is None
    print(f"{out}  {out.stat().st_size / 1e6:.1f} MB, {len(z.namelist())} entries")
