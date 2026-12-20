# extension_b.py BPMF_EXT_CIN -> sources/engine/ExtensionB-bpmf.tsv, the cin's Ext-B characters
import sys, os
from bpmf import STANDARD, qstring
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEY = {k: c for c, k in STANDARD.items()}
# bpmf-ext.cin files characters it has no reading for under ㄇㄡˇ
PLACEHOLDER = 'a.3'

rows, seen = [], set()
for line in open(sys.argv[1], encoding='utf-8'):
    parts = line.split()
    if len(parts) != 2 or line.startswith(('#', '%')): continue
    key, ch = parts
    # U+2F800 compatibility ideographs normalise to other characters, so only the Ext-B block
    if len(ch) != 1 or not 0x20000 <= ord(ch) <= 0x2A6DF or key == PLACEHOLDER: continue
    q = qstring(''.join(KEY[k] for k in key))
    if (q, ch) not in seen:
        seen.add((q, ch)); rows.append((q, ch))

rows.sort(key=lambda r: r[0])  # stable: keeps the table's order within a reading
with open(ROOT + '/sources/engine/ExtensionB-bpmf.tsv', 'w', encoding='utf-8') as out:
    for q, ch in rows: out.write(q + '\t' + ch + '\n')
print(len(rows), 'rows,', len({ch for _, ch in rows}), 'characters')
