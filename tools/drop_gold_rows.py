# drop every line holding a clause (6+ Han) that is a gold-set row, so the test sets stay unseen
#   drop_gold_rows.py eval/sets.tsv T E IN.txt OUT.txt
import sys, re
sets, T, E, src, dst = sys.argv[1:6]
gold = set()
for l in open(sets):
    if not l.strip() or l.startswith('#'): continue
    p = l.rstrip('\n').split('\t')[1].replace('$T', T).replace('$E', E)
    for g in open(p, encoding='utf8'):
        if not g.startswith('#') and '\t' in g:
            x = g.split('\t')[1]
            if len(x) >= 6: gold.add(x)
kept = dropped = 0
with open(dst, 'w', encoding='utf8') as f:
    for l in open(src, encoding='utf8'):
        if any(c in gold for c in re.split(r'[^㐀-鿿]+', l) if len(c) >= 6): dropped += 1; continue
        f.write(l); kept += 1
print(src, 'kept', kept, 'dropped', dropped, file=sys.stderr)
