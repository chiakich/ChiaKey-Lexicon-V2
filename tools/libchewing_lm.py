# usage: libchewing_lm.py STATIC_LM_ARPA OUTDIR   libchewing-data's bigram LM as uni.tsv / bi.tsv probabilities
import sys, os
f, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
sec = None; uni = {}; bi = []
for l in open(f, encoding='utf-8'):
    l = l.rstrip('\n')
    if l.startswith('\\1-grams'): sec = 1; continue
    if l.startswith('\\2-grams'): sec = 2; continue
    if l.startswith('\\end'): break
    p = l.split()
    if sec == 1 and len(p) >= 2: uni[p[1]] = 10 ** float(p[0])
    elif sec == 2 and len(p) == 3: bi.append((p[1], p[2], 10 ** float(p[0])))
with open(out + '/uni.tsv', 'w', encoding='utf-8') as o:
    for w, p in uni.items(): o.write(f'{w}\t{p:.6g}\n')
with open(out + '/bi.tsv', 'w', encoding='utf-8') as o:
    for a, b, p in bi: o.write(f'{a}\t{b}\t{p:.6g}\n')
print('libchewing LM', len(uni), 'words', len(bi), 'bigrams')
