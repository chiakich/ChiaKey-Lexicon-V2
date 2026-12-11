# Per-reading statistics from reading-annotated sentences (g2pW output as
# JSON lines of [sentence, [bopomofo-with-tone-digit or null, ...]]).
#   counts: reading_counts.py counts LEXICON_DB BPMF_TOOL OUT.tsv ANN.jsonl...
#           -> character, qstring, standalone occurrences
#   gold:   reading_counts.py gold LEXICON_DB BPMF_TOOL OUT.tsv ANN.jsonl...
#           -> a gold set of runs that contain a polyphonic character
# Only statistics and the user's own evaluation text leave this script.
#   words:  reading_counts.py words LEXICON_DB BPMF_TOOL OUT.txt COUNTS.tsv
#           -> lexicon words whose only reading of a character is not the one
#              that character usually has; annotate them, then
#   fixes:  reading_counts.py fixes LEXICON_DB BPMF_TOOL OUT.tsv ANN.jsonl...
#           -> qstring to add, word, qstring it replaces
import sys, json, re, sqlite3, subprocess, collections, os

TONE = {'1': '', '2': 'ˊ', '3': 'ˇ', '4': 'ˋ', '5': '˙'}
# g2pW writes the spoken tone; people type the citation tone
SANDHI = {('一', 'ㄧ2'): 'ㄧ1', ('一', 'ㄧ4'): 'ㄧ1', ('不', 'ㄅㄨ2'): 'ㄅㄨ4'}
CJK = re.compile(r'[一-鿿]')

def load(paths):
    for p in paths:
        for l in open(p, encoding='utf-8'):
            try: s, r = json.loads(l)
            except ValueError: continue          # a half-written last line
            if len(s) == len(r): yield s, r

def convert(tool, text):
    # through files: a pipe to this tool has been seen to stall
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        open(d + '/in', 'w', encoding='utf-8').write(text)
        with open(d + '/in', encoding='utf-8') as fi, open(d + '/out', 'w', encoding='utf-8') as fo:
            subprocess.run([tool, 'bpmf-to-qstring'], stdin=fi, stdout=fo, stderr=subprocess.DEVNULL, timeout=120)
        return open(d + '/out', encoding='utf-8').read().split('\n')

def encoder(tool):
    cache = {}
    def encode(syllables):
        todo = sorted(set(syllables) - set(cache))
        if todo:
            text = '\n'.join(b[:-1] + TONE[b[-1]] for b in todo) + '\n'
            out = convert(tool, text)
            for b, o in zip(todo, out): cache[b] = o.split('\t')[0] if o else None
        return cache
    return encode

def main():
    mode, lexicon, tool, out = sys.argv[1:5]
    db = sqlite3.connect('file:%s?mode=ro' % lexicon, uri=True)
    readings = collections.defaultdict(set)
    weight = {}
    for q, w, pr in db.execute("select qstring, current, probability from unigrams where probability < 0"):
        readings[w].add(q); weight[(w, q)] = max(pr, weight.get((w, q), -99))
    poly = {w for w, q in readings.items() if len(w) == 1 and len(q) > 1}
    if mode == 'words':
        usual = {}
        best = collections.defaultdict(lambda: (0, None)); total = collections.Counter()
        for l in open(sys.argv[5], encoding='utf-8'):
            c, k, n = l.rstrip('\n').split('\t'); n = int(n); total[c] += n
            if n > best[c][0]: best[c] = (n, k)
        for c, (n, k) in best.items():
            if total[c] >= 30 and n >= 0.7 * total[c]: usual[c] = k
        out_words = []
        for w, qs in readings.items():
            if not 2 <= len(w) <= 4: continue
            fit = [k for k in qs if len(k) == 2 * len(w)]
            if fit and any(c in usual and all(k[2*i:2*i+2] != usual[c] for k in fit) for i, c in enumerate(w)): out_words.append(w)
        open(out, 'w', encoding='utf-8').write('\n'.join(sorted(out_words)) + '\n')
        print('characters with a usual reading', len(usual), 'words to check', len(out_words)); return
    raw = list(load(sys.argv[5:]))
    data = [(s, [SANDHI.get((c, b), b) for c, b in zip(s, r)]) for s, r in raw]
    # every tone of every syllable seen, so a neutral tone can be matched to the citation tone
    q = encoder(tool)({b[:-1] + t for _, r in data for b in r if b for t in '12345'})
    if mode == 'fixes':
        n = 0
        with open(out, 'w', encoding='utf-8') as f:
            for w, r in data:
                if w not in readings or any(not b or not q.get(b) for b in r): continue
                got = ''.join(q[b] for b in r)
                if got in readings[w]: continue
                # trust the annotation only where it differs from a listed reading in one syllable
                # and gives that character a reading the lexicon knows for it
                for old in readings[w]:
                    diff = [i for i in range(len(w)) if old[2*i:2*i+2] != got[2*i:2*i+2]] if len(old) == len(got) else []
                    if len(diff) == 1 and got[2*diff[0]:2*diff[0]+2] in readings.get(w[diff[0]], ()):
                        f.write('%s\t%s\t%s\n' % (got, w, old)); n += 1; break
        print('word readings to add', n); return
    ap = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'sources', 'readings', 'reading-aliases.tsv')
    amap = {}; moved = set()
    for l in open(ap, encoding='utf-8'):
        if l.startswith('#') or not l.strip(): continue
        c, a, b, *only = l.rstrip('\n').split('\t')
        o = convert(tool, a + '\n' + b + '\n')
        amap[(c, o[0].split('\t')[0])] = o[1].split('\t')[0]
        if only: moved.add((c, o[0].split('\t')[0]))
    if mode == 'counts':
        count = collections.Counter()
        for (s, r), (_, r0) in zip(data, raw):
            i = 0
            while i < len(s):
                n = next((n for n in range(min(6, len(s) - i), 1, -1) if s[i:i+n] in readings), 1)
                if n == 1 and s[i] in poly and r[i] and q.get(r[i]):
                    if (s[i], q[r[i]]) in moved:
                        count[(s[i], amap[(s[i], q[r[i]])])] += 1; i += n; continue
                    count[(s[i], q[r[i]])] += 1
                    # 一 and 不 are typed with the changed tone about as often as with their own
                    said = r0[i]
                    if said != r[i] and q.get(said): count[(s[i], q[said])] += 1
                    if (s[i], q[r[i]]) in amap: count[(s[i], amap[(s[i], q[r[i]])])] += 1
                    if r[i][-1] == '5':
                        # 個 is said ㄍㄜ˙ but typed ㄍㄜˋ: a neutral tone also counts for the citation tone
                        same = [k for k in (q.get(r[i][:-1] + t) for t in '1234') if k in readings[s[i]]]
                        # not for particles (吧, 嗎), whose neutral tone is the reading people type
                        if same:
                            k = max(same, key=lambda k: weight[(s[i], k)])
                            if weight[(s[i], k)] > weight.get((s[i], q[r[i]]), -99): count[(s[i], k)] += 1
                i += n
        with open(out, 'w', encoding='utf-8') as f:
            for (c, k), v in sorted(count.items(), key=lambda x: -x[1]): f.write('%s\t%s\t%d\n' % (c, k, v))
        print('sentences', len(data), 'characters', len({c for c, _ in count}), 'observations', sum(count.values()))
    else:
        seen = set(); rows = []
        for s, r in data:
            for m in re.finditer(r'[一-鿿]{2,}', s):
                seg, rs = m.group(0), r[m.start():m.end()]
                if seg in seen or not any(c in poly for c in seg): continue
                if any(not b or not q.get(b) for b in rs): continue
                # a reading the lexicon does not list for the character cannot be typed at all
                if any(q[b] not in readings.get(c, ()) for c, b in zip(seg, rs)): continue
                seen.add(seg); rows.append((' '.join(q[b] for b in rs), seg))
        with open(out, 'w', encoding='utf-8') as f:
            f.write('# readings\texpected\tguessed_readings\n')
            for a, b in rows: f.write('%s\t%s\t0\n' % (a, b))
        print('gold sentences', len(rows))

main()
