#!/usr/bin/env python3
"""The texts that a person sees, as far as a machine can judge them (brand/words.md). texts.py [--faults]
Looks whether every text that a program asks for is there and gets what has to be filled in, whether one is there that nobody uses, and whether words
from the workshop, wrong names of this system, or full stops on buttons are in what everybody reads. --faults plants one mistake of each kind and
looks whether it is noticed. What it cannot say: whether somebody understands it."""
import glob, os, re, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
read = lambda f: open(R + f).read()
# Words nobody outside knows, or that have another name now, and where they may stand because they are explained there or are for people who look for them
BAD = {r'stalls?': (), r'checkweighm[ae]n': ('guide/install.txt',), r'grants?': (), r'the desk\b': (), r'kernels?': ('guide/change.txt', 'guide/write.txt'), r'process(?:es)?': (), r'ports?': (), r'the kits?\b': (), r'weighed': ('guide/install.txt',),
       r'let in\b': (), r'switch(?:ed)? off the (?:computer|system)': (), r'the journal\b': (), r'your rounds\b': (), r'the other side\b': (), r'Humboldt OS': (), r'the gallery\b': (), r'compil\w+': ('guide/write.txt', 'texts step', 'guide/change.txt'),
       r'tokens?\b': ('texts tb_', 'guide/models.txt'), r'bytes from the disk': (), r'does not take it': (), r'did not take it': ()}
def texts(t):
    d = {}
    for l in t.splitlines():
        if l and l[0] != '#': n, *x = l.split('|'); d[n] = x
    return d
def look(programs, table, others):
    """programs: name -> text. table: assets/texts.txt. others: name -> text that everybody reads. What is wrong, as a list"""
    d = texts(table); wrong = []; used = set(); starts = set()
    for f, s in programs.items():
        s = re.sub(r'(?m)^\s*#.*$', '', s)
        for m in re.finditer(r'\b(worded|wording)\("([a-z_0-9]+)"((?:[^()]|\((?:[^()]|\((?:[^()]|\([^()]*\))*\))*\))*)\)', s):
            how, n, a = m[1], m[2], []; depth = 0; now = ''
            for c in m[3][1:]:
                if c == ',' and not depth: a.append(now.strip()); now = ''; continue
                depth += c in '([{'; depth -= c in ')]}'; now += c
            a.append(now.strip()); used.add(n)
            if n not in d: wrong.append(f'{f}: there is no text "{n}"'); continue
            k = a.pop(0) if how == 'wording' else '0'
            if k.isdigit() and int(k) >= len(d[n]): wrong.append(f'{f}: "{n}" has {len(d[n])} texts, and number {k} is asked for'); continue
            which = [d[n][int(k)]] if k.isdigit() else d[n]
            for i, sign in ((0, '{a}'), (1, '{b}')):
                has = any(sign in x for x in which)
                if a[i] == 'nil' and has and k.isdigit(): wrong.append(f'{f}: nothing is filled in for {sign} of "{n}": {which[0]}')
                if a[i] != 'nil' and not has: wrong.append(f'{f}: {a[i]} is given to "{n}", which has no {sign}')
        used |= {n for n in d if re.search(r'"' + re.escape(n) + '"', s)}; starts |= set(re.findall(r'join\("([a-z_]+_)"', s))
    starts |= {'tb_way_', 'check_buttons_', 'check_title_', 'check_who_', 'kind_', 'model_hint_', 'use_'}
    wrong += [f'nobody uses "{n}"' for n in d if n not in used and not any(n.startswith(x) for x in starts)]
    for n, x in d.items():
        if 'buttons' in n or n in ('tb_send', 'tb_tabs', 'tb_kinds'):
            wrong += [f'a full stop on a button or a heading: {n}: {t}' for t in x[:3] if t.endswith('.')]
    for n, t in [*((f'texts {n}', t) for n, x in d.items() for t in x), *((f, l) for f, s in others.items() for l in s.splitlines() if not l.startswith(('% ', '    ')))]:
        for w, may in BAD.items():
            m = re.search(r'\b' + w + r'\b' if w[-1] != 'b' else r'\b' + w, t, re.I)
            if m and not any(n.startswith(x) for x in may): wrong.append(f'"{m[0]}" in {n}: {t[:90]}')
    return wrong
def everything():
    p = {f[len(R):]: open(f).read() for f in glob.glob(R + 'programs/*.txt') + glob.glob(R + 'lib/*.txt')}
    o = {f[len(R):]: open(f).read() for f in glob.glob(R + 'guide/*.txt')}
    o['Welcome'] = read('new/Welcome.txt'); o['starters'] = read('assets/starters.txt')
    for f in ('assets/voice.txt', 'assets/gallery.txt', 'assets/journal.txt'): o[f] = '\n'.join(re.sub(r'https?://\S+?(?=\|)', '', l.partition('|')[2]) for l in read(f).splitlines() if l[:1] != '#')
    return p, read('assets/texts.txt'), o
if __name__ == '__main__':
    p, t, o = everything(); wrong = look(p, t, o)
    for w in wrong: print('WRONG', w)
    if '--faults' in sys.argv:
        planted = [('a text that is missing', lambda: (p, t.replace('\ncheck_window|', '\ncheck_door|'), o)), ('a text that nobody uses', lambda: (p, t + 'zz_nobody|x\n', o)), ('nothing filled in', lambda: (p, t.replace('check_window|Safety check', 'check_window|Safety check {a}'), o)),
                   ('something given that has no place', lambda: (p, t.replace('open_failed|"{a}"', 'open_failed|It'), o)), ('a word of the workshop', lambda: (p, t.replace('tb_start|Taylor', 'tb_start|In the stall Taylor'), o)), ('the old name', lambda: (p, t, {**o, 'guide/start.txt': o['guide/start.txt'].replace('Tailorbird OS', 'Humboldt OS', 1)})),
                   ('a number too far', lambda: ({**p, 'x': 'fn f() { return wording("check_window", 3, nil, nil) }'}, t, o)), ('a full stop on a button', lambda: (p, t.replace('|Install program|', '|Install program.|'), o))]
        for n, f in planted:
            more = set(look(*f())) - set(wrong); print('noticed' if more else 'NOT NOTICED', n); wrong += [] if more else [n]
    print(f'{len(texts(t))} lines of texts, {sum(map(len, texts(t).values()))} texts. {len(wrong)} wrong'); sys.exit(bool(wrong))
