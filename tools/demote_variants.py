# Simplified and Japanese forms stay typeable but list after every Big5 character of the same reading
# (2026-12-12 user rule): a variant that outscores the lowest Big5 single is moved just below it,
# keeping the variants' own order.
#   demote_variants.py DB
import sys, os, sqlite3, collections
var = set()
for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'sources', 'variants', 'simplified.tsv'), encoding='utf-8'):
    if l.startswith('#') or '\t' not in l: continue
    var.add(l.split('\t')[0])
db = sqlite3.connect(sys.argv[1])
rows = db.execute("select rowid, qstring, current, probability from unigrams where length(current) = 1 and length(qstring) = 2 and probability < 0").fetchall()
by = collections.defaultdict(list)
for r in rows: by[r[1]].append(r)
upd = []
for q, rs in by.items():
    trad = [p for _, _, c, p in rs if c not in var]
    if not trad: continue
    floor = min(trad)
    vs = sorted((r for r in rs if r[2] in var), key=lambda r: -r[3])
    for i, (rid, _, c, p) in enumerate(vs):
        np = min(p, floor - 0.01 * (i + 1))
        if np != p: upd.append((np, rid))
db.executemany("update unigrams set probability = ? where rowid = ?", upd)
db.commit()
print("variant singles moved below Big5", len(upd))
