#!/usr/bin/env python3
"""Taylor's pictures: from the drawing of her (../taylor/taylor.svg, by Kirtus Justus' project tailorbird) to the shapes that lib/icon.txt paints,
one text for each step of a movement. A tool for whoever draws; the system uses only the texts it writes.
usage: taylor.py            needs shapely and svgpathtools"""
import math, os, re
from shapely.geometry import Polygon, LineString, Point
from shapely import affinity
from svgpathtools import parse_path
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = HERE + '/../taylor/'
W, H = 192, 144
DARK = '#0c2033'
def points(d, n=14):
    r = []
    for s in parse_path(d):
        k = 1 if type(s).__name__ == 'Line' else n
        for i in range(k): z = s.point(i / k); r.append((z.real, z.imag))
    z = parse_path(d)[-1].end; r.append((z.real, z.imag)); return r
# name, kind, shape, fill, stroke, width
PARTS = [
 ('branch', 'line', 'M84 121q46 1 104-14', None, DARK, 9.5), ('branch', 'line', 'M160 112q8-9 19-11', None, DARK, 7),
 ('branch', 'line', 'M84 121q46 1 104-14', None, '#8a5a3c', 5.5), ('branch', 'line', 'M160 112q8-9 19-11', None, '#8a5a3c', 3), ('branch', 'line', 'M92 119q30 0 56-5', None, '#a9744e', 1.5),
 ('branch', 'fill', 'M179 101q7-9 16-6-3 9-16 6z', '#7fae5c', DARK, 2),
 ('legs', 'line', 'M122 99l-4 17', None, '#e3a24b', 2.8), ('legs', 'line', 'M134 97l3 17', None, '#e3a24b', 2.8),
 ('tail', 'fill', 'M147 75q8-32 24-52 7 1 6 8-12 22-19 50z', '#5f8f4e', DARK, 2.5), ('tail', 'fill', 'M151 79q12-24 30-40 6 3 4 9-16 16-26 37z', '#7fae5c', DARK, 2.5),
 ('body', 'oval', (127, 82, 26, 19, -18), '#f1f4e4', DARK, 2.5), ('body', 'fill', 'M106 68q22-17 46 2-6 22-30 19-12-6-16-21z', '#7fae5c', DARK, 2.5),
 ('head', 'oval', (104, 58, 15.5, 15.5, 0), '#f1f4e4', DARK, 2.5), ('hat', 'fill', 'M89 54q0-17 15.500-17 15.500 0 15.500 15q-16-5-31 2z', '#f2c230', DARK, 2.5),
 ('hat', 'line', 'M104.500 37v15', None, '#c9981a', 2), ('hat', 'fill', 'M81 57.500q21-10 42-5.500l1 4.500q-21-4.500-41 5.500z', '#f2c230', DARK, 2.5),
 ('head', 'fill', 'M90 62q-12 3-21 12 11-4 22-6z', '#24384c', DARK, 2.5),
 ('arm', 'fill', 'M60 84l48 -6 1 6 -48 6z', '#e3a24b', DARK, 2.5), ('arm', 'fill', 'M44 70l18 -2 3 30 -18 2z', '#9fb4c8', DARK, 2.5), ('arm', 'fill', 'M100 76q8-4 14 4-6 8-14 4z', '#7fae5c', DARK, 2.5),
 ('eye', 'oval', (98, 59, 2.8, 2.8, 0), DARK, None, 0), ('eye', 'oval', (97.2, 58.2, .9, .9, 0), '#f2f7fc', None, 0)]
CLOSED = [('head', 'line', 'M95 59.500q3 1.800 6 0', None, DARK, 1.7)]
def shape(kind, s):
    if kind == 'oval': x, y, a, b, r = s; return affinity.rotate(affinity.scale(Point(x, y).buffer(1, 24), a, b), r, origin=(x, y))
    if kind == 'fill': return Polygon(points(s)).buffer(0)
    return LineString(points(s))
def moved(g, name, m):
    if name in ('eye', 'hat') and name not in m: name = 'head'
    if name in ('head', 'hat', 'eye') and 'all' in m: pass
    for how in m.get(name, []) + ([] if name in ('branch',) else m.get('all', [])):
        if how[0] == 'turn': g = affinity.rotate(g, how[1], origin=how[2])
        else: g = affinity.translate(g, *how[1:])
    return g
def text(g, colour):
    o = ''
    for p in (g.geoms if hasattr(g, 'geoms') else [g]):
        for ring in [p.exterior, *p.interiors]:
            c = list(ring.simplify(.12).coords)[:-1]; f = lambda x, y: f'{round(max(0, min(W, x)) / W * 1000)} {round(max(0, min(H, y)) / H * 1000)}'
            o += ' M ' + f(*c[0]) + ' L ' + ' '.join(f(*q) for q in c[1:]) + ' Z'
    return f'{colour}{o}\n'
def frame(m, closed=False, branch=True):
    o = ''
    parts = [p for p in PARTS if not (closed and p[0] == 'eye')] + (CLOSED if closed else [])
    for name, kind, s, fill, stroke, width in parts:
        if name == 'branch' and not branch: continue
        g = moved(shape(kind, s), name, m); g = affinity.translate(g, -26, 4)
        if kind == 'line': o += text(g.buffer(width / 2), stroke); continue
        if stroke: o += text(g.buffer(width / 2), stroke); o += text(g.buffer(-width / 2), fill)
        else: o += text(g, fill)
    return o
S = (107, 80); N = (112, 68); F = (128, 114); T = (150, 78)
swing = lambda a: [('turn', a, S)]
FRAMES = {
 # she sits and breathes, blinks and looks about
 'rest0': ({}, 0), 'rest1': ({'head': [('move', 0, .8)], 'arm': swing(1)}, 0), 'rest2': ({}, 1), 'rest3': ({'head': [('turn', -7, N)], 'tail': [('turn', 5, T)]}, 0),
 # she works: up, higher, down, struck
 'work0': ({'arm': swing(24), 'head': [('turn', 3, N)]}, 0), 'work1': ({'arm': swing(46), 'head': [('turn', 6, N)], 'tail': [('turn', -4, T)]}, 0), 'work2': ({'arm': swing(8), 'head': [('move', -1, 1)]}, 0), 'work3': ({'arm': swing(-12), 'head': [('move', -1.5, 2)], 'tail': [('turn', 6, T)]}, 1),
 # she waits for an answer: the hammer is down, and she looks up
 'wait0': ({'arm': swing(-38), 'head': [('turn', 13, N)]}, 0), 'wait1': ({'arm': swing(-38), 'head': [('turn', 16, N)], 'tail': [('turn', 7, T)]}, 0),
 # it is done: a hop
 'done0': ({'arm': swing(60), 'all': [('move', 0, 0)], 'tail': [('turn', -6, T)]}, 0), 'done1': ({'arm': swing(66), 'all': [('move', 0, -9)], 'tail': [('turn', 9, T)], 'head': [('turn', 7, N)]}, 1),
 # work was stopped: the hammer rests, and so does she
 'stop0': ({'arm': swing(-46), 'head': [('turn', -5, N), ('move', 0, 1.5)], 'tail': [('turn', 24, T)]}, 1)}
for name, (m, closed) in FRAMES.items():
    t = '# Taylor, ' + name + '. Made by assets/make/taylor.py\n' + frame(m, closed); open(OUT + name + '.icon', 'w').write(t)
keep = PARTS; PARTS = [p for p in PARTS if p[0] == 'branch']; open(OUT + 'away.icon', 'w').write('# Her branch while she is out. Made by assets/make/taylor.py\n' + frame({})); PARTS = keep
# Outside of her window she has no branch. Flying, her legs are drawn in, and a wing goes up and down
WING = {'up': 'M116 74 q2 -34 40 -58 q12 14 6 30 q-8 24 -22 34 z', 'mid': 'M114 72 q26 -20 58 -14 q4 14 -12 22 q-20 8 -40 4 z', 'down': 'M114 74 q0 30 34 50 q14 -10 12 -28 q-4 -18 -20 -26 z'}
FLY = {'all': [('turn', 7, (127, 82)), ('move', 0, -6)], 'tail': [('turn', 38, T)], 'arm': swing(-28), 'head': [('turn', 4, N)]}
def out(m, closed=False, wing=None, legs=True):
    global PARTS
    keep = PARTS
    if not legs: PARTS = [p for p in PARTS if p[0] != 'legs']
    if wing: PARTS = PARTS + [('wing', 'fill', WING[wing], '#5f8f4e', DARK, 2.5)]
    o = frame(m, closed, False); PARTS = keep; return o
lift = lambda m, y: m | {'all': m.get('all', []) + [('move', 0, y)]}
OUT_ = {'fly0': out(lift(FLY, 3), 0, 'up', 0), 'fly1': out(FLY, 0, 'mid', 0), 'fly2': out(lift(FLY, -3), 0, 'down', 0), 'fly3': out(FLY, 0, 'mid', 0)}
for a in 'rest0 rest1 rest2 rest3 work0 work1 work2 work3 wait0 wait1 done0 done1 stop0'.split(): OUT_['sit_' + a] = out(*FRAMES[a])
OUT_['sleep0'] = out({'head': [('turn', -14, N), ('move', 3, 7)], 'arm': swing(-60), 'tail': [('turn', 30, T)]}, 1)
OUT_['point0'] = out({'arm': swing(14), 'head': [('turn', -4, N)], 'tail': [('turn', -8, T)]}); OUT_['point1'] = out({'arm': swing(4), 'head': [('turn', -8, N)]})
with open(OUT + 'out.icons', 'w') as f:
    f.write('# Taylor outside of her window, one picture behind the other. Made by assets/make/taylor.py\n')
    for name, t in OUT_.items(): f.write('= ' + name + '\n' + t)
# her head alone, for small places
def head(q=1.0, ox=0, oy=0):
    o = ''
    for name, kind, s, fill, stroke, width in PARTS:
        if name not in ('head', 'hat', 'eye'): continue
        g = shape(kind, s); f = lambda g: affinity.translate(affinity.scale(affinity.translate(g, -66, -34.5), 3.0 * q, 2.95 * q, origin=(0, 0)), ox, oy)
        g = affinity.translate(g, 0, 0); a = g.buffer(width / 2) if stroke or kind == 'line' else g
        if kind == 'line': o += text(f(a), stroke); continue
        if stroke: o += text(f(a), stroke); o += text(f(g.buffer(-width / 2)), fill)
        else: o += text(f(g), fill)
    return o
open(HERE + '/../icons/taylor.icon', 'w').write("# Taylor's head. Made by assets/make/taylor.py\n" + head())
TILE = '#%s M 272 %d L 728 %d C 842 %d 934 158 934 272 L 934 728 C 934 842 842 934 728 934 L 272 934 C 158 934 66 842 66 728 L 66 272 C 66 158 158 %d 272 %d Z\n'
open(HERE + '/../icons/tailorbird.icon', 'w').write("# Taylor's head on a tile. Made by assets/make/taylor.py\n" + '#0c2033 M 270 30 L 730 30 C 862 30 970 138 970 270 L 970 730 C 970 862 862 970 730 970 L 270 970 C 138 970 30 862 30 730 L 30 270 C 30 138 138 30 270 30 Z\n' + TILE % ('18364f', 66, 66, 66, 66, 66) + head(.70, 27, 25))
print(sum(os.path.getsize(OUT + f) for f in os.listdir(OUT) if f.endswith('.icon')), 'bytes in', len(FRAMES), 'pictures')
