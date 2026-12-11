# 一 and 不 change tone before another syllable (一起 ㄧˋ, 一個 ㄧˊ, 不要 ㄅㄨˊ)
# and people type either tone. Lists the changed-tone reading of every lexicon
# word that only has the unchanged one, in the format build_lexicon.py adds
# readings from: new reading, word, existing reading (key codes).
#   sandhi_readings.py LEXICON_DB CHIAKEY_LEXICON_TOOL OUT.tsv
import sys, sqlite3, subprocess, tempfile, collections
lex, tool, out = sys.argv[1:4]
def conv(mode, lines):
    with tempfile.TemporaryDirectory() as d:
        open(d + '/in', 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
        with open(d + '/in', encoding='utf-8') as fi, open(d + '/out', 'w', encoding='utf-8') as fo:
            subprocess.run([tool, mode], stdin=fi, stdout=fo, stderr=subprocess.DEVNULL, timeout=300, check=True)
        return [l.split('\t')[0] for l in open(d + '/out', encoding='utf-8').read().split('\n')]
def tone(syl): return syl[-1] if syl[-1] in 'ˊˇˋ' else '˙' if '˙' in syl else ''
ORD = '第初一二三四五六七八九十百千萬億零兩'
db = sqlite3.connect('file:%s?mode=ro' % lex, uri=True)
have = collections.defaultdict(set)
for q, w in db.execute("select qstring, current from unigrams where length(current) >= 2 and (current like '%一%' or current like '%不%')"):
    if len(q) == 2 * len(w): have[w].add(q)
rows = [(w, q) for w, qs in have.items() for q in qs]
bpmf = conv('qstring-to-bpmf', [q for _, q in rows])
want = []
for (w, q), b in zip(rows, bpmf):
    syl = b.split(' ')
    if len(syl) != len(w): continue
    new = list(syl)
    for i, c in enumerate(w[:-1]):
        nxt = tone(syl[i + 1])
        # ordinals and digits of a number keep the plain tone (第一次, 一月, 二十一世紀)
        if c == '一' and ((i and w[i - 1] in ORD) or w[i + 1] in ORD + '月日號'): continue
        if c == '一' and syl[i] == 'ㄧ' and nxt != '˙': new[i] = 'ㄧˊ' if nxt == 'ˋ' else 'ㄧˋ'
        if c == '不' and syl[i] == 'ㄅㄨˋ' and nxt == 'ˋ': new[i] = 'ㄅㄨˊ'
    if new != syl: want.append((w, q, ' '.join(new)))
enc = conv('bpmf-to-qstring', [b for _, _, b in want])
n = 0
with open(out, 'w', encoding='utf-8') as f:
    for (w, q, _), k in zip(want, enc):
        if len(k) == len(q) and k not in have[w]: f.write('%s\t%s\t%s\n' % (k, w, q)); have[w].add(k); n += 1
print('changed-tone readings to add', n, 'of', len(have), 'words')
