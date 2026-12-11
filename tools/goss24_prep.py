# PTT Gossiping question/answer JSON -> one line per text, each question kept once per article.
#   goss24_prep.py CORPUS.json OUT.txt
import json, re, sys
H = re.compile(r'[㐀-䶿一-鿿]')
seen = set(); n = 0
with open(sys.argv[2], 'w', encoding='utf8') as f:
    for r in json.load(open(sys.argv[1], encoding='utf8')):
        for k in ('question', 'answer'):
            t = r[k].strip()
            if k == 'question':
                if r['article_id'] in seen: continue
                seen.add(r['article_id'])
            if len(H.findall(t)) >= 2: f.write(t + '\n'); n += 1
print('goss24 lines', n, 'articles', len(seen))
