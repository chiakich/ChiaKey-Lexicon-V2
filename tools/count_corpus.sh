#!/usr/bin/env bash
# usage: CORPUS_ROOT=DIR [SEG_LEXICON=FILE] tools/count_corpus.sh OUT_DIR
# Rebuilds data/counts (per-source pair and token counts, and the merged sorted pair files)
# from the local corpus text listed in corpus/local/inputs.tsv. Only counts are written to OUT_DIR;
# intermediate text goes to OUT_DIR/.text and is deleted at the end.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT="${1:?usage: CORPUS_ROOT=DIR $0 OUT_DIR}"
: "${CORPUS_ROOT:?set CORPUS_ROOT to the directory the paths in corpus/local/inputs.tsv are relative to}"
CORPUS_ROOT="$(cd "$CORPUS_ROOT" && pwd)"   # symlinks below must not be relative
INPUTS="${INPUTS:-$ROOT/corpus/local/inputs.tsv}"
SORT_MEM="${SORT_MEM:-6G}"

cargo build --release --quiet --manifest-path "$ROOT/Cargo.toml"
B="$ROOT/target/release/chiakey-segment"

mkdir -p "$OUT"; T="$OUT/.text"; rm -rf "$T"; mkdir -p "$T"
trap 'rm -rf "$T"' EXIT
# Segment with the words in sources/. Stats pack 2026.12.11 used V1's list (seg-lexicon sha in its BUILD-INFO); later packs use this one.
if [ -z "${SEG_LEXICON:-}" ]; then
  python3 "$ROOT/tools/make_base.py" "$T/base.db" >&2
  sqlite3 -separator $'\t' "$T/base.db" "select qstring, current, probability from unigrams where probability < 0" > "$T/seg-lexicon.tsv"
  SEG_LEXICON="$T/seg-lexicon.tsv"
fi
SOURCES=(); CRAWL=""
: > "$OUT/inputs.sha256"
while IFS=$'\t' read -r src prep paths; do
  case "$src" in ''|'#'*) continue;; esac
  files=(); for p in $paths; do files+=("$CORPUS_ROOT/$p"); done
  for f in "${files[@]}"; do
    if [ -d "$f" ] && [ "$prep" = judgment ]; then
      # one hash per month directory, over its judgments' own hashes
      echo "$(cd "$f" && find . -name '*.json' | LC_ALL=C sort | tr '\n' '\0' | xargs -0 shasum -a 256 | shasum -a 256 | cut -d' ' -f1)  $src/$(basename "$f")" >> "$OUT/inputs.sha256"
    elif [ -d "$f" ]; then (cd "$f" && shasum -a 256 out*.tsv | sed "s|  |  $src/|") >> "$OUT/inputs.sha256"
    else echo "$(shasum -a 256 < "$f" | cut -d' ' -f1)  $src/$(basename "$f")" >> "$OUT/inputs.sha256"; fi
  done
  case "$prep" in
    plain)
      # the unigram header names its column after the input file, so a single file is linked under the source name
      if [ "${#files[@]}" = 1 ]; then ln -sf "${files[0]}" "$T/$src.txt"; text=("$T/$src.txt"); else text=("${files[@]}"); fi ;;
    ptt-split)
      [ -f "$T/ptt-body.txt" ] || python3 -I "$ROOT/tools/split_ptt.py" "${files[0]}" "$T" >&2
      text=("$T/$src.txt") ;;
    judgment) python3 -I "$ROOT/tools/judgment_prep.py" "$T/$src.txt" "${files[@]}" >&2; text=("$T/$src.txt") ;;
    goss24) python3 -I "$ROOT/tools/goss24_prep.py" "${files[0]}" "$T/goss24.txt" >&2; text=("$T/goss24.txt") ;;
    plurk-crawl) CRAWL="$src"
      python3 -I "$ROOT/tools/plurk_prep.py" "${files[0]}" "$T/cap1000.txt" 1000 >&2
      "$B" extract --lexicon "$SEG_LEXICON" --out "$OUT/plurk-crawl-full.pairs.tsv" "$T/cap1000.txt" >&2
      "$B" unigrams --lexicon "$SEG_LEXICON" --out "$OUT/uni-$src.tsv" --starts "$OUT/start-$src.tsv" "$T/cap1000.txt" >&2
      continue ;;
    *) echo "unknown prep $prep for $src" >&2; exit 1 ;;
  esac
  "$B" extract --lexicon "$SEG_LEXICON" --out "$OUT/$src.tsv" "${text[@]}" >&2
  "$B" unigrams --lexicon "$SEG_LEXICON" --out "$OUT/uni-$src.tsv" --starts "$OUT/start-$src.tsv" "${text[@]}" >&2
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
python3 -I "$ROOT/tools/end_counts.py" "$OUT" "${SOURCES[@]}" ${CRAWL:+"$CRAWL=plurk-crawl-full.pairs.tsv"}
{ echo "seg-lexicon  $(shasum -a 256 < "$SEG_LEXICON" | cut -d' ' -f1)"; echo "count-tool  $(git -C "$ROOT" rev-parse HEAD)"; } > "$OUT/build-info.txt"
echo "sources: ${SOURCES[*]} ${CRAWL}" >&2
