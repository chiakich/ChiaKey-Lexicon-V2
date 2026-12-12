# data.gov.tw press-release datasets (JSON/CSV/XML, any layout) -> paragraphs, one per line
#   press_prep.py OUT.txt FILE...   (string fields with 20+ Han, HTML stripped, deduplicated)
import sys, json, csv, re, html, io
HAN = re.compile(r'[㐀-鿿]')
TAG = re.compile(r'<[^>]+>')
def strings(o):
    if isinstance(o, str): yield o
    elif isinstance(o, dict):
        for v in o.values(): yield from strings(v)
    elif isinstance(o, list):
        for v in o: yield from strings(v)
def load(p):
    raw = open(p, 'rb').read()
    for enc in ('utf-8-sig', 'big5', 'cp950'):
        try: s = raw.decode(enc); break
        except UnicodeDecodeError: continue
    else: s = raw.decode('utf-8', 'replace')
    try: return list(strings(json.loads(s)))
    except Exception: pass
    if s.lstrip().startswith('<'): return [TAG.sub('\n', s)]
    try: return [c for row in csv.reader(io.StringIO(s)) for c in row]
    except Exception: return [s]
out, files = sys.argv[1], sys.argv[2:]
seen = set(); n = 0
with open(out, 'w', encoding='utf8') as f:
    for p in files:
        k = 0
        for s in load(p):
            if len(HAN.findall(s)) < 20: continue
            s = html.unescape(html.unescape(TAG.sub('\n', s)))
            for para in re.split(r'[\r\n]+', s):
                para = ''.join(para.split())
                if len(HAN.findall(para)) < 8 or para in seen: continue
                seen.add(para); f.write(para + '\n'); k += len(para)
        print(p, 'chars', k, file=sys.stderr); n += k
print('total', n, file=sys.stderr)
