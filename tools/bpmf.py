# Bopomofo <-> the engine's two-character key codes (qstring).
C = {c: v for c, v in zip('ㄅㄆㄇㄈㄉㄊㄋㄌㄍㄎㄏㄐㄑㄒㄓㄔㄕㄖㄗㄘㄙ', range(1, 22))}
C.update({'ㄧ': 0x20, 'ㄨ': 0x40, 'ㄩ': 0x60})
C.update({c: (i + 1) * 0x80 for i, c in enumerate('ㄚㄛㄜㄝㄞㄟㄠㄡㄢㄣㄤㄥㄦ')})
C.update({'ˊ': 0x800, 'ˇ': 0x1000, 'ˋ': 0x1800, '˙': 0x2000})

def syllable(s):
    v = 0
    for c in s: v |= C[c]
    o = (v & 0x1f) + ((v & 0x60) >> 5) * 22 + ((v & 0x780) >> 7) * 88 + ((v & 0x3800) >> 11) * 1232
    return chr(48 + o % 79) + chr(48 + o // 79)

def qstring(reading):
    return ''.join(syllable(s) for s in reading.split())

COMPONENT = {v: c for c, v in C.items()}
# the Standard (大千) layout; a first-tone syllable is ended with a space
STANDARD = dict(zip('ㄅㄉˇˋㄓˊ˙ㄚㄞㄢㄦㄆㄊㄍㄐㄔㄗㄧㄛㄟㄣㄇㄋㄎㄑㄕㄘㄨㄜㄠㄤㄈㄌㄏㄒㄖㄙㄩㄝㄡㄥ',
                    '1234567890-qwertyuiopasdfghjkl;zxcvbnm,./'))

def bopomofo(qs):
    out = []
    for i in range(0, len(qs), 2):
        o = (ord(qs[i]) - 48) + (ord(qs[i + 1]) - 48) * 79
        tone, r = divmod(o, 1232); vowel, r = divmod(r, 88); medial, cons = divmod(r, 22)
        s = ''.join(COMPONENT[v] for v in (cons, medial * 0x20, vowel * 0x80, tone * 0x800) if v)
        out.append(s)
    return out

def standard_keys(qs):
    out = ''
    for s in bopomofo(qs):
        out += ''.join(STANDARD[c] for c in s)
        if s[-1] not in 'ˊˇˋ˙': out += ' '
    return out
