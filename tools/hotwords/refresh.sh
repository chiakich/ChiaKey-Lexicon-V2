#!/usr/bin/env bash
# usage: tools/hotwords/refresh.sh OBSERVATIONS_DIR [SUMMARY]   (V1's weekly refresh, on V2's files)
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
H="$ROOT/tools/hotwords"; T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
python3 "$H/convert.py" lexicon "$T/lexicon.tsv"
python3 "$H/convert.py" to-overlay "$T/overlay.tsv"
node "$H/hotwords.mjs" refresh --today "${TODAY:-$(TZ=Asia/Taipei date +%F)}" --observations-dir "$1" \
  --state "$ROOT/sources/hotwords/state.json" --output "$T/overlay.tsv" --normalized "$T/lexicon.tsv" \
  ${2:+--summary "$2"}
python3 "$H/convert.py" from-overlay "$T/overlay.tsv"
