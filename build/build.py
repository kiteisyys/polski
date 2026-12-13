#!/usr/bin/env python3
"""Parse content/*.txt -> app/data.js and build/audio_list.json. Also Polish G2P."""
import re, json, sys, os, glob
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = ROOT  # language folder: content/ in, data.js + audio_list.json out
PRON = None

# ---------------- G2P ----------------
VOW = set('aeiouyóąę')
SPELL = {'wifi': 'łifi', 'pizza': 'picca', 'jabłko': 'japko', 'piętnaście': 'pietnaście', 'dziewiętnaście': 'dziewietnaście', 'pięćset': 'pieńcet'}
FIXED = {'menu': ('mɛ.ˈni', 'meh-NEE')}
ANTE = ('muzyk', 'matematyk', 'fizyk', 'ameryk', 'polityk', 'gramatyk', 'afryk', 'czterysta', 'osiemset', 'siedemset')
AU = ('auto', 'restaur', 'sauna', 'pauz', 'laur')
VOICED = {'b': 'p', 'd': 't', 'g': 'k', 'v': 'f', 'z': 's', 'Z': 'S', 'ʑ': 'ɕ', 'dz': 'ts', 'dZ': 'tS', 'dʑ': 'tɕ'}
UNVOICED = {v: k for k, v in VOICED.items()}
VL = set(UNVOICED) | {'x'}
OBS = set(VOICED) | VL
SON = {'m', 'n', 'ɲ', 'ŋ', 'l', 'r', 'j', 'w'}
LIQ = {'r', 'l', 'w', 'j', 'v'}
PV = {'a', 'e', 'i', 'o', 'u', 'y', 'ą', 'ę'}

def tokens(w):
    w = SPELL.get(w, w)
    if re.search(r'[^aeiouyóąę]ł$', w): w = w[:-1]
    au = any(a in w for a in AU)
    ph = []; rz = set(); i = 0; n = len(w)
    def nxt(k): return w[i + k] if i + k < n else ''
    while i < n:
        c = w[i]
        soft = {'s': 'ɕ', 'z': 'ʑ', 'c': 'tɕ', 'n': 'ɲ'}
        if w.startswith('dzi', i):
            ph.append('dʑ'); i += 2
            if nxt(1) and nxt(1) in VOW: i += 1
            continue
        if w.startswith('dź', i): ph.append('dʑ'); i += 2; continue
        if w.startswith('dż', i): ph.append('dZ'); i += 2; continue
        if w.startswith('dz', i): ph.append('dz'); i += 2; continue
        if w.startswith('ch', i): ph.append('x'); i += 2; continue
        if w.startswith('cz', i): ph.append('tS'); i += 2; continue
        if w.startswith('sz', i): ph.append('S'); i += 2; continue
        if w.startswith('rz', i): rz.add(len(ph)); ph.append('Z'); i += 2; continue
        if c in soft and nxt(1) == 'i':
            ph.append(soft[c]); i += 1
            if nxt(1) and nxt(1) in VOW: i += 1
            continue
        if c == 'i':
            if ph and ph[-1] not in PV and nxt(1) and nxt(1) in VOW:
                if ph[-1] not in ('j', 'l'): ph.append('j')
                elif ph[-1] == 'l': ph.append('j')
                i += 1; continue
            ph.append('i'); i += 1; continue
        if c == 'u' and au and ph and ph[-1] == 'a': ph.append('w'); i += 1; continue
        m = {'ó': 'u', 'w': 'v', 'ł': 'w', 'h': 'x', 'c': 'ts', 'ż': 'Z', 'ś': 'ɕ', 'ź': 'ʑ', 'ć': 'tɕ', 'ń': 'ɲ', 'q': 'k', 'x': 'ks'}
        if c == 'x': ph += ['k', 's']
        elif c.isalpha(): ph.append(m.get(c, c))
        i += 1
    # nasals
    out = []; rz2 = set()
    for k, p in enumerate(ph):
        if k in rz: rz2.add(len(out))
        if p in ('ą', 'ę'):
            base = 'o' if p == 'ą' else 'e'
            nx = ph[k + 1] if k + 1 < len(ph) else None
            if nx is None: out.append('ą' if p == 'ą' else 'e')
            elif nx in ('p', 'b'): out += [base, 'm']
            elif nx in ('t', 'd', 'ts', 'dz', 'tS', 'dZ'): out += [base, 'n']
            elif nx in ('tɕ', 'dʑ'): out += [base, 'ɲ']
            elif nx in ('k', 'g'): out += [base, 'ŋ']
            elif nx in ('l', 'w'): out.append(base)
            else: out.append(p)
        else: out.append(p)
    ph = ['ŋ' if p == 'n' and k + 1 < len(out) and out[k + 1] in ('k', 'g') else p for k, p in enumerate(out)]
    # progressive devoicing of w / rz
    for k in range(1, len(ph)):
        if (ph[k] == 'v' or k in rz2) and ph[k - 1] in VL: ph[k] = VOICED[ph[k]]
    return ph

def voice(ph, final_voiceless=True):
    ph = list(ph)
    if final_voiceless and ph and ph[-1] in VOICED: ph[-1] = VOICED[ph[-1]]
    for k in range(len(ph) - 2, -1, -1):
        if ph[k] in OBS and ph[k + 1] in OBS:
            if ph[k + 1] in VL and ph[k] in VOICED: ph[k] = VOICED[ph[k]]
            elif ph[k + 1] in VOICED and ph[k] in UNVOICED and ph[k+1] != 'v': ph[k] = UNVOICED[ph[k]]
    return ph

def syllables(ph):
    nuc = [k for k, p in enumerate(ph) if p in PV]
    if not nuc: return [ph]
    bounds = [0]
    for a, b in zip(nuc, nuc[1:]):
        run = list(range(a + 1, b)); k = len(run)
        if k <= 1: cut = a + 1
        elif k == 2 and ph[run[1]] == 'j': cut = a + 1
        elif k >= 3: cut = b - 2 if (ph[b - 1] in LIQ and ph[b - 2] not in SON) else b - 1
        elif ph[run[0]] in SON: cut = a + 2
        elif ph[run[1]] in LIQ: cut = a + 1
        else: cut = a + 2
        bounds.append(cut)
    bounds.append(len(ph))
    return [ph[x:y] for x, y in zip(bounds, bounds[1:])]

IPA = {'S': 'ʂ', 'Z': 'ʐ', 'tS': 't͡ʂ', 'dZ': 'd͡ʐ', 'tɕ': 't͡ɕ', 'dʑ': 'd͡ʑ', 'ts': 't͡s', 'dz': 'd͡z', 'e': 'ɛ', 'o': 'ɔ', 'y': 'ɨ', 'ą': 'ɔ̃', 'ę': 'ɛ̃'}
RESP = {'a': 'ah', 'e': 'eh', 'i': 'ee', 'o': 'oh', 'u': 'oo', 'y': 'ih', 'ą': 'ohⁿ', 'ę': 'ehⁿ', 'S': 'sh', 'Z': 'zh', 'ɕ': "sh'", 'ʑ': "zh'",
        'tS': 'ch', 'dZ': 'j', 'tɕ': "ch'", 'dʑ': "j'", 'x': 'kh', 'ɲ': 'ny', 'ŋ': 'ng', 'j': 'y'}

def stress_index(w, n):
    if n <= 1: return 0
    if n >= 3 and (any(w.startswith(a) for a in ANTE) or re.search(r'(liśmy|łyśmy|liście|łyście)$', w)): return n - 3
    return n - 2

def word_pron(w, final_voiceless=True):
    w = w.lower()
    if w in FIXED: return FIXED[w]
    tk = tokens(w)
    ph = voice(tk, final_voiceless and any(p in PV for p in tk))
    ph = [p for k, p in enumerate(ph) if not (k and p == ph[k - 1] and p in ('dʑ', 'tɕ'))]
    syl = syllables(ph)
    has_v = any(p in PV for p in ph)
    st = stress_index(w, len(syl)) if has_v else -1
    ipa = []; resp = []
    for k, s in enumerate(syl):
        ipa.append(('ˈ' if k == st and len(syl) > 1 else '') + ''.join(IPA.get(p, p) for p in s))
        r = ''
        for j, p in enumerate(s):
            x = RESP.get(p, p)
            if p == 'ɲ' and (j == len(s) - 1 or s[j + 1] not in PV): x = "n'"
            r += x
        resp.append(r.upper() if k == st and len(syl) > 1 else r)
    return '.'.join(ipa), '-'.join(resp)

WORD = re.compile(r"[a-zA-ZąćęłńóśźżĄĆĘŁŃÓŚŹŻ]+")

def phrase_pron(text):
    ws = WORD.findall(text)
    ipas = []; resps = []
    for k, w in enumerate(ws):
        lw = w.lower()
        if lw in ('w', 'z') and k + 1 < len(ws):
            first = voice(tokens(ws[k + 1].lower()), True)[0]
            p = tokens(lw)[0]
            if first in VL: p = VOICED[p]
            ipas.append(IPA.get(p, p)); resps.append(RESP.get(p, p)); continue
        a, b = word_pron(lw)
        ipas.append(a); resps.append(b)
    return ' '.join(ipas), ' '.join(resps)

# ---------------- content parse ----------------
def parse():
    units = []; cur = None; card = None
    for f in sorted(glob.glob(OUT + '/content/0*.txt')):
        for line in open(f, encoding='utf8'):
            line = line.rstrip('\n')
            if not line.strip(): continue
            if line.startswith('## '):
                i, sec, title, icon, mins = [x.strip() for x in line[3:].split('|')]
                cur = {'id': i, 'sec': sec, 'title': title, 'icon': icon, 'min': int(mins), 'cards': [], 'quiz': [], 'pairs': []}
                units.append(cur); card = None
            elif line.startswith('# '):
                card = {'h': line[2:].strip(), 'b': []}; cur['cards'].append(card)
            elif line.startswith('? '):
                q, rest = line[2:].split(' :: ')
                opts, _, ex = rest.partition(' ;; ')
                q, _, en = q.partition(' // ')
                cur['quiz'].append({'q': q.strip(), 'en': en.strip(), 'o': [o.strip() for o in opts.split(' | ')], 'x': ex.strip()})
            elif line.startswith('~ '):
                cur['pairs'].append([x.strip() for x in line[2:].split(' / ')])
            elif line.startswith('- ') and ' = ' in line:
                pl, rest = line[2:].split(' = ', 1)
                en, _, note = rest.partition(' ; ')
                card['b'].append({'t': 'i', 'pl': pl.strip(), 'en': en.strip(), 'n': note.strip()})
            elif line.startswith('- '):
                card['b'].append({'t': 'p', 'x': '• ' + line[2:]})
            elif line.startswith('|'):
                row = [c.strip() for c in line.strip().strip('|').split('|')]
                if card['b'] and card['b'][-1]['t'] == 't': card['b'][-1]['r'].append(row)
                else: card['b'].append({'t': 't', 'r': [row]})
            else:
                card['b'].append({'t': 'p', 'x': line})
    return units

def norm(s):
    return re.sub(r'[.!]+$', '', s.strip()).lower()

def quiz_audio(u, q):
    c = q['o'][0]
    if c.startswith('-'): return None
    if '___' in q['q']:
        s = q['q']
        if ':' in s: s = s.split(':', 1)[1]
        s = re.sub(r'\([^)]*\)', '', s).replace('___', c)
        s = re.sub(r'\s+', ' ', s).strip()
        if re.search(r'[a-z]', s) and not re.search(r'\b(which|how|where|is|the)\b', s.lower()): return s
        return None
    if u['id'].startswith('g') and c.endswith('.'): return c
    return None

def main():
    units = parse()
    phrases = {}  # key -> tts text
    def add(s):
        k = norm(s)
        if k and k not in phrases: phrases[k] = s.strip()
    for u in units:
        for c in u['cards']:
            for b in c['b']:
                if b['t'] == 'i': add(b['pl'])
                txts = [b.get('x', '')] + [cell for r in b.get('r', []) for cell in r]
                for t in txts:
                    for m in re.findall(r'\{([^}]+)\}', t): add(m)
        for q in u['quiz']:
            a = quiz_audio(u, q)
            q['a'] = a or ''
            if a: add(a)
        for p in u['pairs']:
            for w in p: add(w)
    words = set()
    for k in list(phrases):
        for w in WORD.findall(k): words.add(w.lower())
    for w in sorted(words):
        if w not in phrases and len(w) > 1: phrases[w] = w
    pron = {}
    for k, t in phrases.items():
        pron[k] = list((PRON or phrase_pron)(k))
    lex = {}
    for u in units:
        for c in u['cards']:
            for b in c['b']:
                if b['t'] == 'i' and len(WORD.findall(b['pl'])) == 1:
                    lex.setdefault(norm(b['pl']), b['en'])
    for line in open(OUT + '/content/lex.txt', encoding='utf8'):
        if '=' in line:
            a, b = line.strip().split('=', 1); lex[a.strip().lower()] = b.strip()
    keys = sorted(phrases)
    json.dump({'keys': keys, 'text': [phrases[k] for k in keys]}, open(OUT + '/audio_list.json', 'w', encoding='utf8'), ensure_ascii=False)
    data = {'units': units, 'pron': pron, 'lex': lex}
    with open(OUT + '/data.js', 'w', encoding='utf8') as f:
        f.write('window.DATA=' + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';')
    items = sum(1 for u in units for c in u['cards'] for b in c['b'] if b['t'] == 'i')
    print('units', len(units), 'items', items, 'quiz', sum(len(u['quiz']) for u in units), 'pairs', sum(len(u['pairs']) for u in units), 'audio keys', len(keys), 'minutes', sum(u['min'] for u in units))

if __name__ == '__main__':
    if len(sys.argv) > 1:
        for w in sys.argv[1:]: print(w, *phrase_pron(w))
    else: main()
