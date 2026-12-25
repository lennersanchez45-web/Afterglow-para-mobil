#!/bin/bash
# Distance versions of scenery, obstacles and roadside buildings, made from the full models in world, nature and props.agp.
cd "$(dirname "$0")/.." || exit 1
B=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}; L(){ $B -b --factory-startup --python-exit-code 1 -P tools/blender/lod.py -- "$@" 2>&1 | grep -E "LOD|rror"; }
L assets/nature_l.agp assets/nature.agp cliff_a:900 cliff_b:900 rock_a:260 rock_b:260 rock_c:180 &
L assets/props_l.agp assets/props.agp cone:160 drum:300 barrier_r:360 barrier_w:360 board_r:600 board_l:600 triangle:180 &
L assets/towers_l.agp assets/world.agp villa0:500 villa1:500 pavilion:500 sign0:360 sign1:360 sign2:360 sign3:360 gantry:500 lantern:180 portal:900 ship:1300 stack:300 & wait
