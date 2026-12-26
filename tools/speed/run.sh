#!/bin/bash
# run.sh safari|chrome "query" ["query2" ...]   opens the game once per query and prints what it measured (serve.py must be running)
cd "$(dirname "$0")/../.."; B=$1; shift; L=target/speed/log.jsonl
for Q in "$@"; do
  T=$B-$RANDOM; U="http://localhost:${PORT:-8124}/?bot&q=3&$Q&tag=$T"
  if [ $B = safari ]; then open -a Safari "$U"; else
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --user-data-dir=/tmp/afterglow-chrome --no-first-run --no-default-browser-check --window-size=${WIN:-1512,944} --window-position=0,30 --app="$U" >/dev/null 2>&1 & P=$!; fi
  for i in $(seq 1 ${MAX:-70}); do sleep 1; grep "\"$T\"" $L 2>/dev/null | grep -q '"done"' && break; done
  [ $B = chrome ] && kill $P 2>/dev/null
  echo "== $B $Q"; grep "\"$T\"" $L | python3 tools/speed/show.py
done
