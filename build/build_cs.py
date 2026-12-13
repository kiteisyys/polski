#!/usr/bin/env python3
"""Czech build: reuses build.py's parser with a Czech G2P. Output in cs/."""
import re, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build as B
B.OUT = B.ROOT + '/cs'
B.WORD = re.compile(r"[a-zA-ZáčďéěíňóřšťúůýžÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ]+")
V = {'a': ('a', 'ah'), 'á': ('aː', 'aa'), 'e': ('ɛ', 'eh'), 'é': ('ɛː', 'ehː'), 'i': ('ɪ', 'ih'), 'í': ('iː', 'ee'), 'o': ('o', 'oh'), 'ó': ('oː', 'ohː'), 'u': ('u', 'oo'), 'ú': ('uː', 'ooː'), 'R': ('r̩', 'r'), 'L': ('l̩', 'l')}
C = {'ts': ('t͡s', 'ts'), 'tS': ('t͡ʃ', 'ch'), 'dZ': ('d͡ʒ', 'j'), 'ɟ': ('ɟ', 'dy'), 'c': ('c', 'ty'), 'ɲ': ('ɲ', 'ny'), 'ʃ': ('ʃ', 'sh'), 'ʒ': ('ʒ', 'zh'), 'j': ('j', 'y'), 'x': ('x', 'kh'), 'ɦ': ('ɦ', 'h'), 'ř': ('r̝', 'rzh'), 'Ř': ('r̝̊', 'rsh'), 'ŋ': ('ŋ', 'ng')}
VOICED = {'b': 'p', 'd': 't', 'g': 'k', 'v': 'f', 'z': 's', 'ʒ': 'ʃ', 'ɟ': 'c', 'ɦ': 'x', 'dZ': 'tS', 'ř': 'Ř'}
UNV = {'p': 'b', 't': 'd', 'k': 'g', 'f': 'v', 's': 'z', 'ʃ': 'ʒ', 'c': 'ɟ', 'tS': 'dZ', 'x': 'ɦ'}
VL = set(UNV) | {'ts', 'Ř'}
MAP = {'á': 'á', 'é': 'é', 'í': 'í', 'ý': 'í', 'y': 'i', 'ó': 'ó', 'ú': 'ú', 'ů': 'ú', 'c': 'ts', 'č': 'tS', 'ď': 'ɟ', 'ť': 'c', 'ň': 'ɲ', 'š': 'ʃ', 'ž': 'ʒ', 'h': 'ɦ', 'w': 'v', 'q': 'k', 'ř': 'ř'}
SOFT = {'d': 'ɟ', 't': 'c', 'n': 'ɲ'}
SPELL = {'krystal': 'kristal', 'wifi': 'vifi', 'taxi': 'taksi', 'franz': 'franc'}
def toks(w):
    w = SPELL.get(w, w); ph = []; i = 0
    while i < len(w):
        c = w[i]; n = w[i + 1] if i + 1 < len(w) else ''
        if w.startswith('ch', i): ph.append('x'); i += 2; continue
        if c in SOFT and n in ('i', 'í', 'ě'):
            ph.append(SOFT[c]); i += 1; continue
        if c == 'ě':
            if ph and ph[-1] == 'm': ph.append('ɲ')
            elif ph and ph[-1] in ('b', 'p', 'v', 'f'): ph.append('j')
            ph.append('e'); i += 1; continue
        if c == 'x': ph += ['k', 's']
        elif c.isalpha(): ph.append(MAP.get(c, c))
        i += 1
    # syllabic r / l
    for k, p in enumerate(ph):
        if p in ('r', 'l'):
            prev = ph[k - 1] if k else None; nxt = ph[k + 1] if k + 1 < len(ph) else None
            if prev is not None and prev not in V and (nxt is None or nxt not in V): ph[k] = p.upper()
    # voicing
    for k in range(1, len(ph)):
        if ph[k] == 'ř' and ph[k - 1] in VL: ph[k] = 'Ř'
    if ph and ph[-1] in VOICED: ph[-1] = VOICED[ph[-1]]
    for k in range(len(ph) - 2, -1, -1):
        a, b = ph[k], ph[k + 1]
        if a == 's' and b == 'ɦ': ph[k + 1] = 'x'; continue
        if b in VL and a in VOICED: ph[k] = VOICED[a]
        elif b in VOICED and b not in ('v', 'ř') and a in UNV: ph[k] = UNV[a]
        if a == 'n' and b in ('k', 'g'): ph[k] = 'ŋ'
    return ph
def word_pron(w):
    ph = toks(w.lower()); nuc = [k for k, p in enumerate(ph) if p in V]
    # ou / au diphthong: merge second vowel into the first syllable
    nuc = [k for j, k in enumerate(nuc) if not (ph[k] == 'u' and k and ph[k - 1] in ('o', 'a') and j and nuc[j - 1] == k - 1)]
    if not nuc: syl = [ph]
    else:
        bounds = [0]
        for a, b in zip(nuc, nuc[1:]):
            a2 = a + 1 if (a + 1 < b and ph[a + 1] == 'u' and ph[a] in ('o', 'a') and (a + 1) not in nuc) else a
            run = b - a2 - 1
            bounds.append(b if run <= 0 else (b - 1 if run == 1 else a2 + 2))
        bounds.append(len(ph)); syl = [ph[x:y] for x, y in zip(bounds, bounds[1:])]
    ipa = []; resp = []
    for k, s in enumerate(syl):
        ipa.append(('ˈ' if k == 0 and len(syl) > 1 else '') + ''.join((V.get(p) or C.get(p) or (p, p))[0] for p in s))
        r = ''.join((V.get(p) or C.get(p) or (p, p))[1] for p in s).replace('ohoo', 'ohw').replace('ahoo', 'ow')
        resp.append(r.upper() if k == 0 and len(syl) > 1 else r)
    return '.'.join(ipa), '-'.join(resp)
def phrase_pron(text):
    ws = B.WORD.findall(text); a = [word_pron(w) for w in ws]
    return ' '.join(x[0] for x in a), ' '.join(x[1] for x in a)
B.PRON = phrase_pron
if __name__ == '__main__':
    if len(sys.argv) > 1:
        for w in sys.argv[1:]: print(w, *phrase_pron(w))
    else: B.main()
