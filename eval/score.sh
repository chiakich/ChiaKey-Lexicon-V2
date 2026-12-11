#!/usr/bin/env bash
# usage: eval/score.sh NAME   -> per-set mismatches in out/eval-NAME, then the dev-split summary
# Test sets other than probe.tsv are private or third-party and stay in the engine repo's tmp/.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
NAME="${1:?usage: eval/score.sh NAME}"
ENGINE_REPO="${ENGINE_REPO:-$ROOT/../ChiaKey}"
MISS="$ROOT/out/eval-$NAME"; mkdir -p "$MISS"
while IFS=$'\t' read -r k g; do
  case "$k" in ''|'#'*) continue;; esac
  g="${g//\$T/$ENGINE_REPO/tmp}"; g="${g//\$E/$ROOT/eval}"
  [ -f "$g" ] || { echo "$k missing" >&2; continue; }
  "$ENGINE_REPO/Scripts/eval-walker-goldset.sh" --gold "$g" --lexicon "$ROOT/out/$NAME.db" \
    --length-prior 1.0 --mismatches "$MISS/$k.tsv" >/dev/null 2>&1
done < "$ROOT/eval/sets.tsv"
python3 "$ROOT/eval/compare.py" "$NAME"
