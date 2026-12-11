# Split PTT posts into body sentences and push comments (two separate sources).
import json, re, sys
src, out = sys.argv[1], sys.argv[2]
HAN = re.compile(r'[\u3400-\u4dbf\u4e00-\u9fff]')
PUSH = re.compile(r'(?:^| )(?:推|→|噓) [A-Za-z0-9]{2,12}\s*:')
TAIL = re.compile(r'\s*(?:\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\s*)?\d\d/\d\d(?: \d\d:\d\d)?\s*$')
SPLIT = re.compile(r'[。！？；\n\r]+')
URL = re.compile(r'https?://\S+')
nb = npu = 0
with open(out + '/ptt-body.txt', 'w', encoding='utf8') as fb, open(out + '/ptt-push.txt', 'w', encoding='utf8') as fp:
    for rec in json.load(open(src, encoding='utf8')):
        for line in rec.get('text', '').split('\n'):
            t = line.strip()
            if not t or re.match(r'^(作者|看板|時間|發信站|文章網址|來自)[:：]', t) or re.match(r'^[:：>※]', t): continue
            t = URL.sub('', t)
            parts = PUSH.split(t)
            for seg in SPLIT.split(parts[0]):
                seg = seg.strip()
                if len(seg) >= 8 and HAN.search(seg): fb.write(seg + '\n'); nb += 1
            for p in parts[1:]:
                p = TAIL.sub('', p).strip()
                if len(HAN.findall(p)) >= 2: fp.write(p + '\n'); npu += 1
print('body lines', nb, 'push lines', npu)
