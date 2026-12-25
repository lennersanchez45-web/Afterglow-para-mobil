#!/bin/bash
# ty.sh: the tyres almost alone, a middling, a wild and a gentle slide
cd "$(dirname "$0")/../.."; S=$PWD/target/engines; mkdir -p $S/ref; for q in "ty1 1=30:30,2=0.05,4=0,5=0.4:0.5,6=1,7=9:14,8=1,9=0.5" "ty2 1=35,2=0.05,4=0,5=0.7,6=1,7=24:26,8=3,9=1" "ty3 1=25,2=0.05,4=0,5=0.2,6=1,7=5,8=2,9=0.3"; do n=${q%% *}; (NAME=$n FIX=${q#* } ./target/release/sound $S/ref/$n.wav coast 5 1 0 | grep rms) & done; wait
