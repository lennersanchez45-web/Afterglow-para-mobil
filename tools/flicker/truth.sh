#!/bin/bash
# truth.sh SHADERS scenes: drawn at 6048x3440 with the clean settings, shrunk to the game's size -> fl/truth_SCENE.mp4. SHADERS: a set made by mk.sh, or "now"
cd "$(dirname "$0")/../.."; S=${WORK:-$PWD/target/flicker}; mkdir -p $S/fl $S/sr $S/ws; ws=$1; shift
for n in "$@"; do read -r _ r t s e < <(grep "^$n " tools/flicker/scenes.txt); ev=(X=1); [ -n "$e" ] && IFS=+ read -ra ev <<<"$e"
 env "${ev[@]}" FINE=1 SCALE=1 WGSL=$S/ws/$ws RATE=420M HALF=1 WARM=30 ${BIN:-./target/release/afterglow-shot} $S/fl/truth_$n.mp4 $r $t ${SECS:-0.7} 6048x3440 $s - - 5 2>&1 </dev/null | grep -iE "panic|error"
done
