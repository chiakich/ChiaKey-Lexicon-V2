#!/usr/bin/env bash
# usage: tools/build_base.sh [V1_REF]
# Builds the V1 lexicon that V2 takes its words and readings from, at a pinned
# V1 commit, so a V2 build never depends on whichever lexicon the IME has active.
# Output: data/base/<sha>/{ChiaKeySource.db,smart-mandarin.tsv,*-overlay-bigrams.tsv} and data/base/current -> <sha>
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
V1_REPO="${V1_REPO:-$ROOT/../ChiaKey-Lexicon}"
REF="${1:-$(cat "$ROOT/base.ref")}"
SHA="$(git -C "$V1_REPO" rev-parse --short=12 "$REF^{commit}")"
OUT="$ROOT/data/base/$SHA"
if [ ! -f "$OUT/modern-overlay-bigrams.tsv" ]; then
  WT="$ROOT/out/v1-base-wt"
  git -C "$V1_REPO" worktree remove --force "$WT" 2>/dev/null || true
  git -C "$V1_REPO" worktree add --detach "$WT" "$SHA" >/dev/null
  (cd "$WT" && CARGO_TARGET_DIR="$ROOT/out/v1-base-target" cargo run --release --quiet -- prepare-release)
  mkdir -p "$OUT"
  cp "$WT/dist/dev/ChiaKeySource-dev.db" "$OUT/ChiaKeySource.db"
  cp "$WT/normalized/smart-mandarin.tsv" "$OUT/smart-mandarin.tsv"
  cp "$WT/sources/chiaki-web-overlay/bigrams.tsv" "$OUT/web-overlay-bigrams.tsv"
  cp "$WT/sources/chiaki-modern-overlay/bigrams.tsv" "$OUT/modern-overlay-bigrams.tsv"
  git -C "$V1_REPO" worktree remove --force "$WT"
fi
ln -sfn "$SHA" "$ROOT/data/base/current"
echo "$OUT"
