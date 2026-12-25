#!/bin/sh
# Rebuild the board from the scripts, check it and export the files a PCB maker needs.
# Needs KiCad 10, for example the kicad/kicad:10.0-full container.
set -e
cd "$(dirname "$0")/.."
[ -d "/c/Program Files/KiCad/10.0/bin" ] && PATH="/c/Program Files/KiCad/10.0/bin:$PATH" && export PATH
PY=python3
[ -d "/c/Program Files/KiCad/10.0" ] && PY="/c/Program Files/KiCad/10.0/bin/python.exe"
"$PY" tools/make_schematic.py
"$PY" tools/make_board.py
sh tools/check.sh
N=PathChinh_RiderNode
rm -rf fabrication/gerbers && mkdir -p fabrication/gerbers
kicad-cli pcb export gerbers -o fabrication/gerbers/ -l F.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts $N.kicad_pcb
kicad-cli pcb export drill -o fabrication/gerbers/ --excellon-separate-th $N.kicad_pcb
(cd fabrication/gerbers && "$PY" -m zipfile -c ../${N}_gerbers.zip *)
rm -r fabrication/gerbers
kicad-cli sch export pdf -o fabrication/${N}_schematic.pdf $N.kicad_sch
kicad-cli sch export bom -o fabrication/${N}_BOM.csv --fields 'Reference,${QUANTITY},Value,Description,Footprint' --labels 'Ref,Qty,Value,Part,Footprint' --group-by Value,Footprint --ref-range-delimiter '' $N.kicad_sch
kicad-cli pcb render --use-board-stackup-colors -o fabrication/board_top.png --side top --quality basic --zoom 1.35 --background transparent -w 1800 --height 1200 $N.kicad_pcb
kicad-cli pcb render --use-board-stackup-colors -o fabrication/board_bottom.png --side bottom --quality basic --zoom 1.35 --background transparent -w 1800 --height 1200 $N.kicad_pcb
kicad-cli pcb render --use-board-stackup-colors -o fabrication/board_angle.png --side top --rotate "-50,0,20" --perspective --zoom 1.1 --floor --quality high --background opaque -w 1800 --height 1200 $N.kicad_pcb
# board_assembled.png shows the board with its modules. It needs Blender 5, so it is made only where Blender is on the PATH.
if command -v blender >/dev/null; then
  kicad-cli pcb export glb -f --subst-models --include-tracks --include-pads --include-zones --include-silkscreen --include-soldermask --user-origin 99x81mm -o fabrication/board.glb $N.kicad_pcb
  blender -b -P tools/render_assembled.py -- fabrication/board.glb fabrication/board_assembled.png 256
  rm fabrication/board.glb
fi
