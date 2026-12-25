#!/bin/bash
# mix.sh <car> <region> [secs]: loudness of the car alone, the music alone and both, plus how far the car falls when the throttle shuts
cd "$(dirname "$0")/../.."; S=$PWD/target/engines; mkdir -p $S/ref
for m in fx music all; do (SOLO=$m ./target/release/sound $S/ref/m$1$m.wav $2 ${3:-24} 3 $1 >/dev/null; echo "car $1 $m $(ffmpeg -nostdin -hide_banner -i $S/ref/m$1$m.wav -af ebur128=peak=true:framelog=quiet -f null - 2>&1 | grep -E ' I:|LRA:|Peak:' | tr -s ' ' | tr '\n' ' ')") & done; wait
