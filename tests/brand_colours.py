#!/usr/bin/env python3
"""Contrast of the colours of Mockingbird, Surfbird and Macaw, by WCAG 2.2, 1.4.3 (AA): at least 4.5 for text. Reads brand/*/colours.txt, and looks
whether the pages beside them name the same colours. usage: brand_colours.py"""
import glob, os, re, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); low = 0
def lum(c): f = lambda v: v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4; r, g, b = (f(int(c[k:k + 2], 16) / 255) for k in (1, 3, 5)); return .2126 * r + .7152 * g + .0722 * b
def ratio(a, b): a, b = sorted((lum(a), lum(b))); return (b + .05) / (a + .05)
for f in sorted(glob.glob(R + '/brand/*/colours.txt')):
    name = os.path.basename(os.path.dirname(f)); page = open(os.path.dirname(f) + '/README.md').read(); n = 0
    for l in open(f):
        if l[0] == '#': continue
        use, *c = [q.strip() for q in l.split('|')]; n += 1
        for when, a, b in (('day', *c[:2]), ('night', *c[2:])):
            r = ratio(a, b); bad = r < 4.5 or a not in page or b not in page; low += bad; print(('LOW   ' if r < 4.5 else 'PAGE  ' if bad else '      ') + f'{r:5.2f} {name}, {when}: {use}, {a} on {b}')
    low += n < 5
print(low, 'wrong'); sys.exit(low > 0)
