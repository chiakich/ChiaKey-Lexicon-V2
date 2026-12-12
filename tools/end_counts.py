# Per source, how many Han runs each word ends: its token count minus the pairs it starts.
#   end_counts.py DIR SOURCE[=PAIR_FILE] ...   -> DIR/end-SOURCE.tsv (#runs-ended total, then word, count)
# PAIR_FILE defaults to DIR/SOURCE.tsv; the crawl names its unfiltered pair file, since its
# two-author filter applies to pairs only and would make its words look like run ends.
import sys, os
d = sys.argv[1]
for arg in sys.argv[2:]:
    src, _, pf = arg.partition('=')
    out = {}
    for l in open(os.path.join(d, pf or src + '.tsv'), encoding='utf8'):
        if l.startswith('#'): continue
        a, b, c = l.split('\t')[:3]; out[a] = out.get(a, 0) + int(c)
    end = {}
    for n, l in enumerate(open(os.path.join(d, 'uni-%s.tsv' % src), encoding='utf8')):
        if n == 0: continue
        w, c = l.split('\t')[:2]; e = int(c) - out.get(w, 0)
        if e > 0: end[w] = e
    with open(os.path.join(d, 'end-%s.tsv' % src), 'w', encoding='utf8') as f:
        f.write('#ends\t%d\n' % sum(end.values()))
        for w, e in end.items(): f.write('%s\t%d\n' % (w, e))
    print(src, 'words ending runs', len(end), file=sys.stderr)
