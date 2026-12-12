# Fold variant forms (tools/variants.py) into their base form at the statistics level:
# the base form gets the summed mass, and a variant used as context predicts like its base.
import sys, collections, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import variants as V
src, dst = sys.argv[1], sys.argv[2]
uni = {}
for l in open(src + '/uni.tsv', encoding='utf8'):
    w, p = l.rstrip('\n').split('\t'); uni[w] = float(p)
def base(w):
    b = V.base(w)
    return b if b != w and b in uni else w
merged = collections.defaultdict(float)
for w, p in uni.items(): merged[base(w)] += p
variants = {w: base(w) for w in uni if base(w) != w}
print('variant words folded:', len(variants), list(variants.items())[:12])
# a simplified form is not a word of its own: no mass and no context rows
dropped = {w for w in variants if any(c in V.SIMPLIFIED for c in w)}
with open(dst + '/uni.tsv', 'w', encoding='utf8') as f:
    for w, p in uni.items():
        if w in dropped: continue
        f.write('%s\t%.6g\n' % (w, merged[w] if w not in variants else p))   # a variant keeps its own mass, unmerged
if os.path.exists(src + '/uni-start.tsv'):
    st = {}
    for l in open(src + '/uni-start.tsv', encoding='utf8'):
        w, p = l.rstrip('\n').split('\t'); st[w] = float(p)
    smerged = collections.defaultdict(float)
    for w, p in st.items(): smerged[base(w)] += p
    with open(dst + '/uni-start.tsv', 'w', encoding='utf8') as f:
        for w, p in st.items():
            if w in dropped: continue
            f.write('%s\t%.6g\n' % (w, smerged[w] if w not in variants else p))
if os.path.exists(src + '/uni-end.tsv'):
    # a ratio, not a mass: each spelling keeps its own
    with open(dst + '/uni-end.tsv', 'w', encoding='utf8') as f:
        for l in open(src + '/uni-end.tsv', encoding='utf8'):
            if l.split('\t', 1)[0] not in dropped: f.write(l)
# joint mass per (base prev, base cur): P(cur|prev) weighted by the prev's own unigram mass
joint = collections.defaultdict(float); n = 0
plain = open(dst + '/bi.tsv', 'w', encoding='utf8')
touched = set(variants) | set(variants.values())
for l in open(src + '/bi.tsv', encoding='utf8'):
    a, b, p = l.rstrip('\n').split('\t')
    if a not in touched and b not in touched: plain.write(l); continue
    ba, bb = variants.get(a, a), variants.get(b, b)
    joint[(ba, bb)] += float(p) * uni.get(a, 0.0)
for (a, b), j in joint.items():
    if not merged[a]: continue
    p = j / merged[a]
    plain.write('%s\t%s\t%.6g\n' % (a, b, p)); n += 1
    for v, bv in variants.items():
        if bv == a and v not in dropped: plain.write('%s\t%s\t%.6g\n' % (v, b, p)); n += 1
plain.close(); print('rewritten rows', n)
