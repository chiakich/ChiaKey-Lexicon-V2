#!/usr/bin/env bash
# usage: tools/fetch_stats.sh [OUT_DIR]   -> the stats pack named in stats.lock, verified, in data/counts
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT="${1:-$ROOT/data/counts}"
tag=$(awk '$1=="tag"{print $2}' "$ROOT/stats.lock")
asset=$(awk '$1=="asset"{print $2}' "$ROOT/stats.lock")
sha=$(awk '$1=="sha256"{print $2}' "$ROOT/stats.lock")
mkdir -p "$OUT"
curl -fL --retry 3 -o "$OUT/$asset" "https://github.com/chiakich/ChiaKey-Lexicon-V2/releases/download/$tag/$asset"
echo "$sha  $OUT/$asset" | shasum -a 256 -c -
zstd -dc "$OUT/$asset" | tar xf - -C "$OUT"
(cd "$OUT" && shasum -a 256 -c SHA256SUMS)
rm "$OUT/$asset"
