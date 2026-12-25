#!/bin/sh
# KiCad's own checks. Fails if either one finds anything, warnings included.
cd "$(dirname "$0")/.."
[ -d "/c/Program Files/KiCad/10.0/bin" ] && PATH="/c/Program Files/KiCad/10.0/bin:$PATH" && export PATH
N=PathChinh_RiderNode
bad=0
kicad-cli sch erc --severity-all --exit-code-violations -o "${TMPDIR:-/tmp}/erc.rpt" $N.kicad_sch || bad=1
cat "${TMPDIR:-/tmp}/erc.rpt"
kicad-cli pcb drc --severity-all --schematic-parity --exit-code-violations -o "${TMPDIR:-/tmp}/drc.rpt" $N.kicad_pcb || bad=1
cat "${TMPDIR:-/tmp}/drc.rpt"
exit $bad
