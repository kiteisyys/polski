#!/usr/bin/env python3
"""Hungarian build: reuses build.py's parser with a Hungarian G2P. Output in hu/."""
import re, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build as B
B.OUT = B.ROOT + '/hu'
B.WORD = re.compile(r"[a-zA-ZáéíóöőúüűÁÉÍÓÖŐÚÜŰ]+")
V = {'a': ('ɒ', 'aw'), 'á': ('aː', 'aa'), 'e': ('ɛ', 'eh'), 'é': ('eː', 'ay'), 'i': ('i', 'ee'), 'í': ('iː', 'eeː'), 'o': ('o', 'oh'), 'ó': ('oː', 'ohː'),
     'ö': ('ø', 'ö'), 'ő': ('øː', 'öː'), 'u': ('u', 'oo'), 'ú': ('uː', 'ooː'), 'ü': ('y', 'ü'), 'ű': ('yː', 'üː')}
C = {'ts': ('t͡s', 'ts'), 'tS': ('t͡ʃ', 'ch'), 'dz': ('d͡z', 'dz'), 'dZ': ('d͡ʒ', 'j'), 'ɟ': ('ɟ', 'dy'), 'c': ('c', 'ty'), 'ɲ': ('ɲ', 'ny'), 'ʃ': ('ʃ', 'sh'), 'ʒ': ('ʒ', 'zh'), 'j': ('j', 'y'), 'ŋ': ('ŋ', 'ng')}
DI = {'dzs': 'dZ', 'cs': 'tS', 'dz': 'dz', 'gy': 'ɟ', 'ly': 'j', 'ny': 'ɲ', 'sz': 's', 'ty': 'c', 'zs': 'ʒ'}
LONG = {'ccs': 'tS', 'ddz': 'dz', 'ggy': 'ɟ', 'lly': 'j', 'nny': 'ɲ', 'ssz': 's', 'tty': 'c', 'zzs': 'ʒ'}
ONE = {'c': 'ts', 's': 'ʃ', 'w': 'v', 'q': 'k', 'y': 'i'}
VOICED = {'b': 'p', 'd': 't', 'g': 'k', 'v': 'f', 'z': 's', 'ʒ': 'ʃ', 'dz': 'ts', 'dZ': 'tS', 'ɟ': 'c'}
UNV = {v: k for k, v in VOICED.items()}
SPELL = {'széchenyi': 'szécsényi', 'unicum': 'unikum', 'tóth': 'tót', 'wifi': 'vifi', 'technológiai': 'tehnológiai', 'krystal': 'krisztal', 'krystalnak': 'krisztalnak', 'taxi': 'takszi', 'taxival': 'takszival', 'taxit': 'takszit', 'helló': 'heló'}
def toks(w):
    w = SPELL.get(w, w); ph = []; i = 0
    while i < len(w):
        for n in (3, 2):
            g = w[i:i + n]
            if n == 3 and g in LONG: ph += [LONG[g]] * 2; i += 3; break
            if g in DI: ph.append(DI[g]); i += len(g); break
        else:
            c = w[i]
            if c == 'x': ph += ['k', 's']
            elif c in V: ph.append(c)
            elif c.isalpha(): ph.append(ONE.get(c, c))
            i += 1
    out = []
    for p in ph:  # fusions: t/d + s -> long ch, t + sz -> long ts, n/d/t/l/gy/ny + j -> long soft
        q = out[-1] if out else None
        if p == 'ʃ' and q in ('t', 'd'): out[-1] = 'tS'; out.append('tS')
        elif p == 's' and q == 't': out[-1] = 'ts'; out.append('ts')
        elif p == 'j' and q in ('ɲ', 'n'): out[-1] = 'ɲ'; out.append('ɲ')
        elif p == 'j' and q in ('d', 'ɟ'): out[-1] = 'ɟ'; out.append('ɟ')
        elif p == 'j' and q in ('t', 'c'): out[-1] = 'c'; out.append('c')
        elif p == 'j' and q == 'l': out[-1] = 'j'; out.append('j')
        else: out.append(p)
    out = [p for k, p in enumerate(out) if not (0 < k < len(out) - 1 and p == out[k - 1] and out[k + 1] not in V and out[k + 1] != p)]
    for k in range(len(out) - 2, -1, -1):
        a, b = out[k], out[k + 1]
        if a == 's' and b == 'ʃ': out[k] = 'ʃ'; continue
        if b in UNV or b == 'h':
            if a in VOICED and b != a: out[k] = VOICED[a]
        elif b in VOICED and b != 'v' and a in UNV: out[k] = UNV[a]
        if a == 'n' and b in ('k', 'g'): out[k] = 'ŋ'
    return out
def word_pron(w):
    ph = toks(w.lower()); nuc = [k for k, p in enumerate(ph) if p in V]
    if not nuc: syl = [ph]
    else:
        bounds = [0] + [(b - 1 if b - a > 1 else b) for a, b in zip(nuc, nuc[1:])] + [len(ph)]
        syl = [ph[x:y] for x, y in zip(bounds, bounds[1:])]
    ipa = []; resp = []
    for k, s in enumerate(syl):
        ipa.append(('ˈ' if k == 0 and len(syl) > 1 else '') + ''.join((V.get(p) or C.get(p) or (p, p))[0] for p in s))
        r = ''.join((V.get(p) or C.get(p) or (p, p))[1] for p in s)
        resp.append(r.upper().replace('Ö', 'Ö').replace('Ü', 'Ü') if k == 0 and len(syl) > 1 else r)
    return '.'.join(ipa), '-'.join(resp)
def phrase_pron(text):
    ws = B.WORD.findall(text); a = [word_pron(w) for w in ws]
    return ' '.join(x[0] for x in a), ' '.join(x[1] for x in a)
B.PRON = phrase_pron
if __name__ == '__main__':
    if len(sys.argv) > 1:
        for w in sys.argv[1:]: print(w, *phrase_pron(w))
    else: B.main()
