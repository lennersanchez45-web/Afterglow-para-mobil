#!/bin/bash
# mk.sh NEW FROM "file.wgsl@@old=>new" ... : shader set by text replacement; FROM is another set, or "now" for the game's own
cd "$(dirname "$0")/../.."; S=${WORK:-$PWD/target/flicker}; mkdir -p $S/fl $S/sr $S/ws; n=$1; f=$S/ws/$2; [ "$2" = now ] && f=crates/render/shaders; mkdir -p $S/ws/$n; command cp -f $f/*.wgsl $S/ws/$n/; shift 2; python3 - $S/ws/$n "$@" <<'P'
import sys
d=sys.argv[1]+'/'
for x in sys.argv[2:]:
    f,r=x.split('@@',1); a,b=r.split('=>',1); s=open(d+f).read(); assert s.count(a)==1,(a,s.count(a)); open(d+f,'w').write(s.replace(a,b))
P
