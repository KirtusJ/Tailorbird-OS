#!/usr/bin/env python3
"""How the answer of a model is read (engine/answer.txt) against a second reader in Python: answers in the right form, in the forms models like to
write, broken off, and noise; whole, and cut into random pieces as they come from the network. answer.py CANARY [HOW MANY] [SEED]"""
import ctypes, os, random, re, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); C = sys.argv[1]; HOW = int(sys.argv[2]) if len(sys.argv) > 2 else 20000; r = random.Random(int(sys.argv[3]) if len(sys.argv) > 3 else 1); d = tempfile.mkdtemp()
TEXT = os.environ.get('ANSWER', ROOT + '/engine/answer.txt')
subprocess.run([C, 'make', TEXT, '-o', d + '/c.canary'], check=True, stdout=subprocess.DEVNULL); subprocess.run([C, 'object', d + '/c.canary', '-o', d + '/c.o'], check=True); subprocess.run(['gcc', '-shared', '-o', d + '/c.so', d + '/c.o'], check=True)
lib = ctypes.CDLL(d + '/c.so'); lib.answer.restype = ctypes.c_uint64; lib.answer.argtypes = [ctypes.c_char_p, ctypes.c_uint64, ctypes.c_void_p, ctypes.c_uint64]
SORTS = {'app': 1, 'application': 1, 'script': 2, 'text': 3, 'picture': 4, 'table': 5, 'page': 6, 'answer': 7, 'review': 8}
def real(t, cuts):
    o = (ctypes.c_uint64 * 32)()
    for k in cuts: lib.answer(t[:k], k, o, 0)
    has = lib.answer(t, len(t), o, 1); at = lambda x: t[x & 0xffffffff:x >> 32]
    return dict(has=has, sort=o[2], title=at(o[3]), about=at(o[4]), piece=at(o[5]) if o[6] else b'', uses=[at(o[8 + i]) for i in range(o[7])], open=o[1] == 1, lines=o[18])
M = b' \t\r*_#>'
def judge(t):
    a = dict(sort=0, title=b'', about=b'', piece=b'', uses=[], open=False, lines=0); done = talk = False; part = 0; fence = 0; body = []
    lines = t.split(b'\n'); 
    if lines[-1] == b'': lines.pop()
    at = 0
    for l in lines:
        raw = t[at:at + len(l) + 1]; at += len(l) + 1
        if part == 1:
            k = len(l) - len(l.lstrip(b'`'))
            if k >= fence and l[k:].strip(M) == b'': part = 2; continue
            body.append(raw); continue
        x = l.lstrip(M); k = len(x) - len(x.lstrip(b'`'))
        if k >= 3:
            if part == 0: part = 1; fence = k
            continue
        x = x.rstrip(M) if x else x
        if not l.lstrip(M): continue
        full = l.lstrip(M); w = re.match(rb'[A-Za-z]*', full).group().lower(); rest = full[len(w):].lstrip(M)
        if w == b'done' and len(rest) <= 1: done = True; continue
        if w in (b'use', b'kind', b'title', b'about') and rest[:1] == b':':
            v = rest[1:].lstrip(M); v = v.rstrip(b' \t\r*_')
            if w == b'use':
                if v:
                    if len(a['uses']) < 8: a['uses'].append(v)
                    continue
            elif part == 0:
                if w == b'kind': a['sort'] = {k[:8]: x for k, x in SORTS.items()}.get(re.match(rb'[A-Za-z]{0,8}', v).group().decode().lower(), 99)      # eight letters say enough
                else: a[w.decode()] = v
                continue
        talk = True
    a['piece'] = b''.join(body); a['lines'] = len(body); a['open'] = part == 1
    a['has'] = (1 if body else 0) + (2 if a['uses'] else 0) or (8 if done else 4 if talk else 0)
    return a
WORDS = ['KIND', 'TITLE', 'ABOUT', 'USE', 'DONE', 'kind', 'Title', 'about', 'use', 'Done', 'KINDS', 'US', 'DON']; VALUES = ['app', 'Script', 'text', 'PICTURE', 'table', 'page', 'answer', 'review', 'application', 'poem', 'apps', '', 'read /notes/plan.txt', 'Shopping', 'A list: of things, with ü', '*bold*', '```', ':', 'x' * 300]
LINES = ['', '```', '````', '`````', '``', '```humboldt', '  ```', '``` ', '```x```', 'fn main() {', '    x = "KIND: app"', 'USE: read a', 'Here is what I made.', '---', '> quoted', '\x00\xff', 'é' * 5]
def line():
    if r.random() < .45: w = r.choice(WORDS); m = r.choice(['', '', '**', '# ', '> ', '- ', '_', ' ', '\t']); return m + w + r.choice(['', '**', ' ']) + r.choice([':', ':', ':', '', '.', '!!']) + r.choice(['', ' ', '** ', '  ']) + r.choice(VALUES) + r.choice(['', '**', ' ', '\r', '_'])
    return r.choice(LINES) + r.choice(['', '', '\r', ' '])
kinds = {}
for i in range(HOW):
    if r.random() < .3: t = f"KIND: {r.choice(list(SORTS))}\nTITLE: A\nABOUT: b\n```\n" + '\n'.join(line() for _ in range(r.randrange(9))) + '\n```\n'
    else: t = '\n'.join(line() for _ in range(r.randrange(14))) + r.choice(['', '\n'])
    if r.random() < .04: t = '\n'.join('USE: read ' + str(j) for j in range(r.randrange(6, 14)))
    t = t.encode('latin-1' if r.random() < .1 else 'utf8', 'replace')
    if r.random() < .1 and t: t = t[:r.randrange(len(t))]
    cuts = sorted(r.randrange(len(t) + 1) for _ in range(r.randrange(6))); a, b = real(t, cuts), judge(t)
    if a != b: sys.exit(f'WRONG: {t!r}\ncut at {cuts}\n{a}\nand not\n{b}')
    kinds[a['has']] = kinds.get(a['has'], 0) + 1
print(f'{HOW} answers read as by the second reader. What was in them: {dict(sorted(kinds.items()))}')
