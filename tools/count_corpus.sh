#!/usr/bin/env bash
# usage: CORPUS_ROOT=DIR [SEG_LEXICON=FILE] [STEPS=pairs,trigrams] tools/count_corpus.sh OUT_DIR
# Rebuilds data/counts (per-source pair and token counts, and the merged sorted pair files)
# from the local corpus text listed in corpus/local/inputs.tsv. Only counts are written to OUT_DIR;
# intermediate text goes to OUT_DIR/.text and is deleted at the end.
# STEPS=trigrams adds tri-SOURCE.tsv for TRIGRAM_SOURCES (format 3's trigram store), counted from
# text with the test sets' rows dropped (GOLD_ROOT: the engine repo's tmp/, as in eval/sets.tsv);
# STEPS=trigrams alone counts only those, for an add-on to an existing stats pack.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT="${1:?usage: CORPUS_ROOT=DIR $0 OUT_DIR}"
: "${CORPUS_ROOT:?set CORPUS_ROOT to the directory the paths in corpus/local/inputs.tsv are relative to}"
CORPUS_ROOT="$(cd "$CORPUS_ROOT" && pwd)"   # symlinks below must not be relative
INPUTS="${INPUTS:-$ROOT/corpus/local/inputs.tsv}"
SORT_MEM="${SORT_MEM:-6G}"
STEPS=",${STEPS:-pairs},"
TRIGRAM_SOURCES=",${TRIGRAM_SOURCES:-news,ly,ptt-body,wiki,plurk,ptt-push,goss24,p4cap1000,press},"
if [[ "$STEPS" == *,trigrams,* ]]; then
  : "${GOLD_ROOT:?set GOLD_ROOT to the tmp/ folder of the engine repo, for the test sets dropped from the trigram text}"
fi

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
# trigrams seen at least twice in the source, one count file per source
count_trigrams() {
  local src="$1"; shift
  local clean=()
  local f c
  for f in "$@"; do
    c="$T/clean-${f##*/}"
    python3 -I "$ROOT/tools/drop_gold_rows.py" "$ROOT/eval/sets.tsv" "$GOLD_ROOT" "$ROOT/eval" "$f" "$c" >&2
    clean+=("$c")
  done
  printf '# q\tp\tt\tcount\n' > "$OUT/tri-$src.tsv"
  "$B" trigrams --lexicon "$SEG_LEXICON" "${clean[@]}" | LC_ALL=C sort -S "$SORT_MEM" | LC_ALL=C uniq -c \
    | awk '$1>=2{print $2"\t"$3"\t"$4"\t"$1}' >> "$OUT/tri-$src.tsv"
  rm -f "${clean[@]}"
}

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
      text=("$T/cap1000.txt") ;;
    *) echo "unknown prep $prep for $src" >&2; exit 1 ;;
  esac
  if [[ "$STEPS" == *,trigrams,* && "$TRIGRAM_SOURCES" == *,"$src",* ]]; then
    count_trigrams "$src" "${text[@]}"
  fi
  [[ "$STEPS" == *,pairs,* ]] || continue
  if [ "$prep" = plurk-crawl ]; then
    "$B" extract --lexicon "$SEG_LEXICON" --out "$OUT/plurk-crawl-full.pairs.tsv" "${text[@]}" >&2
    "$B" unigrams --lexicon "$SEG_LEXICON" --out "$OUT/uni-$src.tsv" --starts "$OUT/start-$src.tsv" "${text[@]}" >&2
    continue
  fi
  "$B" extract --lexicon "$SEG_LEXICON" --out "$OUT/$src.tsv" "${text[@]}" >&2
  "$B" unigrams --lexicon "$SEG_LEXICON" --out "$OUT/uni-$src.tsv" --starts "$OUT/start-$src.tsv" "${text[@]}" >&2
  SOURCES+=("$src")
done < "$INPUTS"

if [[ "$STEPS" != *,pairs,* ]]; then
  { echo "seg-lexicon  $(shasum -a 256 < "$SEG_LEXICON" | cut -d' ' -f1)"; echo "count-tool  $(git -C "$ROOT" rev-parse HEAD)"; } > "$OUT/trigram-info.txt"
  echo "trigram sources: $(ls "$OUT"/tri-*.tsv | sed 's|.*/tri-||; s|\.tsv$||' | tr '\n' ' ')" >&2
  exit 0
fi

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
