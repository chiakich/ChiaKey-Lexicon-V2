# What follows a number written in digits ("65塊", "3個"): the only place the
# corpus shows which words follow numerals, since spelt-out numerals are rare.
#   number_followers.py LEXICON_DB OUT.tsv TEXT...   (TSV text: last column)
# Keeps counts only.
import sys, re, sqlite3, collections
db = sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True)
words = {w for w, in db.execute("select distinct current from unigrams") if len(w) <= 3}
count = collections.Counter(); pat = re.compile(r'[0-9０-９]+([一-鿿]{1,3})')
for path in sys.argv[3:]:
    for l in open(path, encoding='utf-8', errors='ignore'):
        for m in pat.finditer(l.rstrip('\n').split('\t')[-1]):
            s = m.group(1)
            w = next((s[:n] for n in (3, 2, 1) if s[:n] in words), None)
            if w: count[w] += 1
with open(sys.argv[2], 'w', encoding='utf-8') as f:
    for w, n in count.most_common():
        if n >= 3: f.write('%s\t%d\n' % (w, n))
print('followers', len(count), 'total', sum(count.values()), ' '.join('%s%d' % x for x in count.most_common(30)))
