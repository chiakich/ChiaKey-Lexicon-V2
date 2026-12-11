# Per-source counts -> weighted unigram, sentence-start prior and conditional probabilities.
#   combine.py MERGED_PAIRS OUT_DIR WEIGHTS START_WEIGHTS   (SOURCES: names, in weight order)
import sys, os
src, dst = sys.argv[1], sys.argv[2]
W = [float(x) for x in sys.argv[3].split(',')]
SW = [float(x) for x in sys.argv[4].split(',')]
SOURCES = os.environ['SOURCES'].split(',')

def groups():
    cur = None; rows = {}
    for l in open(src, encoding='utf8'):
        a, b, k, c = l.rstrip('\n').split('\t')
        if a != cur:
            if cur is not None: yield cur, rows
            cur, rows = a, {}
        r = rows.setdefault(b, [0.0, 0])
        r[0] += W[int(k) - 1] * int(c); r[1] += int(c)
    if cur is not None: yield cur, rows

with open(dst + '/bi.tsv', 'w', encoding='utf8') as f:
    for a, rows in groups():
        ca = sum(r[0] for r in rows.values())
        if ca <= 0: continue
        for b, (wc, raw) in rows.items():
            if raw >= 2 and wc > 0: f.write('%s\t%s\t%.6g\n' % (a, b, wc / ca))

# Unigrams come from true token counts: pair sums miss sentence-final tokens.
def prior(weights, out):
    p = {}; tot = 0.0
    for i, name in enumerate(SOURCES):
        for n, l in enumerate(open(os.path.dirname(src) + '/uni-%s.tsv' % name, encoding='utf8')):
            if n == 0: continue
            w, c = l.split('\t')[:2]; v = weights[i] * int(c)
            if v > 0: p[w] = p.get(w, 0.0) + v; tot += v
    with open(out, 'w', encoding='utf8') as f:
        for a, c in p.items(): f.write('%s\t%.6g\n' % (a, c / tot))
    return len(p)

print('words', prior(W, dst + '/uni.tsv'))
# The first word of a sentence has no context to correct a chat-heavy mix (及/極, 採/彩).
prior(SW, dst + '/uni-start.tsv')

# With per-source counts of the first word of each Han run, starts use how runs really begin,
# mixed with the reweighted unigram so a word never seen first can still start a sentence.
SC = os.environ.get('START_COUNTS', '')
if SC:
    mix = float(os.environ.get('START_MIX', '0.9'))
    st = {}; runs = 0.0
    for i, name in enumerate(SOURCES):
        for n, l in enumerate(open(SC + '/start-%s.tsv' % name, encoding='utf8')):
            w, c = l.rstrip('\n').split('\t')[:2]
            if n == 0: runs += SW[i] * int(c); continue
            st[w] = st.get(w, 0.0) + SW[i] * int(c)
    base = {}
    for l in open(dst + '/uni-start.tsv', encoding='utf8'):
        w, p = l.rstrip('\n').split('\t'); base[w] = float(p)
    with open(dst + '/uni-start.tsv', 'w', encoding='utf8') as f:
        for w, p in base.items(): f.write('%s\t%.6g\n' % (w, mix * st.get(w, 0.0) / runs + (1 - mix) * p))
    print('start counts', len(st), 'runs', int(runs))
