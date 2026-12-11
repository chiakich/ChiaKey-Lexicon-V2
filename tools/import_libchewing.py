# Brings sources/lexicon/libchewing-data.tsv up to a newer libchewing-data release.
#   import_libchewing.py OLD_TSI_CSV NEW_V4_DICTIONARY_DIR REPORT [--apply]
# Rows the new release added are applied. Rows it dropped are only reported: dropping a word
# the stats pack counted as one token loses its counts, and v2026.12.10 dropped 他們/他不 while
# 她們/它不 stayed in other sources (43 dev sentences broke, 2 fixed).
import sys, os, glob
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEX = ROOT + '/sources/lexicon'
COMP = {c: v for c, v in zip('ㄅㄆㄇㄈㄉㄊㄋㄌㄍㄎㄏㄐㄑㄒㄓㄔㄕㄖㄗㄘㄙ', range(1, 22))}
COMP.update({'ㄧ': 0x20, 'ㄨ': 0x40, 'ㄩ': 0x60})
COMP.update({c: (i + 1) * 0x80 for i, c in enumerate('ㄚㄛㄜㄝㄞㄟㄠㄡㄢㄣㄤㄥㄦ')})
COMP.update({'ˊ': 0x800, 'ˇ': 0x1000, 'ˋ': 0x1800, '˙': 0x2000})
# v4 has no frequencies: V1's weight for a libchewing row without one
NEW_PHRASE, NEW_CHAR = -2.8, -3.25

def qstring(reading):
    out = ''
    for syl in reading.replace(',', ' ').split():
        v = 0
        for c in syl:
            if c in COMP: v |= COMP[c]
            else: return None
        o = (v & 0x1f) + ((v & 0x60) >> 5) * 22 + ((v & 0x780) >> 7) * 88 + ((v & 0x3800) >> 11) * 1232
        out += chr(48 + o % 79) + chr(48 + o // 79)
    return out or None

def v4(d):
    rows = {}
    for path in glob.glob(d + '/*.rec'):
        rec = {}
        for l in open(path, encoding='utf-8').read().split('\n') + ['']:
            if l.strip():
                k, _, v = l.partition(': '); rec[k] = v; continue
            if 'F' in rec and 'Z' in rec:
                q = qstring(rec['Z'])
                if q and len(rec['Z'].split()) == len(rec['F']): rows[(q, rec['F'])] = rec.get('V', '')
            rec = {}
    return rows

def tsi(path):
    rows = set()
    for l in open(path, encoding='utf-8'):
        if l.startswith('#'): continue
        f = l.rstrip('\n').split(',')
        if len(f) >= 3:
            q = qstring(f[2])
            if q: rows.add((q, f[0]))
    return rows

old, new, report = tsi(sys.argv[1]), v4(sys.argv[2]), sys.argv[3]
have = set()
for path in glob.glob(LEX + '/*.tsv'):
    for l in open(path, encoding='utf-8'):
        if not l.startswith('#'): have.add(tuple(l.split('\t')[:2]))
for l in open(ROOT + '/sources/hotwords/hotwords.tsv', encoding='utf-8'):
    if not l.startswith('#'): f = l.split('\t'); have.add((f[1], f[0]))
removed = sorted(k for k in old - set(new) if k in have)
added = sorted(k for k in set(new) - old if k not in have)
with open(report, 'w', encoding='utf-8') as o:
    o.write('# libchewing-data update: %d rows removed upstream, %d added\n' % (len(removed), len(added)))
    for q, w in removed: o.write('-\t%s\t%s\n' % (q, w))
    for q, w in added: o.write('+\t%s\t%s\t%s\n' % (q, w, new[(q, w)]))
print('removed', len(removed), 'added', len(added), '->', report)
if '--apply' in sys.argv:
    path = LEX + '/libchewing-data.tsv'
    lines = open(path, encoding='utf-8').read().splitlines(keepends=True)
    head = [l for l in lines if l.startswith('#')]
    body = [l for l in lines if not l.startswith('#')]
    for q, w in added:
        tags = 'v4' + (',uncommon' if new[(q, w)] else '')
        body.append('%s\t%s\t%r\t%s\n' % (q, w, NEW_CHAR if len(w) == 1 else NEW_PHRASE, tags))
    body.sort(key=lambda l: (l.split('\t')[1], l.split('\t')[0]))
    open(path, 'w', encoding='utf-8').writelines(head + body)
    print('added to', path, 'rows', len(body))
