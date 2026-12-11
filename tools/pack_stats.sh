#!/usr/bin/env bash
# usage: tools/pack_stats.sh COUNTS_DIR OUT.tar.zst   -> the stats pack: what build.sh reads from data/counts
# reading-counts.tsv and num-followers.tsv are not made by count_corpus.sh; they are taken from
# COUNTS_DIR if present, else from data/counts.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
C="$(cd "${1:?usage: $0 COUNTS_DIR OUT.tar.zst}" && pwd)"; OUT="${2:?}"
T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
cp "$C"/all-c4.tsv "$C"/uni-*.tsv "$T/"
for f in reading-counts.tsv num-followers.tsv; do
  if [ -f "$C/$f" ]; then cp "$C/$f" "$T/"; else cp "$ROOT/data/counts/$f" "$T/"; fi
done
{ cat "$C/build-info.txt"; echo "sources  $(ls "$C"/uni-*.tsv | sed 's|.*/uni-||; s|\.tsv$||' | tr '\n' ' ')"; } > "$T/BUILD-INFO"
(cd "$T" && shasum -a 256 *.tsv BUILD-INFO > SHA256SUMS)
files=(); for f in "$T"/*; do files+=("$(basename "$f")"); done
tar cf - -C "$T" "${files[@]}" | zstd -19 -T0 -q -o "$OUT"
shasum -a 256 "$OUT"
