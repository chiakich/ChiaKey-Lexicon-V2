#!/usr/bin/env bash
# usage: eval/acceptance/score.sh LEXICON_DB [MISMATCHES]   (a package's lexicon.db; its stores load from the same folder)
# Run once per release candidate. Reading the mismatches to fix words turns this into a development set.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DB="${1:?usage: eval/acceptance/score.sh LEXICON_DB [MISMATCHES]}"
ENGINE_REPO="${ENGINE_REPO:-$HERE/../../../ChiaKey}"
MISS="${2:-$(mktemp)}"
"$ENGINE_REPO/Scripts/eval-walker-goldset.sh" --gold "$HERE/llm-2026-12.tsv" --lexicon "$DB" --mismatches "$MISS" >/dev/null
python3 - "$HERE" "$MISS" <<'P'
import collections, sys
here, miss = sys.argv[1:]
fold = {}
for l in open(here + '/equal.tsv', encoding='utf-8'):
    if not l.startswith('#'):
        for c in l.strip(): fold[ord(c)] = l[0]
rows = lambda p: [l.rstrip('\n').split('\t') for l in open(p, encoding='utf-8') if not l.startswith('#')]
got = {r[0]: r[1] for r in rows(miss)}
n = collections.Counter(); raw = collections.Counter(); ok = collections.Counter()
for _, want, _, cat in rows(here + '/llm-2026-12.tsv'):
    g = got.get(want, want)
    for k in (cat, 'all'):
        n[k] += 1; raw[k] += g == want; ok[k] += g.translate(fold) == want.translate(fold)
print(f"{'category':14}{'n':>6}{'exact':>8}{'equal spellings':>17}")
for k in sorted(n): print(f"{k:14}{n[k]:6}{100*raw[k]/n[k]:7.2f}%{100*ok[k]/n[k]:16.2f}%")
P
