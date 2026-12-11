# Table of characters that are a simplified or Japanese form of a Big5
# character: not in Big5 themselves, and OpenCC (s2t, then jp2t) maps them to
# one that is. Names such as 堃 and 崐 map to themselves and stay out.
#   make_simplified.py LEXICON_DB > sources/variants/simplified.tsv
import sys, sqlite3, subprocess
db = sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True)
chars = sorted({c for w, in db.execute("select distinct current from unigrams") for c in w if '㐀' <= c <= '鿿'})
def big5(c):
    try: c.encode('big5'); return True
    except UnicodeEncodeError: return False
cand = [c for c in chars if not big5(c)]
def cc(cfg):
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        open(d + '/in', 'w', encoding='utf-8').write('\n'.join(cand) + '\n')
        subprocess.run(['opencc', '-c', cfg, '-i', d + '/in', '-o', d + '/out'], timeout=120)
        return open(d + '/out', encoding='utf-8').read().split('\n')
print('# simplified or Japanese form\ttraditional')
for c, a, b in zip(cand, cc('s2t'), cc('jp2t')):
    t = a if a != c and len(a) == 1 and big5(a) else b if b != c and len(b) == 1 and big5(b) else None
    if t: print('%s\t%s' % (c, t))
