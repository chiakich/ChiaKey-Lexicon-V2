# usage: mix_lm.py OURS THEIRS A OUT   linear mix of two uni/bi models as joint probabilities (A = weight of THEIRS)
import sys, os, shutil
o, t, a, out = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4]
os.makedirs(out, exist_ok=True)
def uni(d):
    u = {}
    for l in open(d + '/uni.tsv', encoding='utf-8'):
        w, p = l.rstrip('\n').split('\t'); u[w] = float(p)
    return u
uo, ut = uni(o), uni(t)
um = {w: (1 - a) * uo.get(w, 0.0) + a * ut.get(w, 0.0) for w in set(uo) | set(ut)}
with open(out + '/uni.tsv', 'w', encoding='utf-8') as f:
    for w, p in um.items(): f.write(f'{w}\t{p:.6g}\n')
bt = {}
for l in open(t + '/bi.tsv', encoding='utf-8'):
    x, y, p = l.rstrip('\n').split('\t'); bt[(x, y)] = a * ut.get(x, 0.0) * float(p)
with open(out + '/bi.tsv', 'w', encoding='utf-8') as f:
    for l in open(o + '/bi.tsv', encoding='utf-8'):
        x, y, p = l.rstrip('\n').split('\t')
        j = (1 - a) * uo.get(x, 0.0) * float(p) + bt.pop((x, y), 0.0)
        if um.get(x): f.write(f'{x}\t{y}\t{j / um[x]:.6g}\n')
    for (x, y), j in bt.items():
        if um.get(x): f.write(f'{x}\t{y}\t{j / um[x]:.6g}\n')
if os.path.exists(o + '/uni-start.tsv'): shutil.copy(o + '/uni-start.tsv', out)
if os.path.exists(o + '/uni-end.tsv'): shutil.copy(o + '/uni-end.tsv', out)
print('mixed', len(um), 'words')
