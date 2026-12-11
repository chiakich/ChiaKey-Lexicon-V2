#!/usr/bin/env bash
# usage: CORPUS_ROOT=DIR tools/count_corpus.sh OUT_DIR
# Rebuilds data/counts (per-source pair and token counts, and the merged sorted pair files)
# from the local corpus text listed in corpus/local/inputs.tsv. Only counts are written to OUT_DIR;
# intermediate text goes to OUT_DIR/.text and is deleted at the end.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT="${1:?usage: CORPUS_ROOT=DIR $0 OUT_DIR}"
: "${CORPUS_ROOT:?set CORPUS_ROOT to the directory the paths in corpus/local/inputs.tsv are relative to}"
INPUTS="${INPUTS:-$ROOT/corpus/local/inputs.tsv}"
V1_REPO="${V1_REPO:-$ROOT/../ChiaKey-Lexicon}"
SEG_LEXICON="${SEG_LEXICON:-$ROOT/data/seg-lexicon/current.tsv}"
TOOL_REF="$(cat "$ROOT/count-tool.ref")"
SORT_MEM="${SORT_MEM:-6G}"

# The segmenter still lives in V1; build it at a pinned commit so the counts never follow V1's working tree.
TOOL_DIR="$ROOT/out/count-tool/${TOOL_REF:0:12}"
B="$TOOL_DIR/chiakey-bigram-pipeline"
if [ ! -x "$B" ]; then
  WT="$ROOT/out/count-tool-wt"
  git -C "$V1_REPO" worktree remove --force "$WT" 2>/dev/null || true
  git -C "$V1_REPO" worktree add --detach "$WT" "$TOOL_REF" >/dev/null
  CARGO_TARGET_DIR="$ROOT/out/count-tool-target" cargo build --release --quiet \
    --manifest-path "$WT/sources/chiaki-tw-homophone-bigram/pipeline/Cargo.toml"
  mkdir -p "$TOOL_DIR"; cp "$ROOT/out/count-tool-target/release/chiakey-bigram-pipeline" "$B"
  git -C "$V1_REPO" worktree remove --force "$WT"
fi

mkdir -p "$OUT"; T="$OUT/.text"; rm -rf "$T"; mkdir -p "$T"
trap 'rm -rf "$T"' EXIT
SOURCES=(); CRAWL=""
: > "$OUT/inputs.sha256"
while IFS=$'\t' read -r src prep paths; do
  case "$src" in ''|'#'*) continue;; esac
  files=(); for p in $paths; do files+=("$CORPUS_ROOT/$p"); done
  for f in "${files[@]}"; do
    if [ -d "$f" ]; then (cd "$f" && shasum -a 256 out*.tsv | sed "s|  |  $src/|") >> "$OUT/inputs.sha256"
    else echo "$(shasum -a 256 < "$f" | cut -d' ' -f1)  $src/$(basename "$f")" >> "$OUT/inputs.sha256"; fi
  done
  case "$prep" in
    plain)
      # the unigram header names its column after the input file, so a single file is linked under the source name
      if [ "${#files[@]}" = 1 ]; then ln -sf "${files[0]}" "$T/$src.txt"; text=("$T/$src.txt"); else text=("${files[@]}"); fi ;;
    ptt-split)
      [ -f "$T/ptt-body.txt" ] || python3 -I "$ROOT/tools/split_ptt.py" "${files[0]}" "$T" >&2
      text=("$T/$src.txt") ;;
    goss24) python3 -I "$ROOT/tools/goss24_prep.py" "${files[0]}" "$T/goss24.txt" >&2; text=("$T/goss24.txt") ;;
    plurk-crawl) CRAWL="$src"
      python3 -I "$ROOT/tools/plurk_prep.py" "${files[0]}" "$T/cap1000.txt" 1000 >&2
      "$B" extract --lexicon "$SEG_LEXICON" --out "$OUT/plurk-crawl-full.pairs.tsv" "$T/cap1000.txt" >&2
      "$B" unigrams --lexicon "$SEG_LEXICON" --out "$OUT/uni-$src.tsv" "$T/cap1000.txt" >&2
      continue ;;
    *) echo "unknown prep $prep for $src" >&2; exit 1 ;;
  esac
  "$B" extract --lexicon "$SEG_LEXICON" --out "$OUT/$src.tsv" "${text[@]}" >&2
  "$B" unigrams --lexicon "$SEG_LEXICON" --out "$OUT/uni-$src.tsv" "${text[@]}" >&2
  SOURCES+=("$src")
done < "$INPUTS"

# Merged file: previous, current, source number (1-based, in inputs order), count
i=0
for s in "${SOURCES[@]}"; do
  i=$((i+1)); tail -n +2 "$OUT/$s.tsv" | awk -F'\t' -v k=$i 'NF>=3{print $1"\t"$2"\t"k"\t"$3}'
done | LC_ALL=C sort -S "$SORT_MEM" -t$'\t' -k1,1 -k2,2 > "$OUT/all-sorted.tsv"
if [ -n "$CRAWL" ]; then
  # crawl pairs count only when at least two authors wrote them
  tail -n +2 "$OUT/plurk-crawl-full.pairs.tsv" | awk -F'\t' -v k=$((${#SOURCES[@]}+1)) 'NF>=4 && $4>=2{print $1"\t"$2"\t"k"\t"$3}' \
    | LC_ALL=C sort -t$'\t' -k1,1 -k2,2 | LC_ALL=C sort -m -t$'\t' -k1,1 -k2,2 "$OUT/all-sorted.tsv" - > "$OUT/all-c4.tsv"
fi
{ echo "seg-lexicon  $(shasum -a 256 < "$SEG_LEXICON" | cut -d' ' -f1)"; echo "count-tool  $TOOL_REF"; } > "$OUT/build-info.txt"
echo "sources: ${SOURCES[*]} ${CRAWL}" >&2
