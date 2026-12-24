#!/usr/bin/env python3
"""Contrast of the colours that stand on each other, by WCAG 2.2, 1.4.3: 4.5 for text, 3 for large text and for the lines of controls. contrast.py"""
import os, re, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'; s = open(R + 'programs/screen.txt').read(); t = open(R + 'programs/tailorbird.txt').read()
names = {int(m[2]): m[1] for m in re.finditer(r'const (T_\w+) = (\d+)', open(R + 'lib/screen.txt').read())}
def theme(n): b = bytes.fromhex(re.search(r'data %s = ([0-9a-f ]+)' % n, s)[1]); return {names[i]: b[i * 4] | b[i * 4 + 1] << 8 | b[i * 4 + 2] << 16 for i in range(16) if i in names}
def lum(c): f = lambda v: v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4; r, g, b = (f((c >> k & 255) / 255) for k in (16, 8, 0)); return .2126 * r + .7152 * g + .0722 * b
def ratio(a, b): a, b = sorted((lum(a), lum(b))); return (b + .05) / (a + .05)
def mix(d, s, a): return sum((((s >> k & 255) * a + (d >> k & 255) * (256 - a)) >> 8) << k for k in (0, 8, 16))
low = 0
def pair(where, what, a, on, b, least=4.5):
    global low; r = ratio(a, b); low += r < least; print(('      ' if r >= least else 'LOW   ') + f'{r:5.2f} {where}: {what} on {on}')
for n in ('LIGHT', 'DARK'):
    c = theme(n)
    for a in ('T_INK', 'T_FAINT'):
        for b in ('T_PAPER', 'T_SHADE', 'T_FIELD', 'T_CHOSEN'): pair(n, a, c[a], b, c[b])
    pair(n, 'T_SEA', c['T_SEA'], 'T_PAPER', c['T_PAPER']); pair(n, 'the main button', c['T_ONSEA'], 'T_SEA', c['T_SEA'])
    for sign, k, a in (('+', 0x2f9d6a, 46), ('-', 0xd4553c, 42)): pair(n, 'a changed line ' + sign, c['T_INK'], 'its ground', mix(c['T_FIELD'], k, a))
    pair(n, 'the bar', c['T_SNOW'], 'T_NIGHT', c['T_NIGHT']) if 'T_NIGHT' in c else None
k = {m[1]: int(m[2], 16) for m in re.finditer(r'^const ([A-Z]+) = (0x[0-9a-f]+)', t, re.M)}; deep = 0x0b1d2f; button = 0x1e3f5e
for a in ('WHITE', 'QUIET', 'AMBER', 'WELL', 'NOTWELL'):
    for b, v in (('GROUND', k['GROUND']), ('PANEL', k['PANEL']), ('the sheet', deep), ('a button', button)): pair('Tailorbird', a, k[a], b, v)
for w, a, b in (('numbers of lines', int(re.search(r'v, (0x\w+)\)\n        if in_words', t)[1], 16), deep), ('Open', 0x06202b, k['TEAL']), ('Tell Taylor', 0x2b2410, 0xf2c230), ('Stop the work', 0x33120a, k['NOTWELL'])): pair('Tailorbird', w, a, '%06x' % b, b)
print(low, 'too low'); sys.exit(low > 0)
