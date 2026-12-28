#!/usr/bin/env bash
# usage: eval/behaviour/check.sh LEXICON_DB [BIGRAM_STORE]   -> fails if any must-pass row is typed wrong
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
ENGINE_REPO="${ENGINE_REPO:-$ROOT/../ChiaKey}"
LEX="${1:?usage: $0 LEXICON_DB [BIGRAM_STORE]}"; STORE="${2:-}"
T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
python3 - "$ROOT" "$T/gold.tsv" <<'P'
import sys; sys.path.insert(0, sys.argv[1] + '/tools'); import bpmf
out = open(sys.argv[2], 'w', encoding='utf-8')
out.write('# readings\texpected\tguessed_readings\n')
for l in open(sys.argv[1] + '/eval/behaviour/must-pass.tsv', encoding='utf-8'):
    if l.startswith('#') or not l.strip(): continue
    r, e = l.rstrip('\n').split('\t')[:2]
    out.write(' '.join(bpmf.syllable(s) for s in r.split()) + '\t' + e + '\t0\n')
P
marks="$(sqlite3 "$LEX" "select group_concat(current, '') from (select current from unigrams where qstring = '_punctuation_list' order by probability desc, rowid limit 8)")"
[ "$marks" = "，、。．；：？！" ] || { echo "the symbol table no longer starts with the common marks: $marks" >&2; exit 1; }
LP="$(awk -F'\t' '$1=="phrase_length_bonus"{print $2}' "$ROOT/sources/parameters.tsv")"
args=(--gold "$T/gold.tsv" --lexicon "$LEX" --length-prior "$LP" --mismatches "$T/miss.tsv")
[ -n "$STORE" ] && args+=(--bigram-store "$STORE")
"$ENGINE_REPO/Scripts/eval-walker-goldset.sh" "${args[@]}" > "$T/log" 2>&1 || { cat "$T/log" >&2; exit 1; }
if grep -qv '^#' "$T/miss.tsv"; then echo "must-pass rows typed wrong (expected, got):" >&2; grep -v '^#' "$T/miss.tsv" >&2; exit 1; fi
echo "must-pass: all $(grep -cv '^#' "$ROOT/eval/behaviour/must-pass.tsv") rows pass"
