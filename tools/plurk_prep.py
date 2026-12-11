# Crawl rows -> one line per author (so docfreq counts authors), deduped, capped per author.
import sys, glob, random, collections
src, out, cap = sys.argv[1], sys.argv[2], int(sys.argv[3])
by = collections.defaultdict(dict)
for f in sorted(glob.glob(src + '/out*.tsv')):
    for l in open(f, encoding='utf8'):
        p = l.rstrip('\n').split('\t')
        if len(p) == 3: by[p[0]][p[2]] = 1
rng = random.Random(1); n = 0
with open(out, 'w', encoding='utf8') as f:
    for a in sorted(by):
        lines = list(by[a])
        if cap and len(lines) > cap: lines = rng.sample(lines, cap)
        n += len(lines); f.write('。'.join(lines) + '\n')
print('authors', len(by), 'lines', n)
