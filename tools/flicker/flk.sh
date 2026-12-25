#!/bin/bash
# flk.sh BIN TAG [scale]  -> fl/TAG_name.mp4 for each scene in scenes.txt (ONLY="city rain" for some): one second at the browser's size
cd "$(dirname "$0")/../.."; S=${WORK:-$PWD/target/flicker}; mkdir -p $S/fl $S/sr $S/ws; B=$1; T=$2; SC=${3:-.6}
while read -r n r t s e; do [ -n "$ONLY" ] && [[ " $ONLY " != *" $n "* ]] && continue; ev=(X=1); [ -n "$e" ] && IFS=+ read -ra ev <<<"$e"
 sun=; for z in "${ev[@]}"; do case $z in SUN=*) sun=${z#SUN=};; esac; done; env "${ev[@]}" SCALE=$SC RATE=${RT:-420M} WARM=${W:-30} $B $S/fl/${T}_$n.mp4 $r $t ${SECS:-0.8} 3024x1720 $s ${sun:--} - 5 2>&1 </dev/null | grep -iE "panic|error"
done < tools/flicker/scenes.txt
