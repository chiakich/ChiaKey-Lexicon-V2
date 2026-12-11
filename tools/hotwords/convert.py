# Bridges sources/hotwords/hotwords.tsv and the overlay format hotwords.mjs (from V1) reads and writes.
#   convert.py lexicon OUT              word list hotwords.mjs uses to tell known words from new ones
#   convert.py to-overlay OUT           hotwords.tsv -> overlay rows
#   convert.py from-overlay OVERLAY     overlay rows -> hotwords.tsv; readings of new words are inferred
import sys, os, glob
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HOT = ROOT + '/sources/hotwords/hotwords.tsv'
SOURCE_ID = 'chiaki-auto-hotwords-overlay'
WEIGHT = {'strong30': -1.9, 'strong14': -2.1, 'active': -2.4, 'decay': -2.6, 'cooling': -2.8, 'dormant': -3.0}

def lexicon_rows():
    for p in sorted(glob.glob(ROOT + '/sources/lexicon/*.tsv')):
        src = os.path.basename(p)[:-4]
        for l in open(p, encoding='utf-8'):
            if l.startswith('#'): continue
            q, w, wt = l.split('\t')[:3]
            if float(wt) < 0: yield q, w, float(wt), src

def hot_rows():
    for l in open(HOT, encoding='utf-8'):
        if l.startswith('#') or not l.strip(): continue
        yield l.rstrip('\n').split('\t')

def reading(word, known, prev):
    if word in prev: return prev[word]
    out, i = '', 0
    while i < len(word):
        for j in range(len(word), i, -1):
            if word[i:j] in known: out += known[word[i:j]]; i = j; break
        else: return None
    return out

cmd = sys.argv[1]
if cmd == 'lexicon':
    with open(sys.argv[2], 'w', encoding='utf-8') as o:
        for q, w, wt, src in lexicon_rows(): o.write('%s\t%s\t%s\t%s\n' % (q, w, wt, src))
elif cmd == 'to-overlay':
    with open(sys.argv[2], 'w', encoding='utf-8') as o:
        o.write('# phrase\tweight\ttags\n')
        for w, q, st, first, last, src in hot_rows():
            o.write('%s\t%s\t%s,auto,source=%s,first_seen=%s,last_seen=%s,status=%s\n' % (w, WEIGHT[st], SOURCE_ID, src, first, last, st))
elif cmd == 'from-overlay':
    known = {}
    for q, w, wt, src in lexicon_rows():
        if w not in known or wt > known[w][1]: known[w] = (q, wt)
    known = {w: q for w, (q, _) in known.items()}
    prev = {r[0]: r[1] for r in hot_rows()}
    rows, skipped = [], []
    for l in open(sys.argv[2], encoding='utf-8'):
        if l.startswith('#') or not l.strip(): continue
        w, _, tags = l.rstrip('\n').split('\t')
        t = dict(x.split('=', 1) for x in tags.split(',') if '=' in x)
        q = reading(w, known, prev)
        if not q: skipped.append(w); continue
        rows.append((w, q, t['status'], t['first_seen'], t['last_seen'], t['source']))
    head = [l for l in open(HOT, encoding='utf-8') if l.startswith('#')]
    with open(HOT, 'w', encoding='utf-8') as o:
        o.writelines(head)
        for r in sorted(rows): o.write('\t'.join(r) + '\n')
    print('hotwords', len(rows), 'no reading for', len(skipped), ' '.join(skipped[:20]))
