# 全國法規資料庫 XML (法務部 FalV.xml / MingLing.xml) -> one article per line, repealed laws skipped
#   law_prep.py XML OUT.txt
import sys, xml.etree.ElementTree as ET
src, out = sys.argv[1], sys.argv[2]
n = c = 0
with open(out, 'w', encoding='utf8') as f:
    for law in ET.parse(src).getroot():
        if (law.findtext('廢止註記') or '').strip(): continue
        n += 1
        for a in law.iter('條文內容'):
            t = ''.join((a.text or '').split())
            if t: f.write(t + '\n'); c += len(t)
print('laws', n, 'chars', c, file=sys.stderr)
