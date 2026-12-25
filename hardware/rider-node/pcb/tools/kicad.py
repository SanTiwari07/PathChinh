"""Find KiCad 10 on Windows or Linux."""
import pathlib
import shutil

WINDOWS = pathlib.Path("C:/Program Files/KiCad/10.0")
SHARE = WINDOWS / "share/kicad" if WINDOWS.exists() else pathlib.Path("/usr/share/kicad")
CLI = str(WINDOWS / "bin/kicad-cli.exe") if WINDOWS.exists() else shutil.which("kicad-cli")
