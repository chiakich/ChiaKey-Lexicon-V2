# Judicial Yuan judgment JSON (monthly open-data packages) -> body text, one sentence per line.
#   judgment_prep.py OUT.txt MONTH_DIR [MONTH_DIR...]   (each month deduplicated on its own)
# Hard wraps are joined, the caption (court, case number, parties) is skipped, and a clause
# seen 3 times already is dropped so templates do not dominate the counts.
import sys, os, json, re, collections
out, roots = sys.argv[1], sys.argv[2:]
HEAD = re.compile(r'^(上列|上訴人|被上訴人|原告|被告|聲請人|相對人|抗告人|再抗告人|債權人|債務人|受刑人|自訴人|公訴人|選任辯護人|辯護人|訴訟代理人|法定代理人|代理人|參加人|聲明異議人|受處分人|移送機關|附件|附表|主文|中華民國|書記官|法官|審判長|以上正本|如不服|本件|上正本)')
with open(out, 'w', encoding='utf8') as f:
  for root in roots:
    seen = collections.Counter(); docs = chars = 0
    for dp, dirs, fs in os.walk(root):
        dirs.sort()   # dedup keeps the first copies, so the order is fixed
        for fn in sorted(fs):
            if not fn.endswith('.json'): continue
            try: d = json.load(open(os.path.join(dp, fn), encoding='utf-8-sig'))
            except Exception: continue
            t = d.get('JFULL') or ''
            if not t: continue
            docs += 1
            lines = t.replace('\r', '').split('\n')
            # body starts after the first line mentioning 主文 or 理由
            start = next((i for i, l in enumerate(lines) if re.sub(r'\s', '', l) in ('主文', '理由', '犯罪事實及理由', '事實及理由')), None)
            if start is None: continue
            text = ''.join(l.strip() for l in lines[start + 1:])
            for para in re.split(r'(?<=[。！？])', text):
                para = para.strip()
                if len(para) < 8 or HEAD.match(para): continue
                for cl in re.split(r'[，、；：]', para):
                    if len(cl) >= 4: seen[cl] += 1
                if all(seen[cl] > 3 for cl in re.split(r'[，、；：]', para) if len(cl) >= 4): continue
                f.write(para + '\n'); chars += len(para)
    print(root, 'docs', docs, 'chars', chars, file=sys.stderr)
