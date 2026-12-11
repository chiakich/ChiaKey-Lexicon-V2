#!/usr/bin/env bash
# usage: eval/score.sh NAME   -> sentences right on every test set for out/NAME.db
# Test sets other than probe.tsv are private or third-party and stay in the engine repo's tmp/.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
NAME="${1:?usage: eval/score.sh NAME}"
ENGINE_REPO="${ENGINE_REPO:-$ROOT/../ChiaKey}"
T="$ENGINE_REPO/tmp"
MISS="$ROOT/out/eval-$NAME"; mkdir -p "$MISS"
SETS=(
  neutral=$T/benchmark/goldsets/gold-neutral.tsv
  consensus=$T/benchmark/goldsets/gold-consensus.tsv
  line-d1=$T/benchmark/goldsets/gold-line-d1.tsv
  line-poly=$T/benchmark/goldsets/gold-line-poly.tsv
  wiki=$T/benchmark/goldsets/gold-wiki.tsv
  gazette=$T/benchmark/goldsets/gold-gazette.tsv
  round1=$T/v2-llm-eval-20261210/gold.tsv
  round2=$T/v2-llm-eval-20261210/round2/gold.tsv
  fair-a=$T/fair-eval/fresh-2026-12.gold.tsv
  fair-b=$T/fair-eval/fresh-2026-12-b.gold.tsv
  probe=$ROOT/eval/probe.tsv
)
for s in "${SETS[@]}"; do
  k="${s%%=*}"; g="${s#*=}"
  [ -f "$g" ] || { echo "$k missing"; continue; }
  n=$("$ENGINE_REPO/Scripts/eval-walker-goldset.sh" --gold "$g" --lexicon "$ROOT/out/$NAME.db" \
      --length-prior 1.0 --mismatches "$MISS/$k.tsv" 2>/dev/null | awk '/^exact match:/{print $3; exit}')
  # the fair sets follow Project-Key's scoring, which treats 嘗周臺裏 and 嚐週台裡 as the same
  case "$k" in fair-*) n=$((n + $(python3 "$ROOT/eval/fold.py" "$MISS/$k.tsv"))) ;; esac
  echo "$k $n"
done
