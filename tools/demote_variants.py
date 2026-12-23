# Simplified and Japanese forms stay typeable but list after every Big5 character of the same reading
# (2026-12-12 user rule): a variant that outscores the lowest Big5 single is moved just below it,
# keeping the variants' own order. The characters of character-supplements.tsv go between the two, and
# lose their bigrams: unseen ones get a floor above seen rare ones (屗 would replace 顢 for ㄇㄢ).
# Even the ones in real use: with their bigrams, 瓩 took 千克 and 磘 took 瓦窯.
#   demote_variants.py DB
import sys, os, sqlite3, collections
var = set()
for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'sources', 'variants', 'simplified.tsv'), encoding='utf-8'):
    if l.startswith('#') or '\t' not in l: continue
    var.add(l.split('\t')[0])
supplements = set()
for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'sources', 'lexicon', 'character-supplements.tsv'), encoding='utf-8'):
    if not l.startswith('#') and '\t' in l: supplements.add(l.split('\t')[1])
db = sqlite3.connect(sys.argv[1])
rows = db.execute("select rowid, qstring, current, probability from unigrams where length(current) = 1 and length(qstring) = 2 and probability < 0").fetchall()
by = collections.defaultdict(list)
for r in rows: by[r[1]].append(r)
upd = []
for q, rs in by.items():
    trad = [p for _, _, c, p in rs if c not in var and c not in supplements]
    if trad:
        floor = min(trad)
        for group in (supplements, var - supplements):
            members = sorted((r for r in rs if r[2] in group), key=lambda r: -r[3])
            scores = [min(p, floor - 0.01 * (i + 1)) for i, (_, _, _, p) in enumerate(members)]
            upd += [(np, m[0]) for np, m in zip(scores, members) if np != m[3]]
            floor = min([floor] + scores)
db.executemany("update unigrams set probability = ? where rowid = ?", upd)
marks = ",".join("?" * len(supplements))
lost = db.execute("delete from bigrams where current in (%s) or previous in (%s)" % (marks, marks), tuple(supplements) * 2).rowcount
db.commit()
print("variant and supplement singles moved below Big5", len(upd), "supplement bigrams dropped", lost)
