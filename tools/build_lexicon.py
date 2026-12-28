# Writes real log10 probabilities into a copy of the base lexicon. Bigram rows hold
# log10(mu*Bi + (1-mu)*Uni) and backoff is log10(1-mu), so the walker's
# max(bigram, unigram + backoff) equals linear interpolation.
#   build_lexicon.py BASE_DB OUT_DB LM_DIR MU
# Environment: MAPCAP, SECCAP, READING_COUNTS, RC_MIN, WORD_READING_FIXES, CHAR_READINGS, VARIANT_POLICY, OVERLAY, HOTWORDS, START_GAP, END_WEIGHT, END_FLOOR
import sys, sqlite3, math, shutil, os, bisect, itertools
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import variants as V
src_db, out_db, lmdir, mu = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4])
env = os.environ.get
shutil.copyfile(src_db, out_db)
db = sqlite3.connect(out_db)
db.execute("PRAGMA journal_mode=OFF"); db.execute("PRAGMA synchronous=OFF")
uni0 = {}
for l in open(lmdir + '/uni.tsv', encoding='utf-8'):
    w, p = l.rstrip('\n').split('\t'); uni0[w] = float(p)
rows = db.execute("select rowid, qstring, current, probability from unigrams where probability < 0").fetchall()
_extras = set()
for _l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'sources', 'lexicon', 'chiaki-punctuation-extras.tsv'), encoding='utf-8'):
    if not _l.startswith('#') and _l.strip(): _extras.add(tuple(_l.split('\t')[:2]))
extra_rows = sorted((r for r in rows if (r[1], r[2]) in _extras), key=lambda r: r[0])
rows = [r for r in rows if (r[1], r[2]) not in _extras]
qrows = {}
for rid, q, w, p in rows:
    if q.startswith('_punctuation_'): qrows.setdefault(q, []).append(rid)
byword = {}
for rid, q, w, p in rows: byword.setdefault(w, []).append((rid, q, p))

# Words the corpus never shows: base-lexicon score mapped to a probability by quantile.
shared = [(max(p for _, _, p in v), math.log10(uni0[w])) for w, v in byword.items() if w in uni0 and uni0[w] > 1.5e-8]
xs = sorted(a for a, _ in shared); ys = sorted(b for _, b in shared)
def qmap(s):
    i = min(bisect.bisect_left(xs, s), len(ys) - 1); return ys[i]
# the base lexicon's gaps between a word's readings, stretched to the real log scale
k = (ys[int(len(ys)*.9)] - ys[int(len(ys)*.1)]) / (xs[int(len(xs)*.9)] - xs[int(len(xs)*.1)])
print("reading-gap scale", round(k, 3), flush=True)
MAPCAP = float(env("MAPCAP", "0")); SECCAP = float(env("SECCAP", "0"))

# Measured per-reading counts (tools/reading_counts.py) replace the gaps where the sample is large enough.
rcount = {}
if env("READING_COUNTS"):
    for l in open(env("READING_COUNTS"), encoding='utf-8'):
        c, q, n = l.rstrip('\n').split('\t'); rcount.setdefault(c, {})[q] = int(n)
RC_MIN = int(env("RC_MIN", "30")); measured = 0

# Hotwords are new, so the corpus rarely has them. A hot word sits near where a rare word
# is typed best (-4.5); one that has cooled drifts back to the unseen-word floor, or it
# steals sentences (醫護 -> 一護).
HOT = {'strong30': -4.0, 'strong14': -4.3, 'active': -4.5, 'decay': -6.0, 'cooling': -7.0, 'dormant': -8.0}
hot = {}
if env("HOTWORDS"):
    for l in open(env("HOTWORDS"), encoding='utf-8'):
        if l.startswith('#') or not l.strip(): continue
        f = l.rstrip('\n').split('\t'); hot[f[0]] = HOT[f[2]]
share = {}
prob = {}   # (word, qstring) -> linear P
upd = []; mapped = 0
for w, v in byword.items():
    top = max(p for _, _, p in v)
    if w in uni0 and uni0[w] > 1.5e-8: lp = math.log10(uni0[w])
    else: lp = min(qmap(top), MAPCAP); mapped += 1
    if w in hot: lp = max(lp, hot[w])
    for rid, q, p in v:
        l = lp + k * (p - top)
        sh = 10 ** (k * (p - top))
        if SECCAP and len(w) == 1 and p < top - 1e-9 and sh > SECCAP:
            sh = SECCAP; l = lp + math.log10(SECCAP)   # a character's minor reading keeps only a sliver of its mass
        rc = rcount.get(w)
        if rc and len(v) > 1 and sum(rc.values()) >= RC_MIN:
            best = max(rc.values()); n = rc.get(q, 0)
            # an unseen reading is rarer than one in the sample, and never above its old share
            sh = max(max(n / best, 1e-3) if n else min(sh, 0.5 / best, 0.01), 1e-3)
            l = lp + math.log10(sh); measured += 1
        prob[(w, q)] = 10 ** l; share[(w, q)] = sh; upd.append((l, rid))
if rcount: print("readings set from measured counts", measured, flush=True)

# A hot word stays just below a common word at its reading (簡婕 after 簡潔), so the
# trend never takes the everyday word's slot; spellings of the hot word itself don't count.
HOT_COMMON = float(env("HOT_COMMON", "-5.5")); HOT_GAP = float(env("HOT_GAP", "0.3"))
if hot:
    same = {frozenset(p) for p in (('台', '臺'), ('勛', '勳'))} | {frozenset(p) for p in V.WORDS if len(p[0]) == 1 == len(p[1])}
    def spelling(a, b): return len(a) == len(b) and all(x == y or frozenset((x, y)) in same for x, y in zip(a, b))
    lrow0 = {rid: l for l, rid in upd}; byq = {}
    for w, v in byword.items():
        if len(w) > 1:
            for rid, q, _ in v: byq.setdefault(q, []).append((w, rid))
    capped = 0
    for q, ws in byq.items():
        for w, rid in ws:
            if w not in hot: continue
            top = max((lrow0[r] for o, r in ws if o not in hot and not spelling(w, o)), default=None)
            if top is not None and top >= HOT_COMMON and lrow0[rid] > top - HOT_GAP:
                l = top - HOT_GAP; prob[(w, q)] = 10 ** l; upd.append((l, rid)); capped += 1
    print("hot words kept below a common homophone", capped, flush=True)

# A word spelt with a variant form (是甚麼) must not beat the preferred spelling:
# the preferred form gets a row at the same reading, the variant stays one decade below.
lrow = {rid: l for l, rid in upd}; added = []
for w, v in list(byword.items()):
    b = V.base_word(w)
    if b == w: continue
    bl = {q: lrow[rid] for rid, q, _ in byword.get(b, []) if rid is not None}
    for rid, q, p in v:
        lv = lrow[rid]
        if q not in bl:
            foreign = any(c in V.SIMPLIFIED for c in w)
            # a simplified character's readings are unreliable (组 under ㄑㄩ): copied only for whole words
            if foreign and len(w) == 1: continue
            bl[q] = lv if foreign else (max(max(bl.values()), lv) if bl else lv)
            added.append((q, b, bl[q])); byword.setdefault(b, []).append((None, q, p))
            prob[(b, q)] = 10 ** bl[q]; share[(b, q)] = 1.0
        lrow[rid] = min(lv, bl[q] - 1.0); prob[(w, q)] = 10 ** lrow[rid]

# Readings a word is typed with but the base lexicon lacks (還被 as ㄏㄞˊ ㄅㄟˋ), added beside an existing one.
fixed = 0
fixes = env("WORD_READING_FIXES")
for fx in (fixes.split(':') if fixes else []):
    for l in open(fx, encoding='utf-8'):
        if l.startswith('#') or not l.strip(): continue
        got, w, old = l.rstrip('\n').split('\t'); v = byword.get(w, [])
        src = next((x for x in v if x[1] == old), None)
        if not src or any(x[1] == got for x in v): continue
        lo = lrow[src[0]] if src[0] is not None else math.log10(prob[(w, old)])
        added.append((got, w, lo)); v.append((None, got, src[2]))
        prob[(w, got)] = 10 ** lo; share[(w, got)] = share[(w, old)]; fixed += 1
if fixes: print("word readings added", fixed, flush=True)

# Character-level readings people type (檔 as ㄉㄤˋ), spread to every word reading that has
# the character at the lexicon's reading.
if env("CHAR_READINGS"):
    import bpmf
    alt = {}
    for l in open(env("CHAR_READINGS"), encoding='utf-8'):
        if l.startswith('#') or not l.strip(): continue
        f = l.rstrip('\n').split('\t')
        alt.setdefault(f[0], []).append((bpmf.qstring(f[1]), bpmf.qstring(f[2]), f[3:4] == ['secondary']))
    # a secondary reading only fills a gap: it raises no row and stays below the words really read that way (上漆 over 上期)
    native = {}
    for w, v in byword.items():
        for rid, q, _ in v:
            if rid is not None: native.setdefault(q, []).append((w, rid))
    SEC_GAP = float(env("SECONDARY_GAP", "0.3"))
    spread = 0
    for w, v in list(byword.items()):
        if not any(c in alt for c in w): continue
        have = {x[1] for x in v}
        for rid, q, p in list(v):
            if len(q) != 2 * len(w): continue
            # match the lexicon's own reading, so a pair of opposite rules (個) adds both rather than cancelling
            hits = [(i, a2, sec) for i, c in enumerate(w) for a1, a2, sec in alt.get(c, ()) if q[2 * i:2 * i + 2] == a1]
            # every combination of the matched characters, so 檔期 keeps ㄉㄤˋ ㄑㄧˊ beside ㄉㄤˋ ㄑㄧ
            combos = [cb for n in range(1, len(hits) + 1) for cb in itertools.combinations(hits, n)] if len(hits) <= 4 else [tuple(hits)]
            for cb in combos:
                new = list(q[i:i + 2] for i in range(0, len(q), 2))
                for i, a2, _ in cb: new[i] = a2
                got = ''.join(new); secondary = any(sec for _, _, sec in cb)
                if got == q: continue
                lo = lrow[rid] if rid is not None else math.log10(prob[(w, q)])
                if secondary:
                    if got in have: continue
                    rivals = [lrow[r] for o, r in native.get(got, ()) if o != w]
                    if rivals: lo = min(lo, max(rivals) - SEC_GAP)
                if got in have:
                    # an existing row for the typed reading is raised to the same score (得 under ㄉㄜ˙)
                    for j, (rj, qj, pj) in enumerate(v):
                        if qj == got and rj is not None and lrow[rj] < lo:
                            lrow[rj] = lo; prob[(w, got)] = 10 ** lo; share[(w, got)] = share[(w, q)]; spread += 1
                    continue
                added.append((got, w, lo)); v.append((None, got, p)); have.add(got)
                prob[(w, got)] = 10 ** lo; share[(w, got)] = share[(w, q)]; spread += 1
    print("character readings spread to", spread, "word readings", flush=True)

# The OpenCC t2tw variant policy names a standard form for each pair. It holds
# unless the corpus clearly writes the other form more often (污染 over 汙染).
demoted = kept_usage = 0
policy = env("VARIANT_POLICY")
if policy:
    rowof = {(w, q): rid for w, v in byword.items() for rid, q, _ in v if rid is not None}
    for l in open(policy, encoding='utf-8'):
        if l.startswith('#'): continue
        f = l.rstrip('\n').split('\t')
        q, w, b = f[0], f[1], f[3].split(',')[-1]
        rv, rb = rowof.get((w, q)), rowof.get((b, q))
        if rv is None or rb is None: continue
        if uni0.get(w, 0.0) > uni0.get(b, 0.0): kept_usage += 1; continue
        if lrow[rv] > lrow[rb] - 0.3:
            lrow[rv] = lrow[rb] - 0.3; prob[(w, q)] = 10 ** lrow[rv]; demoted += 1
    print("variant policy: demoted", demoted, "left to usage", kept_usage, flush=True)

# The symbol table (Ctrl+0) is browsed, so it keeps its source order: word scores put 卅 and 十
# before 、 and tied every unseen symbol.
table = sorted((r for r in rows if r[1] == '_punctuation_list'), key=lambda r: (-r[3], r[0]))
for i, (rid, q, w, p) in enumerate(table): lrow[rid] = -8.0 - 1e-4 * i

# Candidates added to punctuation keys go after the existing ones in file order. They stay out of
# the rescoring above, which would tie these unseen symbols and move their symbol-table rows.
pext = {}
for rid, q, w, p in extra_rows:
    pext.setdefault(q, []).append(rid)
for q, rids in pext.items():
    old = [lrow[r] for r in qrows.get(q, []) if r in lrow]
    start = min(old) if old else -8.0
    for i, rid in enumerate(rids):
        lrow[rid] = start - 1e-4 * (i + 1)

upd = [(l, rid) for rid, l in lrow.items()]
db.executemany("update unigrams set probability=? where rowid=?", upd)
db.executemany("insert into unigrams (qstring, current, probability, backoff) values(?,?,?,0)", added)
db.execute("update unigrams set backoff=?", (math.log10(1 - mu),))
print("unigram rows", len(upd), "added", len(added), "mapped by quantile", mapped, "of", len(byword), flush=True)

db.execute("delete from bigrams")
readings = {w: [q for _, q, _ in v] for w, v in byword.items()}
n = 0; batch = []
for l in open(lmdir + '/bi.tsv', encoding='utf-8'):
    prev, cur, p = l.rstrip('\n').split('\t'); p = float(p)
    rc = readings.get(cur)
    if not rc: continue
    rp = readings.get(prev); pv = prev
    if not rp: continue
    for qc in rc:
        s = math.log10(mu * (p * share[(cur, qc)]) + (1 - mu) * prob[(cur, qc)])
        for qp in rp:
            batch.append((qp + ' ' + qc, pv, cur, s)); n += 1
    if len(batch) > 200000:
        db.executemany("insert into bigrams values(?,?,?,?)", batch); batch = []
db.executemany("insert into bigrams values(?,?,?,?)", batch)

if env("OVERLAY"):
    # hand-reviewed pairs outrank every statistical row of the same (reading, previous) group
    db.execute("create index bg_g on bigrams(qstring, previous)")
    k2 = 0
    for path in env("OVERLAY").split(':'):
        for l in open(path, encoding='utf-8'):
            if l.startswith('#') or not l.strip(): continue
            q, pv, cur, _ = l.rstrip('\n').split('\t')
            # a pair written with a variant form applies to the preferred form
            bc = V.base(cur)
            if bc != cur and db.execute("select 1 from unigrams where qstring=? and current=?", (q.rsplit(' ', 1)[-1], bc)).fetchone(): cur = bc
            bp = V.base(pv)
            if bp != pv and db.execute("select 1 from unigrams where qstring=? and current=?", (q.split(' ', 1)[0], bp)).fetchone(): pv = bp
            top = db.execute("select max(probability) from bigrams where qstring=? and previous=?", (q, pv)).fetchone()[0]
            u = db.execute("select max(probability) from unigrams where qstring=?", (q.rsplit(' ', 1)[-1],)).fetchone()[0]
            if u is None: continue
            s2 = min(max(top if top is not None else -99, u + math.log10(1 - mu)) + 0.05, -0.0001)
            db.execute("delete from bigrams where qstring=? and previous=? and current=?", (q, pv, cur))
            db.execute("insert into bigrams values(?,?,?,?)", (q, pv, cur, s2)); k2 += 1
    db.execute("drop index bg_g"); print("overlay rows applied", k2, flush=True)

# Sentence starts read BOS rows (previous '') in place of the unigram: each word's final
# score rescaled by its start/overall mass ratio, so reading shares and fixes carry over.
# Punctuation and symbol tables get no start or end rows: no run counts cover them, and a
# table's choices then share BOS's backoff and END_FLOOR, so the table's own order decides.
# BOS's backoff drops by START_GAP so the unigram cannot win a start back through max().
st = {}
for l in open(lmdir + '/uni-start.tsv', encoding='utf-8'):
    w, p = l.rstrip('\n').split('\t'); st[w] = float(p)
bo = math.log10(1 - mu); gap = float(env('START_GAP', '3'))
rows_s = []
for q, w, p in db.execute("select qstring, current, probability from unigrams where probability < 0 and qstring <> '!' and current <> '' and qstring not like '\\_punctuation\\_%' escape '\\' and qstring not like '\\_ctrl\\_%' escape '\\'"):
    r = math.log10(st[w] / uni0[w]) if st.get(w, 0) > 0 and uni0.get(w, 0) > 0 else 0.0
    rows_s.append(('! ' + q, '', w, min(p + r + bo, -0.0001)))
db.execute("delete from bigrams where previous = ''")
db.executemany("insert into bigrams values(?,?,?,?)", rows_s)
db.execute("update unigrams set backoff=? where qstring='!'", (bo - gap,))
n += len(rows_s); print("start-prior rows", len(rows_s), flush=True)

# The EOS node ($) scores END_WEIGHT * log10 P(run ends | last word) through rows with current ''.
# Every word gets a row and $'s own unigram drops to END_FLOOR, so the flat backoff never wins.
ew = float(env('END_WEIGHT', '0.5'))
if ew > 0 and os.path.exists(lmdir + '/uni-end.tsv'):
    pe = {}
    for l in open(lmdir + '/uni-end.tsv', encoding='utf-8'):
        w, p = l.rstrip('\n').split('\t'); pe[w] = float(p)
    mean = pe.pop('#mean')
    rows_e = [(q + ' $', w, '', min(ew * math.log10(pe.get(w, mean)), -0.0001))
              for q, w in db.execute("select qstring, current from unigrams where probability < 0 and qstring not in ('!', '$') and current <> '' and qstring not like '\\_punctuation\\_%' escape '\\' and qstring not like '\\_ctrl\\_%' escape '\\'")]
    db.executemany("insert into bigrams values(?,?,?,?)", rows_e)
    db.execute("update unigrams set probability=? where qstring='$'", (float(env('END_FLOOR', '-5')),))
    n += len(rows_e); print("end-prior rows", len(rows_e), flush=True)
db.commit(); db.execute("vacuum"); db.close()
print("bigram rows", n, "size MB", os.path.getsize(out_db) >> 20)
