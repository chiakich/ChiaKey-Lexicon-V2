# Display order for the single characters of each reading: the 倚天 DOS order first (below), then by how often the character is used
# with that reading anywhere, words included, not by how often it stands alone (意 is rarely a
# word by itself, so by probability it sits below 一, 億 and 亦 under ㄧˋ).
# Written as its own table; the probabilities are left alone. Using usage as the probability
# instead moved 意 up but cost sentences on dev (36 fixed / 62 broken; blends of the two cost
# 9/18 to 22/38), because standing alone is what a sentence needs (店 over 電 after 這家).
#   char_order.py DB
import sys, os, sqlite3, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpmf
SANDHI = {'一': ('ㄧˊ', 'ㄧˋ'), '不': ('ㄅㄨˊ',)}
sandhi = {(c, bpmf.qstring(r)) for c, rs in SANDHI.items() for r in rs}
db = sqlite3.connect(sys.argv[1])
rows = db.execute("select qstring, current, probability from unigrams where probability < 0").fetchall()
use = collections.defaultdict(float)
for q, w, p in rows:
    if len(q) != 2 * len(w): continue
    for i, c in enumerate(w):
        k = (c, q[2 * i:2 * i + 2])
        # a sandhi reading counts only where the character stands alone
        if k in sandhi and len(w) > 1: continue
        use[k] += 10 ** p
single = collections.defaultdict(dict)
for q, w, p in rows:
    if len(w) == 1 and len(q) == 2: single[q][w] = max(p, single[q].get(w, -99))
# 傳統注音 picks one syllable at a time, so it shows the 倚天 DOS (ㄅ半) order users know;
# characters that order lacks follow, by usage
# CHAR_ORDER picks the table (build.sh); the user rule is the IMD order exactly, nothing reordered within it
order_file = os.environ.get('CHAR_ORDER') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'sources', 'order', 'eten-dos-order.tsv')
eten = {}
for l in open(order_file, encoding='utf8'):
    if l.startswith('#'): continue
    r, cs = l.rstrip('\n').split('\t')
    try: q = bpmf.qstring(r)
    except Exception: continue
    eten[q] = {c: i for i, c in enumerate(dict.fromkeys(cs))}
# after the order table's own characters: Big5 by usage, then simplified and Japanese forms
var = set()
for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'sources', 'variants', 'simplified.tsv'), encoding='utf-8'):
    if not l.startswith('#') and '\t' in l: var.add(l.split('\t')[0])
out = []
for q, v in single.items():
    e = eten.get(q, {})
    for i, w in enumerate(sorted(v, key=lambda w: (w not in e, e.get(w, 0), w in var, -use[(w, q)], -v[w], w))):
        out.append((q, w, i))
db.execute("drop table if exists single_char_order")
db.execute("create table single_char_order (qstring text not null, current text not null, rank integer not null, primary key (qstring, current))")
db.executemany("insert into single_char_order values (?,?,?)", out)
db.commit()
print("single_char_order rows", len(out))
