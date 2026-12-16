#!/usr/bin/env bash
# usage: ./build.sh NAME   -> out/NAME.db
# Defaults are the chosen model (k10s3). Any variable below can be overridden from the environment.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
NAME="${1:?usage: ./build.sh NAME}"
S="$ROOT/sources"

COUNTS="${COUNTS:-$ROOT/data/counts}"
BASE_LEXICON="$ROOT/out/base-$NAME.db"
mkdir -p "$ROOT/out"
python3 "$ROOT/tools/make_base.py" "$BASE_LEXICON"

export SOURCES="${SOURCES:-news,ly,ptt-body,wiki,plurk,ptt-push,goss24,judicial,p4cap1000,law,press}"
WEIGHTS="${WEIGHTS:-1,1,1,0.2,30,1,5,0.01,10,0.1,6}"
START_WEIGHTS="${START_WEIGHTS:-1,1,1,0.2,30,1,5,0.01,3,0.1,6}"
MU="${MU:-0.7}"
# real sentence-start counts mixed into the start prior, when the stats pack has them
START_COUNTS="${START_COUNTS-$( [ -f "$COUNTS/start-news.tsv" ] && echo "$COUNTS" )}"; START_MIX="${START_MIX:-0.9}"
export START_COUNTS START_MIX
# how often each word ends a run, scored at the EOS node, when the stats pack has the counts
END_COUNTS="${END_COUNTS-$( [ -f "$COUNTS/end-news.tsv" ] && echo "$COUNTS" )}"; export END_COUNTS
export MAPCAP="${MAPCAP:--8}" SECCAP="${SECCAP:-0.01}" RC_MIN="${RC_MIN:-20}" START_GAP="${START_GAP:-3}"
export NUM_FOLLOWERS="${NUM_FOLLOWERS:-$COUNTS/num-followers.tsv}"
export READING_COUNTS="${READING_COUNTS:-$COUNTS/reading-counts.tsv}"
export WORD_READING_FIXES="${WORD_READING_FIXES:-$S/readings/word-reading-fixes.tsv:$S/readings/extra-readings.tsv:$S/readings/sandhi-readings.tsv:$S/readings/concise-readings.tsv}"
export CHAR_READINGS="${CHAR_READINGS-$S/readings/char-readings.tsv}"
export VARIANT_POLICY="${VARIANT_POLICY:-$S/lexicon/opencc-variant-policy.tsv}"
export OVERLAY="${OVERLAY:-$S/overlays/bigrams.tsv}"
export HOTWORDS="${HOTWORDS:-$S/hotwords/hotwords.tsv}"
# libchewing's LM mixed in at this weight (tools/fetch_libchewing_lm.sh); 0 leaves it out
CHEWING_LM="${CHEWING_LM:-$ROOT/data/libchewing-lm}"; CHEWING_MIX="${CHEWING_MIX:-0.3}"

LM="$ROOT/out/lm-$NAME"
mkdir -p "$LM-raw" "$LM"
python3 "$ROOT/tools/combine.py" "$COUNTS/all-c4.tsv" "$LM-raw" "$WEIGHTS" "$START_WEIGHTS"
if [ "$CHEWING_MIX" != 0 ]; then
  python3 "$ROOT/tools/mix_lm.py" "$LM-raw" "$CHEWING_LM" "$CHEWING_MIX" "$LM-mix"
  rm -rf "$LM-raw"; mv "$LM-mix" "$LM-raw"
fi
python3 "$ROOT/tools/merge_variants.py" "$LM-raw" "$LM" | tail -1
python3 "$ROOT/tools/variant_fill.py" "$LM" "$BASE_LEXICON" | cut -c1-200
python3 "$ROOT/tools/number_class.py" "$LM" "$BASE_LEXICON" | cut -c1-200
python3 "$ROOT/tools/build_lexicon.py" "$BASE_LEXICON" "$ROOT/out/$NAME.db" "$LM" "$MU"
python3 "$ROOT/tools/demote_variants.py" "$ROOT/out/$NAME.db"
python3 "$ROOT/tools/char_order.py" "$ROOT/out/$NAME.db"
python3 "$ROOT/tools/finish_tables.py" "$ROOT/out/$NAME.db" "$BASE_LEXICON"
rm -rf "$LM-raw" "$BASE_LEXICON"
# format 3's chars.ckc and trigrams.ckt, as text for tools/package.sh; only stats packs with tri-*.tsv have the trigram counts
rm -f "$ROOT/out/$NAME-chars.tsv" "$ROOT/out/$NAME-trigrams.tsv"
if [ "${CONTEXT_TABLES:-1}" != 0 ] && ls "$COUNTS"/tri-*.tsv >/dev/null 2>&1; then
  WEIGHTS="$WEIGHTS" python3 "$ROOT/tools/context_tables.py" "$COUNTS" "$ROOT/out/$NAME-chars.tsv" "$ROOT/out/$NAME-trigrams.tsv"
fi
