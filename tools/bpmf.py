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
