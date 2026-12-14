# The tables behind a format 3 package's chars.ckc and trigrams.ckt, from the stats pack's counts.
#   context_tables.py COUNTS_DIR CHARS_OUT TRIGRAMS_OUT
# SOURCES and WEIGHTS are build.sh's. Character pairs come from every source's word pairs (across
# the boundary) and words (inside them); trigrams from COUNTS_DIR/tri-<source>.tsv, which only some
# sources have.
import sys, os, math, collections, glob

counts, chars_out, trigrams_out = sys.argv[1:4]
SOURCES = os.environ['SOURCES'].split(',')
W = [float(w) for w in os.environ['WEIGHTS'].split(',')]
# trigrams are kept when seen this often and when they move P(t | p) at least this much (log10)
MIN_RAW = float(os.environ.get('TRIGRAM_MIN_RAW', '3'))
MIN_BONUS = float(os.environ.get('TRIGRAM_MIN_BONUS', '0.3'))
ALL = os.path.join(counts, 'all-c4.tsv')

# log10 PMI of the last character of a word and the first of the next, clipped to the store's range
pc = collections.Counter(); uc = collections.Counter()
for l in open(ALL, encoding='utf-8'):
    x, y, k, n = l.rstrip('\n').split('\t')
    if x and y: pc[(x[-1], y[0])] += W[int(k) - 1] * int(n)
for i, s in enumerate(SOURCES):
    fn = os.path.join(counts, 'uni-%s.tsv' % s)
    if not os.path.exists(fn): print('missing', fn, file=sys.stderr); continue
    for j, l in enumerate(open(fn, encoding='utf-8')):
        if j == 0: continue
        f = l.split('\t'); w = f[0]; n = W[i] * int(f[1])
        for ch in w: uc[ch] += n
        for p in zip(w, w[1:]): pc[p] += n
N = sum(uc.values()); P = sum(pc.values())
with open(chars_out, 'w', encoding='utf-8') as o:
    for (a, b), c in pc.items():
        if c < 1 or uc[a] <= 0 or uc[b] <= 0: continue
        pmi = math.log10((c / P) / ((uc[a] / N) * (uc[b] / N)))
        o.write(f'{a}\t{b}\t{max(-3.0, min(3.0, pmi)):.3f}\n')
print('char pairs', len(pc), 'chars', len(uc), file=sys.stderr)

# log10 P(t | q p) - log10 P(t | p), the counts weighted like the pairs
weight = dict(zip(SOURCES, W))
tri = collections.defaultdict(lambda: [0.0, 0]); used = set()
for s in SOURCES:
    fn = os.path.join(counts, 'tri-%s.tsv' % s)
    if not os.path.exists(fn): continue
    used.add(s)
    for l in open(fn, encoding='utf-8'):
        if l.startswith('#'): continue
        q, p, t, n = l.rstrip('\n').split('\t')
        r = tri[(q, p, t)]; r[0] += weight[s] * int(n); r[1] += int(n)
need_pairs = set(); need_prev = set()
for (q, p, t) in tri: need_pairs.add((q, p)); need_pairs.add((p, t)); need_prev.add(p)
pair = collections.Counter(); prev = collections.Counter()
# the denominators only from the sources the trigrams were counted in
idx = {i + 1 for i, s in enumerate(SOURCES) if s in used}
for l in open(ALL, encoding='utf-8'):
    x, y, k, n = l.rstrip('\n').split('\t'); k = int(k)
    if k not in idx: continue
    v = W[k - 1] * int(n)
    if (x, y) in need_pairs: pair[(x, y)] += v
    if x in need_prev: prev[x] += v
kept = 0
with open(trigrams_out, 'w', encoding='utf-8') as o:
    for (q, p, t), (wc, raw) in tri.items():
        if raw < MIN_RAW or not pair[(q, p)] or not pair[(p, t)] or not prev[p]: continue
        b = math.log10(min(1.0, wc / pair[(q, p)])) - math.log10(pair[(p, t)] / prev[p])
        if abs(b) < MIN_BONUS: continue
        o.write(f'{q}\t{p}\t{t}\t{max(-2.0, min(2.0, b)):.3f}\n'); kept += 1
print('trigrams', len(tri), 'kept', kept, 'sources', sorted(used), file=sys.stderr)
