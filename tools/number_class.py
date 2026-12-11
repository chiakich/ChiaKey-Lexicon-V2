# Numerals are an open class: 六十五 is rare, so "六十五 塊" has no pair row
# and 快 wins on its unigram. Every numeral therefore shares what follows
# numerals in general, mixed in more strongly the rarer the numeral is.
#   number_class.py LM_DIR LEXICON_DB   (NUM_FOLLOWERS: counts from tools/number_followers.py)
import sys, os, sqlite3, collections
lm, lexicon = sys.argv[1], sys.argv[2]
FLOOR = 0.5; TOP = 300
DIGITS = set('一二三四五六七八九十百千萬億兩零幾')
def numeral(w): return bool(w) and all(c in DIGITS for c in w)
uni = {}
for l in open(lm + '/uni.tsv', encoding='utf-8'):
    w, p = l.rstrip('\n').split('\t'); uni[w] = float(p)
db = sqlite3.connect('file:%s?mode=ro' % lexicon, uri=True)
nums = {w for w, in db.execute("select distinct current from unigrams") if numeral(w)}
rows = collections.defaultdict(dict); joint = collections.Counter(); mass = 0.0
tmp = lm + '/bi.tsv.tmp'
with open(tmp, 'w', encoding='utf-8') as out:
    for l in open(lm + '/bi.tsv', encoding='utf-8'):
        a, b, p = l.rstrip('\n').split('\t')
        if a in nums:
            rows[a][b] = float(p); joint[b] += uni.get(a, 0.0) * float(p)
        else: out.write(l)
    mass = sum(uni.get(a, 0.0) for a in rows)
    cls = {b: j / mass for b, j in joint.most_common(TOP)}
    # followers of digit-written numbers, when counted (tools/number_followers.py)
    fp = os.environ.get("NUM_FOLLOWERS")
    if fp and os.path.exists(fp):
        fc = collections.Counter()
        for l in open(fp, encoding='utf-8'):
            w, c = l.rstrip('\n').split('\t'); fc[w] = int(c)
        tot = sum(fc.values()); cls = {b: c / tot for b, c in fc.most_common(TOP) if b in uni}
    n = 0
    for a in nums:
        own = rows.get(a, {})
        for b in set(own) | set(cls):
            # one floor for every numeral, so a rare one (億) never out-scores a common one (一)
            p = max(own.get(b, 0.0), FLOOR * cls.get(b, 0.0))
            if p > 0: out.write('%s\t%s\t%.6g\n' % (a, b, p)); n += 1
os.replace(tmp, lm + '/bi.tsv')
print('numerals', len(nums), 'with pairs', len(rows), 'class followers', len(cls), 'rows written', n, 'top', ' '.join(list(cls)[:25]))
