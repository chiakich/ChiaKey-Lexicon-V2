#!/usr/bin/env python3
# usage: concise_readings.py CONCISED.tsv LEXICON.db CHIAKEY_LEXICON_TOOL OUT.tsv
# Adds the 《國語辭典簡編本》 reading (the MOE-reviewed one schools teach, 包括 ㄍㄨㄚ,
# 機場 ㄔㄤˇ) to lexicon words that lack it, as WORD_READING_FIXES rows that
# copy the word's strongest existing reading. Only readings are taken from the
# dictionary (CC BY-ND 3.0 TW, 教育部); words it lacks are never added.
import csv, sqlite3, subprocess, sys, tempfile

TYPES = {'', '2', '3', '又音', '語音'}  # main, 又音, 語音; 變 (sandhi) is sandhi_readings.py's job

def syllables(z):
    out = []
    for s in z.replace('　', ' ').split():
        if s.startswith('˙'): s = s[1:] + '˙'
        out.append(s)
    return out

def main():
    src, lexicon, tool, out = sys.argv[1:5]
    db = sqlite3.connect('file:%s?mode=ro' % lexicon, uri=True)
    have, owner = {}, {}
    for q, w, p in db.execute("select qstring, current, probability from unigrams where probability < 0"):
        have.setdefault(w, {})[q] = max(p, have.get(w, {}).get(q, -99))
        owner.setdefault(q, set()).add(w)
    want = set()
    rows = csv.reader(open(src, encoding='utf-8'), delimiter='\t')
    next(rows)
    for r in rows:
        w = r[0].strip()
        if w not in have or any(not ('㐀' <= c <= '鿿') for c in w): continue
        cands = [r[6]]
        if r[7].strip().split(':')[-1].strip() in TYPES - {''} and r[8].strip(): cands.append(r[8])
        for z in cands:
            s = syllables(z)
            if len(s) == len(w): want.add((w, tuple(s)))
    syl = sorted({x for _, s in want for x in s})
    with tempfile.TemporaryDirectory() as d:
        open(d + '/in', 'w', encoding='utf-8').write('\n'.join(syl) + '\n')
        with open(d + '/in') as fi, open(d + '/out', 'w') as fo:
            subprocess.run([tool, 'bpmf-to-qstring'], stdin=fi, stdout=fo, stderr=subprocess.DEVNULL, timeout=120)
        enc = dict(zip(syl, (l.split('\t')[0] for l in open(d + '/out', encoding='utf-8').read().split('\n'))))
    n = skipped = 0
    with open(out, 'w', encoding='utf-8') as f:
        f.write('# new\tword\tcopied-from  (簡編本 readings, 教育部 CC BY-ND 3.0 TW)\n')
        for w, s in sorted(want):
            if not all(enc.get(x) for x in s): skipped += 1; continue
            q = ''.join(enc[x] for x in s)
            if q in have[w]: continue
            # another word already typed this way (大家 ㄉㄚˋ ㄍㄨ vs 大姑) keeps it
            if owner.get(q): skipped += 1; continue
            old = max(have[w], key=have[w].get)
            f.write('%s\t%s\t%s\n' % (q, w, old)); n += 1
    print('concise readings to add', n, 'skipped (collision or unencodable)', skipped, file=sys.stderr)

main()
