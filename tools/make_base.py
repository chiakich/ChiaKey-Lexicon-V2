# Builds the base database (words, readings, engine tables) from sources/.
#   make_base.py OUT_DB
import sys, os, glob, json, sqlite3, hashlib
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = ROOT + '/sources'
# V1 tiers, kept so readings and unseen-word mapping see the same scores as before
HOT_V1 = {'strong30': -1.9, 'strong14': -2.1, 'active': -2.4, 'decay': -2.6, 'cooling': -2.8, 'dormant': -3.0}

def rows(path):
    for l in open(path, encoding='utf-8'):
        if not l.startswith('#') and l.strip(): yield l.rstrip('\n').split('\t')

out = sys.argv[1]
if os.path.exists(out): os.remove(out)
db = sqlite3.connect(out)
db.execute("PRAGMA journal_mode=OFF"); db.execute("PRAGMA synchronous=OFF")
db.executescript(open(S + '/engine/schema.sql').read())
db.execute("CREATE TABLE chiaki_db_metadata (key, value)")
db.execute("CREATE INDEX chiaki_db_metadata_index ON chiaki_db_metadata (key)")
db.execute("CREATE TABLE chiaki_db_sources (source, kind, sha256, seen, added, skipped)")

used = []
def note(path, kind, n):
    used.append((os.path.relpath(path, S), kind, hashlib.sha256(open(path, 'rb').read()).hexdigest(), n, n, 0))

for path in sorted(glob.glob(S + '/engine/*.tsv')):
    t = os.path.basename(path)[:-4]
    if t.startswith('bpmf-cin-'): continue   # read by finish_tables.py
    if t == 'unigrams':
        r = [(q, w, float(p), 0.0) for q, w, p in rows(path)]
        db.executemany("insert into unigrams values(?,?,?,?)", r)
    else:
        r = [l.rstrip('\n').split('\t') for l in open(path, encoding='utf-8')]
        db.executemany('insert into "%s" values(?,?)' % t, r)
    note(path, 'engine', len(r))
path = S + '/engine/prepopulated_service_data.json'
r = json.load(open(path, encoding='utf-8'))
db.executemany("insert into prepopulated_service_data values(?,?)", r); note(path, 'engine', len(r))

for path in sorted(glob.glob(S + '/lexicon/*.tsv')):
    r = [(q, w, float(p), 0.0) for q, w, p, _ in rows(path)]
    db.executemany("insert into unigrams values(?,?,?,?)", r); note(path, 'lexicon', len(r))
path = S + '/hotwords/hotwords.tsv'
r = [(f[1], f[0], HOT_V1[f[2]], 0.0) for f in rows(path)]
db.executemany("insert into unigrams values(?,?,?,?)", r); note(path, 'hotwords', len(r))

db.executemany("insert into chiaki_db_sources values(?,?,?,?,?,?)", used)
n = db.execute("select count(*) from unigrams").fetchone()[0]
db.executemany("insert into chiaki_db_metadata values(?,?)",
               [('schema_version', '1'), ('generator', 'ChiaKey-Lexicon-V2 tools/make_base.py'), ('unigram_count', str(n))])
db.commit(); db.execute("vacuum"); db.close()
print("base unigrams", n)
