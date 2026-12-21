# Last build step: fixes the unigram row order and derives the tables that follow from it.
#   finish_tables.py OUT_DB BASE_DB
# The walker keeps tied candidates in row order (stable sort), so ties are broken here on
# purpose: by the base weight, then by the word.
import sys, os, sqlite3
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
E = ROOT + '/sources/engine'
out, base = sys.argv[1], sys.argv[2]
db = sqlite3.connect(out)
db.execute("PRAGMA journal_mode=OFF"); db.execute("PRAGMA synchronous=OFF")
db.execute("attach ? as b", (base,))
db.execute("create temp table bw as select qstring, current, max(probability) w from b.unigrams group by qstring, current")
db.execute("create temp table u as select u.qstring, u.current, u.probability, u.backoff from unigrams u "
           "left join bw on bw.qstring = u.qstring and bw.current = u.current "
           "order by u.qstring, u.probability desc, coalesce(bw.w, -99) desc, u.current")
db.execute("delete from unigrams")
db.execute("insert into unigrams select * from temp.u")

def tsv(name):
    return [l.rstrip('\n').split('\t') for l in open(E + '/' + name, encoding='utf-8')]

# The plain bopomofo module lists every word under its reading, best first.
db.execute("delete from \"Mandarin-bpmf-cin\"")
db.executemany("insert into \"Mandarin-bpmf-cin\" values(?,?)", tsv('bpmf-cin-properties.tsv'))
db.execute("insert into \"Mandarin-bpmf-cin\" select qstring, current from temp.u where current <> ''")
db.executemany("insert into \"Mandarin-bpmf-cin\" values(?,?)", sorted(tsv('bpmf-cin-extra.tsv'), key=lambda r: r[0]))
# Ext-B characters 傳統注音 adds on request; those the table above already lists stay there.
db.execute("delete from \"ExtensionB-bpmf\" where exists (select 1 from \"Mandarin-bpmf-cin\" m "
           "where m.key = \"ExtensionB-bpmf\".key and m.value = \"ExtensionB-bpmf\".value)")

# Associated phrases: after a typed head character, the tails of 2-4 character words that
# start with it. Only words the corpus or the hotword list gives a probability above the
# unseen-word floor qualify (V1's -6 cut on its own scale kept a similar 220k tails).
FLOOR = -8.0; MAX_TAILS = 200; BAN = ('媽的',)
tails = {}
for w, p in db.execute("select current, max(probability) from unigrams where current <> '' group by current"):
    if p <= FLOOR or not 2 <= len(w) <= 4 or any(x in w for x in BAN): continue
    h, t = w[0], w[1:]
    if not 0x3000 <= ord(h) <= 0xff00 or ',' in t or any(ord(c) < 32 for c in t): continue
    d = tails.setdefault(h, {}); d[t] = max(d.get(t, p), p)
rows = []
for h in sorted(tails):
    ts = sorted(tails[h].items(), key=lambda x: (-x[1], x[0]))[:MAX_TAILS]
    rows.append((h, ','.join(t for t, _ in ts)))
db.execute("delete from associated_phrases")
db.executemany("insert into associated_phrases values(?,?)", rows)
for k, v in (('unigram_count', "select count(*) from unigrams"),
             ('associated_phrase_head_count', "select count(*) from associated_phrases"),
             ('extension_b_count', "select count(*) from \"ExtensionB-bpmf\"")):
    db.execute("delete from chiaki_db_metadata where key=?", (k,))
    db.execute("insert into chiaki_db_metadata values(?, (%s))" % v, (k,))
db.commit(); db.execute("vacuum"); db.close()
print("associated phrase heads", len(rows), "tails", sum(len(v.split(',')) for _, v in rows))
