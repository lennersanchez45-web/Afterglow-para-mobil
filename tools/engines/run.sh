#!/bin/bash
# run.sh <car> <region> <secs>: a run by the autopilot, car sounds alone, with what it does each quarter second and how loud it is
cd "$(dirname "$0")/../.."; S=$PWD/target/engines; mkdir -p $S/ref; EVENTS=1 SOLO=${SOLO:-fx} ./target/release/sound $S/ref/run$1.wav $2 $3 3 $1
