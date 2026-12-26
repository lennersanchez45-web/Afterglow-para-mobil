#!/bin/bash
# same.sh BEFORE-binary [scenes]   draws the same frames with an older recorder and the current one and says how far apart they are
cd "$(dirname "$0")/../.."; A=$1; shift; O=target/speed/same; mkdir -p $O; [ $# = 0 ] && set -- garage coast rain pass bridge fire
PY=$(ls /Applications/Blender.app/Contents/Resources/*/python/bin/python3* | head -1)
one(){ case $2 in garage) e="GARAGE=0,0,4 HALL=5,35,8,6,32"; a="coast 0 0";; coast) e="X=1"; a="coast 12 0";; rain) e="WEATHER=rain"; a="city 24 0";; pass) e="PLAN=tools/runs/pass-22-nocturne.plan"; a="pass 22 0";; bridge) e="X=1"; a="bridge 12 0";; fire) e="PLAN=tools/runs/pass-22-nocturne.plan FIRE=1"; a="pass 27 0";; dusk) e="SUN=.05"; a="coast 20 0";; esac
  env $e SCALE=${SCALE:-1} WARM=50 $3 $O/$2-$1.png $a ${SIZE:-1512x860} 22 - - 5 2>&1 </dev/null | grep -iE 'panic|error'; }
for n in "$@"; do [ -n "$KEEP" ] && [ -f $O/$n-a.png ] || one a $n $A; one b $n ${NEW:-./target/release/afterglow-shot}; done
$PY -I tools/speed/same.py $O "$@"
