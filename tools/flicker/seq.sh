#!/bin/bash
# seq.sh OUT scene "w:h:x:y" tags... : four consecutive frames across, one row per film
cd "$(dirname "$0")/../.."; S=${WORK:-$PWD/target/flicker}; mkdir -p $S/fl $S/sr $S/ws; cd $S; o=$1; s=$2; c=$3; shift 3; i=0; a=(); f=""
for t in "$@"; do a+=(-ss ${T0:-0.5} -i fl/${t}_$s.mp4); f+="[$i]crop=$c,select='lt(n\,4)',scale=iw*${Z:-2}:-1:flags=neighbor,tile=4x1:padding=6[r$i];"; i=$((i+1)); done
l=""; for((k=0;k<i;k++)); do l+="[r$k]"; done; ffmpeg -nostdin -v error -y "${a[@]}" -filter_complex "$f${l}vstack=$i" -frames:v 1 -update 1 sr/$o.png
