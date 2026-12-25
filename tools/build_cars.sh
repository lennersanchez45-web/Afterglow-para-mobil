#!/bin/bash
# Rebuild every car: tools/build_cars.sh [n..]  (0-5 player cars, 6-8 traffic, 9 the truck). Writes assets/cars.agp and assets/cars_l.agp; parts are kept in target/cars.
cd "$(dirname "$0")/.." || exit 1
B=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}; D=target/cars; mkdir -p $D; k=0; L=("$@"); [ $# = 0 ] && L=(0 1 2 3 4 5 6 7 8 9)
for n in "${L[@]}"; do F=cars.py; [ $n = 9 ] && F=truck.py; $B -b --factory-startup --python-exit-code 1 -P tools/blender/$F -- export $D $n > $D/log$n.txt 2>&1 || { echo "car $n failed"; tail -5 $D/log$n.txt; } & k=$((k+1)); [ $((k%3)) = 0 ] && wait; done; wait
grep -hE "MESH|SKIPPED|RETRY" $D/log*.txt
PY=$(ls /Applications/Blender.app/Contents/Resources/*/python/bin/python3* | head -1); P=$D
$PY tools/blender/pack.py assets/cars.agp $P/car{0,1,2,3,4,5}.part $P/hatch.part $P/saloon.part $P/van.part $P/truck.part
$PY tools/blender/pack.py $D/x.agp $P/x_car{0,1,2,3,4,5}.part $P/x_hatch.part $P/x_saloon.part $P/x_van.part $P/x_truck.part
$B -b --factory-startup --python-exit-code 1 -P tools/blender/lod.py -- assets/cars_l.agp $D/x.agp car0:12000 car1:12000 car2:12000 car3:12000 car4:12000 car5:12000 hatch:9000 saloon:9000 van:8000 truck:12000 2>&1 | grep -E "LOD|rror"

ls -la assets/cars.agp assets/cars_l.agp
