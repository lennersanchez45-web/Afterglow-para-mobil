#!/bin/bash
# bench.sh [scale=.67] [scenes...]   graphics time per pass, without a browser. SH=<folder of shaders> tries others than the built-in ones, SIZE= the output size.
cd "$(dirname "$0")/../.."; S=${1:-.67}; shift; B=${BIN:-./target/release/afterglow-shot}; [ $# = 0 ] && set -- garage coast rain pass
[ -n "$SH" ] && export WGSL=$SH
for n in "$@"; do case $n in garage) e="GARAGE=0 X=1"; a="coast 0";; coast) e="X=1"; a="coast 12";; rain) e="WEATHER=rain SMOKE=1"; a="city 24";; pass) e="PLAN=tools/runs/pass-22-nocturne.plan SMOKE=1"; a="pass 20";; bridge) e="X=1"; a="bridge 12";; esac
  o=$(env $e SCALE=$S BENCH=ultra ${T:-PROF=1} $B /dev/null $a 0 ${SIZE:-3024x1722} 22 - - 5 2>&1 </dev/null); echo "-- $n @$S  $(grep '^total' <<<"$o" | tr -s ' ')"; grep -E '^gpu|panic|rror' <<<"$o" | cut -c1-${W:-420}; done
