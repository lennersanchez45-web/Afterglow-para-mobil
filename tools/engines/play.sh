#!/bin/bash
# play.sh : every engine alone: a pull from low revs to the limit on full throttle, then the same way down with the throttle shut
cd "$(dirname "$0")/../.."; S=$PWD/target/engines; mkdir -p $S/ref; B=./target/release/sound
for c in 0 1 2 3 4 5; do (NAME=car$c-on FIX=2=0.25:0.99,4=1:1,16=2 $B $S/ref/on$c.wav coast 12 1 $c; NAME=car$c-off FIX=2=0.99:0.25,4=0:0,16=2 $B $S/ref/off$c.wav coast 8 1 $c) & done; wait
