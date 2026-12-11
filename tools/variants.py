# Written forms that are folded into a preferred form before statistics are
# built: the preferred form gets the combined mass and all the context rows.
# Characters: pronoun variants. Words: spellings of the same word.
CHARS = {'她': '他', '它': '他', '牠': '他', '祂': '他', '妳': '你'}
WORDS = [('甚麼', '什麼')]

# Simplified-only characters (not in Big5; table made from the lexicon with
# OpenCC s2t). A little simplified text in the corpus otherwise gives 个 its
# own context rows, which then beat 個.
import os
SIMPLIFIED = set()
_simplified = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'sources', 'variants', 'simplified.tsv')
if os.path.exists(_simplified):
    for _l in open(_simplified, encoding='utf-8'):
        if not _l.startswith('#'):
            _a, _b = _l.rstrip('\n').split('\t'); CHARS.setdefault(_a, _b); SIMPLIFIED.add(_a)

_table = str.maketrans(CHARS)

def base_word(word):
    # spellings that are never the form to prefer: variant words, simplified and Japanese forms
    out = ''.join(CHARS[c] if c in SIMPLIFIED else c for c in word)
    for variant, preferred in WORDS:
        out = out.replace(variant, preferred)
    return out

def base(word):
    out = word.translate(_table)
    for variant, preferred in WORDS:
        out = out.replace(variant, preferred)
    return out
