# per-agency texts -> one file, no agency over SHARE of the chars (seeded line sample); argv: share out in...
import sys, random
share, out, ins = float(sys.argv[1]), sys.argv[2], sys.argv[3:]
docs = {p: open(p, encoding='utf8').read().splitlines() for p in ins}
size = {p: sum(map(len, ls)) for p, ls in docs.items()}
lo, hi = 0.0, max(size.values())
for _ in range(60):   # largest cap c with c <= share * sum(min(size, c))
    c = (lo + hi) / 2
    if c <= share * sum(min(s, c) for s in size.values()): lo = c
    else: hi = c
cap = lo; seen = set()
with open(out, 'w', encoding='utf8') as f:
    for p in ins:
        ls = docs[p][:]; random.Random(p.rsplit('/', 1)[-1]).shuffle(ls); n = 0
        for l in ls:
            if n >= cap: break
            if l in seen: continue
            seen.add(l); f.write(l + '\n'); n += len(l)
        print(p, size[p], '->', n, file=sys.stderr)
