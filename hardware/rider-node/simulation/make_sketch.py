"""Join the firmware into one file, sketch.ino, for pasting into Wokwi. Run after changing the firmware."""
from pathlib import Path

HERE = Path(__file__).parent
SOURCE = HERE.parent / "firmware/pathchinh_node"
text = (SOURCE / "pathchinh_node.ino").read_text(encoding="utf8")
start, end = text.index('#if __has_include("credentials.h")'), text.index('#include "swerve.h"')
settings = (SOURCE / "credentials.example.h").read_text(encoding="utf8").split("#pragma once\n")[1]
settings = settings.replace('#define WIFI_SSID ""  ', '#define WIFI_SSID "Wokwi-GUEST"').replace('"node-01"', '"wokwi-01"')
estimator = (SOURCE / "swerve.h").read_text(encoding="utf8").replace("#pragma once\n", "")
text = text[:start] + settings + "\n" + estimator + text[end:].replace('#include "swerve.h"\n', "")
(HERE / "sketch.ino").write_text("// Made by make_sketch.py from ../firmware. Do not edit here.\n" + text, encoding="utf8", newline="\n")
