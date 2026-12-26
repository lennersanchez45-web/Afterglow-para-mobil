#!/bin/bash
# Rebuild the driver: tools/build_driver.sh [sim] . "sim" also sits the suit down again. Writes assets/driver.agp and texture layers 13-15 of assets/tex.agt; working files in target/driver.
cd "$(dirname "$0")/.." || exit 1
B=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}; PY=$(ls /Applications/Blender.app/Contents/Resources/*/python/bin/python3* | head -1); T=target/driver; O=$T/bake; mkdir -p $O; run() { $B -b --factory-startup --python-exit-code 1 -P tools/blender/$1 -- "${@:2}"; }
if [ "$1" = sim ] || [ ! -f $T/suit/suit.npz ]; then run dsuit.py $T/suit > $O/suit.txt 2>&1 & $PY tools/blender/dhand.py -- $T/hand & wait; fi
for k in 0 1 2; do run driver.py page $k $O > $O/log$k.txt 2>&1 & done; wait; grep -hE 'PAGE|rror|line ' $O/log*.txt
run driver.py join $O $O 2>&1 | grep -E 'MESH|BONES|LOOPS|rror|line '
$PY tools/blender/pack.py assets/driver.agp $O/driver.part
$PY tools/blender/dtex.py $O assets/tex.agt
