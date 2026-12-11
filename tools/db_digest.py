#!/usr/bin/env python3
# usage: tools/db_digest.py DB   -> per table: rows, a hash of the non-float columns, a hash of floats at 6 digits
# Two builds with the same keys but different float hashes differ only in probabilities
# (libm differences between platforms show up there).
import sqlite3, hashlib, sys
db = sqlite3.connect(sys.argv[1])
for (t,) in db.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"):
    cols = [r[1] for r in db.execute(f'PRAGMA table_info("{t}")')]
    keys, vals, n = hashlib.sha256(), hashlib.sha256(), 0
    for row in db.execute(f'SELECT * FROM "{t}" ORDER BY ' + ', '.join(f'"{c}"' for c in cols)):
        keys.update(repr(tuple(v for v in row if not isinstance(v, float))).encode())
        vals.update(repr(tuple(f'{v:.6g}' for v in row if isinstance(v, float))).encode())
        n += 1
    print(f'{t}\t{n}\t{keys.hexdigest()[:16]}\t{vals.hexdigest()[:16]}')
