# Display order for the single characters of each reading: by how often the character is used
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
out = []
for q, v in single.items():
    for i, w in enumerate(sorted(v, key=lambda w: (-use[(w, q)], -v[w], w))):
        out.append((q, w, i))
db.execute("drop table if exists single_char_order")
db.execute("create table single_char_order (qstring text not null, current text not null, rank integer not null, primary key (qstring, current))")
db.executemany("insert into single_char_order values (?,?,?)", out)
db.commit()
print("single_char_order rows", len(out))
