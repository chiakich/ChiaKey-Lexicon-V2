# Spelling variants of one word (週末/周末, 公布/公佈) split their context rows
# by chance: 這個→周末 is in the corpus and 這個→週末 is not, so the rarer
# spelling wins after 這個. Give the commoner spelling the missing row, scaled
# by the two spellings' overall ratio.
#   variant_fill.py LM_DIR LEXICON_DB
# Variants are found mechanically: lexicon words with a shared reading and the
# same simplified form. MAX_RATIO keeps out pairs that are different words
# (下面/下麵), whose frequencies are far apart.
import sys, os, sqlite3, subprocess, tempfile, collections
lm, lex = sys.argv[1], sys.argv[2]
MAX_RATIO = 30
uni = {}
for l in open(lm + '/uni.tsv', encoding='utf8'):
    w, p = l.rstrip('\n').split('\t'); uni[w] = float(p)
db = sqlite3.connect('file:%s?mode=ro' % lex, uri=True)
readings = collections.defaultdict(set)
for q, w in db.execute("select qstring, current from unigrams"):
    if len(w) >= 2 and uni.get(w, 0) > 0: readings[w].add(q)
words = sorted(readings)
with tempfile.TemporaryDirectory() as d:
    open(d + '/in', 'w', encoding='utf8').write('\n'.join(words) + '\n')
    subprocess.run(['opencc', '-c', 't2s', '-i', d + '/in', '-o', d + '/out'], timeout=300, check=True)
    simp = open(d + '/out', encoding='utf8').read().split('\n')
groups = collections.defaultdict(list)
for w, s in zip(words, simp): groups[s].append(w)
better = {}                      # rarer spelling -> commoner spelling
for g in groups.values():
    if len(g) < 2: continue
    g.sort(key=lambda w: -uni[w]); top = g[0]
    for w in g[1:]:
        if readings[w] & readings[top] and uni[top] / uni[w] <= MAX_RATIO: better[w] = top
tops = set(better.values())
seen = collections.defaultdict(dict)
for l in open(lm + '/bi.tsv', encoding='utf8'):
    a, b, p = l.rstrip('\n').split('\t')
    if b in better or b in tops: seen[a][b] = float(p)
n = 0
with open(lm + '/bi.tsv', 'a', encoding='utf8') as f:
    for a, row in seen.items():
        add = {}
        for w, p in row.items():
            t = better.get(w)
            if t and t not in row: add[t] = max(add.get(t, 0.0), p * uni[t] / uni[w])
        for t, p in add.items(): f.write('%s\t%s\t%.6g\n' % (a, t, min(p, 1.0))); n += 1
print('variant fill: pairs', len(better), 'rows added', n, [(w, t) for w, t in better.items() if w in ('周末', '公佈', '唸書', '部份', '計劃', '下麵', '皇後', '臺北')])
