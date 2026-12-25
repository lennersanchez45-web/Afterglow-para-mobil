#!/bin/bash
# fetch.sh: downloads the scans that are missing here (185 MB for all of them) and checks every file against files.txt.
# Only needed to rebuild plants, rocks and ground textures (tools/blender/nature.py, textures.py); the game itself uses assets/.
cd "$(dirname "$0")" || exit 1
L=$(while read -r _ p u; do [ -f "$p" ] || printf 'url = "%s"\noutput = "%s"\n' "$u" "$p"; done < files.txt)
[ -z "$L" ] || curl -sS --fail --create-dirs --parallel --parallel-max 8 -K - <<<"$L" || exit 1
awk '{print $1"  "$2}' files.txt | shasum -a 256 -c --quiet && echo "all $(wc -l < files.txt | tr -d ' ') scans are here and correct"
