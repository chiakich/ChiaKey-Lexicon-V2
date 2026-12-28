#!/usr/bin/env bash
# usage: tools/fetch_libchewing_lm.sh [OUT_DIR]   -> the model named in chewing-lm.lock, verified, in data/libchewing-lm
# Kept as our own release asset because Codeberg can be down for hours. To move to a new tag, run
# tools/libchewing_lm.py on its dict/chewing_v4/static_lm.arpa and publish the result the same way.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT="${1:-$ROOT/data/libchewing-lm}"
tag=$(awk '$1=="tag"{print $2}' "$ROOT/chewing-lm.lock")
asset=$(awk '$1=="asset"{print $2}' "$ROOT/chewing-lm.lock")
sha=$(awk '$1=="sha256"{print $2}' "$ROOT/chewing-lm.lock")
mkdir -p "$OUT"
curl -fL --retry 3 -o "$OUT/$asset" "https://github.com/chiakich/ChiaKey-Lexicon-V2/releases/download/$tag/$asset"
echo "$sha  $OUT/$asset" | shasum -a 256 -c -
zstd -dc "$OUT/$asset" | tar xf - -C "$OUT"
(cd "$OUT" && shasum -a 256 -c SHA256SUMS)
rm "$OUT/$asset"
