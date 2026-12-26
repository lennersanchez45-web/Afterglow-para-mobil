#!/bin/bash
# even.sh SCENE...   how evenly the work is spread: mean time of every fourth frame, the usual frame, and what the slowest tenth spend it on
cd "$(dirname "$0")/../.."; B=${BIN:-./target/release/afterglow-shot}
for n in "$@"; do case $n in garage) e="GARAGE=0"; a="coast 0";; coast) e="X=1"; a="coast 12";; rain) e="WEATHER=rain SMOKE=1"; a="city 24";; pass) e="PLAN=tools/runs/pass-22-nocturne.plan SMOKE=1"; a="pass 20";; bridge) e="X=1"; a="bridge 12";; esac
  echo "-- $n"; for m in FLIGHT PROF; do env $e SCALE=${S:-1} BENCH=ultra $m=1 N=${N:-220} $B /dev/null $a 0 ${SIZE:-2654x1490} 22 - - 5 2>&1 </dev/null | grep -E "$([ $m = FLIGHT ] && echo '^by turn|^total|^Stats' || echo '^gpu|^slowest')" | cut -c1-${W:-420}; done; done
