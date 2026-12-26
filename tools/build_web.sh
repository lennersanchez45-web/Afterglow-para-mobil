#!/bin/sh
# Builds the browser version into dist/. Needs Rust with wasm32-unknown-unknown, wasm-bindgen and wasm-opt.
set -e
cd "$(dirname "$0")/.."
RUSTFLAGS="-C target-feature=+simd128,+bulk-memory" cargo build --release -p afterglow-web --target wasm32-unknown-unknown
mkdir -p dist/assets
wasm-bindgen --target web --no-typescript --out-dir dist/pkg target/wasm32-unknown-unknown/release/afterglow_web.wasm
[ -n "$FAST" ] || wasm-opt -O3 --enable-simd --enable-bulk-memory --enable-mutable-globals --enable-sign-ext --enable-nontrapping-float-to-int --enable-reference-types --enable-multivalue -o dist/pkg/afterglow_web_bg.wasm dist/pkg/afterglow_web_bg.wasm
RUSTFLAGS="-C target-feature=+simd128,+bulk-memory" cargo build --release -p afterglow-audio --target wasm32-unknown-unknown
command cp -f target/wasm32-unknown-unknown/release/afterglow_audio.wasm dist/pkg/afterglow_audio.wasm
[ -n "$FAST" ] || wasm-opt -O3 --strip-debug --enable-simd --enable-bulk-memory --enable-mutable-globals --enable-sign-ext --enable-nontrapping-float-to-int --enable-reference-types --enable-multivalue -o dist/pkg/afterglow_audio.wasm dist/pkg/afterglow_audio.wasm
command cp -f web/* dist/
command cp -f assets/*.agp assets/*.agt dist/assets/
# Browsers keep files they have seen. With the version in every address a plain reload always gets this build, whole.
V=$(cd dist && cat *.js *.css index.html pkg/*.js pkg/*.wasm | shasum -a 256 | cut -c1-10)
MAP=$(cd dist && ls *.js pkg/*.js | sed "s|.*|\"./&\":\"./&?v=$V\"|" | paste -sd, -)
sed -i.old -e "s|href=hud.css|&?v=$V|" -e "s|<script type=module src=game.js>|<script type=importmap>{\"imports\":{$MAP}}</script>\\
<script type=module src=game.js?v=$V>|" dist/index.html
command rm -f dist/index.html.old; grep -q "game.js?v=$V" dist/index.html && grep -q "hud.css?v=$V" dist/index.html || { echo "index.html was not stamped"; exit 1; }
ls -la dist/pkg | awk '{print $5,$9}'
