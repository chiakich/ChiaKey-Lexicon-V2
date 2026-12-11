# Sentences right per test set, on one split. With two names, the paired comparison:
# A right where B is wrong and the reverse, with an exact McNemar p-value.
#   compare.py A [B] [--split dev|test|all]   (default dev; test is looked at once per release)
import sys, os, hashlib, math, collections
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
args = sys.argv[1:]; split = 'dev'
if '--split' in args:
    i = args.index('--split'); split = args[i + 1]; del args[i:i + 2]
T = os.environ.get('ENGINE_REPO', ROOT + '/../ChiaKey') + '/tmp'
FOLD = str.maketrans("嘗周臺裏", "嚐週台裡")   # spellings the MOE dictionary accepts either way; every set scores them as equal

def part(sentence):
    # fixed by the sentence alone, so a set keeps its split when it grows
    return 'test' if hashlib.sha1(sentence.encode()).digest()[0] & 1 else 'dev'

# Rows whose expected text is itself wrong, found by a review that never saw engine output (private, under $T)
EXCLUDE = collections.defaultdict(set)
if os.path.exists(T + '/benchmark/gold-exclude.tsv'):
    for l in open(T + '/benchmark/gold-exclude.tsv', encoding='utf-8'):
        f = l.rstrip('\n').split('\t')
        if len(f) >= 2 and f[0] != 'set': EXCLUDE[f[0]].add(f[1])

def gold(path, k):
    out = []
    for l in open(path, encoding='utf-8'):
        if l.startswith('#') or not l.strip(): continue
        e = l.split('\t')[1]
        if e in EXCLUDE[k]: continue
        if split == 'all' or part(e) == split: out.append(e)
    return out

def wrong(name, k, fold):
    # a sentence can appear twice with different readings (慢慢地走), so mismatches are counted
    p = '%s/out/eval-%s/%s.tsv' % (ROOT, name, k); w = collections.Counter()
    for l in open(p, encoding='utf-8'):
        if l.startswith('#'): continue
        e, g = l.rstrip('\n').split('\t')[:2]
        if not (fold and e.translate(FOLD) == g.translate(FOLD)): w[e] += 1
    return w

def marks(sents, w):
    w = w.copy(); out = []
    for e in sents:
        out.append(w[e] <= 0); w[e] -= 1
    return out

def p_mcnemar(b, c):
    n = b + c
    if n == 0: return 1.0
    k = min(b, c)
    s = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * s)

tot = [0, 0, 0, 0]
for l in open(ROOT + '/eval/sets.tsv', encoding='utf-8'):
    if l.startswith('#') or not l.strip(): continue
    k, g = l.rstrip('\n').split('\t')
    g = g.replace('$T', T).replace('$E', ROOT + '/eval')
    if not os.path.exists(g): continue
    sents = gold(g, k); fold = True
    ma = marks(sents, wrong(args[0], k, fold)); ra = sum(ma)
    if len(args) == 1:
        print('%-10s %5d / %d' % (k, ra, len(sents))); continue
    mb = marks(sents, wrong(args[1], k, fold)); rb = sum(mb)
    b = sum(1 for x, y in zip(ma, mb) if x and not y)
    c = sum(1 for x, y in zip(ma, mb) if y and not x)
    tot = [tot[0] + ra, tot[1] + rb, tot[2] + b, tot[3] + c]
    print('%-10s %5d %5d  A-only %3d  B-only %3d  p=%.3f' % (k, ra, rb, b, c, p_mcnemar(b, c)))
if len(args) == 2:
    print('%-10s %5d %5d  A-only %3d  B-only %3d  p=%.3f  (%s split)' % ('all', tot[0], tot[1], tot[2], tot[3], p_mcnemar(tot[2], tot[3]), split))
