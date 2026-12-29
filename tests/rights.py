#!/usr/bin/env python3
"""rights.py: does every program have the rights for what it can come to ask for? The kernel ends a program that asks for more than it may, with the
reason 39, and what was in its window is gone. So the texts of all programs are read: from `main` on, which functions can be reached, also those of the
libraries, and which powers and servers stand in them. Against that stand the rights with which the desk, `start` and the other programs start each one.
A call that only runs in some cases counts too. Nothing is started here. usage: rights.py [show]"""
import os, re, sys
os.chdir(os.path.dirname(os.path.abspath(__file__)) + '/..'); SHOW = 'show' in sys.argv
# lamp starts itself with an input, and then only `worker` runs in it
FIRST = {('lamp', 'lamp'): 'worker'}
# With `key` it may write and has no network, otherwise the other way round. What it does in each case stands at the beginning of its `main`
HALF = {('weigh', 'partners')}
def text(f): return re.sub(r'"(?:\\.|[^"\\\n])*"', '""', re.sub(r"'(?:\\.|[^'\\\n])'", '0', re.sub(r'(?m)(^|\s)#.*$', r'\1', open(f).read())))
def parts(f):
    'functions, numbers with a name, and libraries of one text'
    s = text(f); F = {m[1]: m[2] for m in re.finditer(r'(?ms)^fn (\w+)(.*?)(?=^(?:fn|const|data|use) |\Z)', s)}
    return F, dict(re.findall(r'(?m)^const (\w+) = (.+?)\s*$', s)), [x for l in re.findall(r'(?m)^use (.+)$', s) for x in re.findall(r'\w+', l)]
LIB = {f[:-4]: parts('lib/' + f) for f in os.listdir('lib')}
class Text:
    def __init__(s, f):
        s.F, c, use = parts(f); s.F = dict(s.F); s.C = {}; seen = set(); todo = list(use)
        while todo:
            u = todo.pop()
            if u in seen or u not in LIB: continue
            seen.add(u); todo += LIB[u][2]; [s.F.setdefault(k, v) for k, v in LIB[u][0].items()]; s.C.update(LIB[u][1])
        s.C = {**LIB['os'][1], **s.C, **c}
    def value(s, e):
        'the number that an expression of names and numbers has, or None'
        for _ in range(9): e = re.sub(r'\b[A-Za-z_]\w*\b', lambda m: '(' + s.C[m[0]] + ')' if m[0] in s.C else m[0], e)
        return eval(e) if re.fullmatch(r'[\s\dxa-fA-F()|&+*<>-]+', e) else None
def split(s, i):
    'the values of the call whose bracket opens at i'
    o, d, a = [], 0, i + 1
    for j in range(i, len(s)):
        if s[j] in '([{': d += 1
        if s[j] in ')]}': d -= 1
        if d == 1 and s[j] == ',': o.append(s[a:j].strip()); a = j + 1
        if d == 0: return o + [s[a:j].strip()]
POWER = {0: 'TIMES', 1: 'RANDOMS', 2: 'LOGS', 3: 'READS', 4: 'WRITES'}; WORD = {'read': 'READS', 'write': 'WRITES', 'log': 'LOGS', 'random': 'RANDOMS'}
SYS = {7: 'STARTS', 24: 'STARTS', 10: 'SERVES', 25: 'SERVES', 29: 'SERVES', 11: 'SEES', 14: 'SEES', 31: 'SEES', 32: 'SEES', 22: 'SWITCHES', 27: 'OPENING', 28: 'GIVING', 34: 'GIVING', 38: 'GIVING', **{n: 'DEVICES' for n in (15, 16, 17, 18, 19, 21, 39)}}
def needs(t, first='main'):
    'right -> the way there from main; and calls of servers that no number stands in'
    way = {first: first}; todo = [first]; o = {}; dark = []
    while todo:
        f = todo.pop(0); b = t.F[f]
        for m in re.finditer(r'\b(\w+)\(', b):
            n = m[1]
            if n in t.F and n != f and n not in way and not (m.start() > 2 and b[m.start() - 1] == '.'): way[n] = way[f] + ' > ' + n; todo.append(n)
            if n in WORD and n not in t.F: o.setdefault(WORD[n], way[f])
            if n == 'host':
                a = split(b, m.end() - 1); p = t.value(a[0])
                if p in POWER: o.setdefault(POWER[p], way[f])
                if p == 6: o.setdefault('programs', way[f])
                if p == 5:
                    w = t.value(a[1]) if len(a) > 1 else None
                    if w in SYS: o.setdefault(SYS[w], way[f])
            if n == 'ask':
                v = t.value(split(b, m.end() - 1)[0].split('|')[0])
                if v is None: dark.append((way[f], split(b, m.end() - 1)[0]))
                else: o.setdefault(('server', v & 255), way[f])
    return o, dark
FILE = dict(re.findall(r'(?m)^program (\w+) (\S+)', open('system.txt').read())); T = {n: Text(f) for n, f in FILE.items()}; OS = T['start']
given = []                                              # program, rights, who starts it
desk = T['desk']; body = desk.F['rights_of']; base = desk.value(re.search(r'r = (.+)', body)[1])
src = re.search(r'(?ms)^fn rights_of.*?^}', open('programs/desk.txt').read())[0]
more = {w: desk.value(e) for w, e in re.findall(r'has\(words, "(\w+)"\) \{ r = r \| (.+?) \}', src)}; known = set(re.findall(r'has\([^"\n]*"(\w+)"\)', open('programs/desk.txt').read())) | {'system'}; bad = 0
# Mirror the one built-in launch adjustment only if the code applying it
# actually appears between rights_of and options in the launch function.
launcher = re.search(r'(?ms)^fn launch\(.*?^}', open('programs/desk.txt').read())[0]
installer_disk = re.search(
    r'(?m)^    r = rights_of\(piece_of\(l, 3\)\)\n(?:    #.*\n)*'
    r'    if name == "installer" \{ r = r \| (1 << 8 \+ DISK) x = none\(\) \}\n'
    r'    o = options\(name, r,', launcher)
for l in open('assets/apps.txt'):
    if l.startswith('#') or not l.strip(): continue
    n, _, _, w, _ = l.split('|'); r = base
    for x in w.split():
        r |= more.get(x, 0)
        if x not in known: bad += 1; print('WRONG', n, 'has the word', x, 'in assets/apps.txt, which the desk does not know')
    if n == 'installer' and installer_disk:
        r |= desk.value(installer_disk[1])
    given.append((n, r, 'desk'))
for who, t in T.items():
    s = re.sub(r'(?m)(^|\s)#.*$', r'\1', open(FILE[who]).read())
    if who == 'start': t.C['ALL'] = t.C.get('ALL', '0x1ffffffff')
    for n, e in re.findall(r'(?:options|service)\("(\w+)", ([^,\n]+),', s):
        v = t.value(e)
        if n in T and v is not None: given.append((n, v, who))
        elif n in T and (who, n) not in HALF: bad += 1; print('WRONG not read:', who, 'starts', n, 'with', e)
B = {k: OS.value(k) for k in ('TIMES', 'RANDOMS', 'LOGS', 'READS', 'WRITES', 'SYSTEM', 'STARTS', 'DEVICES', 'SERVES', 'SEES', 'SWITCHES', 'GIVING', 'OPENING')}; B['programs'] = 1 << 6
seen = set()
for n, r, who in given:
    seen.add(n); o, dark = needs(T[n], FIRST.get((who, n), 'main'))
    if SHOW: print(n, 'from', who, hex(r), sorted(str(k) for k in o), *(['  dark:', dark] if dark else []))
    for k, way in o.items():
        bit = 1 << 8 + k[1] if type(k) is tuple else B[k]
        if not r & bit: bad += 1; print('WRONG', n, 'as started by', who, 'may not', f'ask server {k[1]}' if type(k) is tuple else k, 'but can:', way)
print(len(given), 'starts of', len(seen), 'programs,', bad, 'wrong'); print('nobody seen to start:', *sorted(set(T) - seen)) if SHOW else 0; sys.exit(bool(bad))
