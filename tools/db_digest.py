#!/usr/bin/env python3
# usage: tools/db_digest.py DB   -> one sha256 per table over its rows in sorted order, to compare builds
# floats are rounded to 9 digits so libm differences between platforms don't count
import sqlite3, hashlib, sys
db = sqlite3.connect(sys.argv[1])
for (t,) in db.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"):
    cols = [r[1] for r in db.execute(f'PRAGMA table_info("{t}")')]
    h = hashlib.sha256(); n = 0
    for row in db.execute(f'SELECT * FROM "{t}" ORDER BY ' + ', '.join(f'"{c}"' for c in cols)):
        h.update(repr(tuple(f'{v:.9g}' if isinstance(v, float) else v for v in row)).encode()); n += 1
    print(f'{t}\t{n}\t{h.hexdigest()[:16]}')
