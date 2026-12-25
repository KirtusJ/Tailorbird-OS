#!/usr/bin/env python3
"""The icons of the list of programs, as lib/icon.txt reads them: one tile, one light, one line, one corner for all.
Every tile is a plate of the family: an edge of ice, a dark line, a lip of light above and on the left, one of shade below and on the right. What lies
on it throws its shadow down and to the right. Shapes that need a line around them or are cut off at the tile become outlines of many short lines.
usage: icons.py FOLDER        needs shapely"""
import math, os, re, sys
from shapely.geometry import LineString, Point, Polygon
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
from shapely import affinity
from flat import bezier, feather, turned
LINE, ICE, WHITE, PALE = '#14283c', '#b9e2e4', '#fbfcf8', '#cfdedf'
def mix(a, b, t): p, q = [[int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in (a, b)]; return '#%02x%02x%02x' % tuple(round(u + (v - u) * t) for u, v in zip(p, q))
def lit(c, t=.22): return mix(c, '#ffffff', t)
def deep(c, t=.30): return mix(c, '#0a1a2c', t)
def rounded(x0, y0, x1, y1, r, back=False):
    k = r * .45; p = [('M', (x0 + r, y0)), ('L', (x1 - r, y0)), ('C', (x1 - k, y0), (x1, y0 + k), (x1, y0 + r)), ('L', (x1, y1 - r)), ('C', (x1, y1 - k), (x1 - k, y1), (x1 - r, y1)), ('L', (x0 + r, y1)), ('C', (x0 + k, y1), (x0, y1 - k), (x0, y1 - r)), ('L', (x0, y0 + r)), ('C', (x0, y0 + k), (x0 + k, y0), (x0 + r, y0))]
    if back: # the same way round, but backwards: together with the one outside it leaves a hole
        ends = [q[-1] for q in p]; o = [('M', ends[-1])]
        for i in range(len(p) - 1, 0, -1): o.append(('L', ends[i - 1]) if p[i][0] == 'L' else ('C', p[i][2], p[i][1], ends[i - 1]))
        p = o
    return ' '.join(k_ + ' ' + ' '.join(f'{round(x)} {round(y)}' for x, y in q) for k_, *q in p) + ' Z'
def area(d):
    """a path as an area"""
    if not isinstance(d, str): return d
    t = re.findall(r'[MLCZ]|-?\d*\.?\d+', d); i = 0; out = []; p = []
    while i < len(t):
        k = t[i]; i += 1
        if k == 'Z': out.append(Polygon(p).buffer(0)); p = []; continue
        while i < len(t) and not t[i].isalpha():
            n = 6 if k == 'C' else 2; q = [float(v) for v in t[i:i + n]]; i += n; q = list(zip(q[::2], q[1::2]))
            p += [bezier([p[-1], *q], j / 14) for j in range(1, 15)] if k == 'C' else q
    if len(p) > 2: out.append(Polygon(p).buffer(0))
    a = out[0]
    for b in out[1:]: a = a.difference(b) if a.contains(b) else a.union(b)
    return a
def path(a):
    """an area as a path. Holes run the other way round"""
    a = a.simplify(.9); o = []
    for g in (a.geoms if hasattr(a, 'geoms') else [a]):
        if g.geom_type != 'Polygon' or g.area < 12: continue
        g = orient(g, -1)
        for r in (g.exterior, *g.interiors): c = [f'{min(max(round(x), 0), 1000)} {min(max(round(y), 0), 1000)}' for x, y in list(r.coords)[:-1]]; o.append('M ' + c[0] + ' L ' + ' '.join(c[1:]) + ' Z')
    return ' '.join(o)
def disc(x, y, r): return Point(x, y).buffer(r, 24)
def stroke(p, w, cap='round'): return LineString(p).buffer(w / 2, 12, cap_style=cap, join_style='round')
def curve(*p, m=18): return [bezier(p, j / m) for j in range(m + 1)]
INSIDE = area(rounded(76, 76, 924, 924, 204))
class Icon:
    def __init__(self, about, ground): self.about, self.ground, self.out = about, ground, []
    def put(self, d, c, cut=True):
        a = area(d); whole = isinstance(d, str) and (not cut or INSIDE.contains(a)); a = a if whole or not cut else a.intersection(INSIDE)
        if a.is_empty: return
        self.out.append(f'{c} ' + (' '.join(str(round(float(v))) if v[0] in '-.0123456789' else v for v in d.split()) if whole else path(a)))
    def high(self, d, by=20, c=None): """the shadow of what lies above the plate""" ; self.put(affinity.translate(area(d), by * .75, by), c or deep(self.ground, .34))
    def lined(self, d, c, w=17, line=LINE): self.put(area(d).buffer(w, 12), line); self.put(d, c)
    def save(self, name):
        g = self.ground; tile = [f'{lit(g, .34)} ' + rounded(70, 70, 930, 930, 208), f'{deep(g, .34)} ' + rounded(98, 100, 930, 930, 190), f'{g} ' + rounded(98, 100, 904, 902, 184)]
        frame = [f'{LINE} ' + rounded(42, 42, 958, 958, 232) + ' ' + rounded(76, 76, 924, 924, 204, True), f'{ICE} ' + rounded(20, 20, 980, 980, 250) + ' ' + rounded(42, 42, 958, 958, 232, True)]
        open(name, 'w').write(f'# {self.about}\n# Each line: a colour and a shape in a square of 1000 units, M L C Z as in SVG, O x y radius. Written by brand/make/icons.py\n' + '\n'.join(tile + self.out + frame) + '\n')
A = {}
def icon(name, about, ground): A[name] = Icon(about, ground); return A[name]

# ---- the three birds. Their outlines are those of the emblems, larger and with less in them
def placed(d, s, x, y): return turned(d, 0, 0, 0, s, x, y)
i = icon('mockingbird', 'Mockingbird: Scout with her beret. brand/mockingbird', '#a9d8dc'); p = lambda d: placed(d, 1.56, -628, 84)
BODY = 'M 806 262 C 798 192 748 150 684 150 C 610 150 556 210 548 290 C 542 360 512 410 476 464 C 440 520 440 560 440 620 L 900 620 C 862 560 850 480 828 424 C 812 384 798 356 802 318 Z'
i.high(area(p(BODY)), 26); i.lined(area(p(BODY)), '#f7f3e8'); i.put(p('M 830 424 C 850 480 862 560 900 620 L 820 620 C 812 560 800 470 790 400 Z'), '#dccfb6')
i.put(p('M 802 306 C 764 312 742 346 700 372 C 640 412 600 452 560 520 L 520 620 L 400 620 L 470 440 L 540 300 L 560 180 L 700 140 L 808 230 Z'), '#aab2ba'); i.put(p('M 556 262 C 548 360 512 410 476 464 C 440 520 440 560 440 620 L 480 620 C 486 540 540 470 566 400 C 580 350 574 300 580 262 Z'), '#cdd4d9')
i.put(area(p(BODY)).buffer(17).difference(area(p(BODY))), LINE)
b = area(p('M 800 254 C 850 244 918 260 962 312 C 906 306 852 306 800 322 Z')); i.lined(b, '#434b58', 19); i.put(p('M 804 262 C 850 254 904 268 938 296 C 900 284 850 280 804 286 Z'), '#7b8592')
e = p('M 842 176 C 836 112 760 74 680 82 C 590 92 500 158 484 230 C 474 278 506 304 554 292 C 606 278 642 246 704 234 C 770 222 846 232 842 176 Z'); st = p('M 590 124 C 584 98 578 84 568 70 C 576 54 598 52 608 64 C 616 80 620 98 624 114 Z')
i.put(area(p('M 540 300 C 606 288 650 262 704 248 C 750 238 790 238 822 236 L 822 262 C 760 256 700 272 640 300 C 600 318 560 320 530 324 Z')).intersection(area(p(BODY))), '#7d8792'); i.lined(area(st), '#3a404c', 16); i.lined(e, '#2b303b', 17)
i.put(p('M 834 160 C 816 112 750 84 682 92 C 600 102 520 160 498 226 C 540 172 610 138 690 134 C 750 132 804 144 834 160 Z'), '#565d6b')
i.put(disc(*[float(v) for v in p('M 742 288').split()[1:]], 64), LINE); i.put(disc(*[float(v) for v in p('M 742 288').split()[1:]], 48), '#f2c14e'); i.put(disc(*[float(v) for v in p('M 747 288').split()[1:]], 33), '#0b1524'); i.put(disc(*[float(v) for v in p('M 756 278').split()[1:]], 12), '#ffffff')
s = [tuple(float(v) for v in q) for q in (re.findall(r'-?[\d.]+', p(f'M {x} {y}')) for x, y in curve((470, 470), (560, 400), (690, 400), (760, 640)))]; i.put(stroke(s, 104), LINE); i.put(stroke(s, 70), '#b86f35'); i.put(stroke([(x - 8, y - 12) for x, y in s], 18), '#d9955a')

i = icon('surfbird', 'Surfbird: Kai with his glasses, on a wave. brand/surfbird', '#1f8a92'); p = lambda d: placed(d, 2.12, -914, -130)
HEAD = 'M 538 292 C 530 206 588 150 662 150 C 738 150 788 204 788 280 C 788 352 736 402 662 400 C 592 398 544 356 538 292 Z'; BODY = 'M 560 360 C 540 420 520 470 500 540 L 800 540 C 790 470 770 400 740 360 Z'
i.high(area(p(HEAD)).union(area(p(BODY))), 26); i.lined(area(p(HEAD)).union(area(p(BODY))), '#f3e9da');
i.put(p('M 538 292 C 530 206 588 150 662 150 C 738 150 788 204 788 280 L 790 300 L 540 320 Z'), '#a78a76'); i.put(p('M 548 262 C 556 200 604 162 662 160 C 718 160 762 190 778 236 C 740 196 700 182 660 184 C 612 186 570 214 548 262 Z'), '#c9b09c')
b = p('M 688 336 C 692 306 738 296 760 322 C 792 350 808 384 808 430 C 772 424 726 400 702 372 C 692 360 686 350 688 336 Z'); i.lined(b, '#f4ab2c', 16); i.put(area(b).intersection(area(p('M 776 300 L 742 392 L 820 460 L 840 380 Z'))), '#33302f')
f = area(p('M 590 222 L 818 238 C 826 239 830 244 830 252 L 828 322 C 828 330 824 334 816 334 L 762 332 C 752 332 748 326 744 318 C 736 304 716 302 708 316 C 702 326 698 332 688 332 L 592 326 C 584 325 580 320 580 312 L 580 232 C 580 226 584 222 590 222 Z')); t = area(p('M 590 226 L 538 210 L 530 250 L 590 268 Z')); i.lined(t, '#d5dedd', 16); i.lined(f, '#ffffff', 16)
i.put(p('M 598 240 L 694 246 L 692 314 L 598 308 Z'), LINE); i.put(p('M 604 247 L 687 252 L 685 307 L 604 302 Z'), '#24a7dd'); i.put(p('M 736 249 L 816 254 L 814 318 L 752 315 C 750 304 744 294 736 290 Z'), LINE); i.put(p('M 743 256 L 809 260 L 807 311 L 758 308 C 756 298 750 290 743 286 Z'), '#e8323c')
i.put(p('M 610 252 L 634 254 L 620 298 L 609 297 Z'), '#7fd3f0')
for x, y, r in ((655, 279, 34), (786, 285, 28)): q = [float(v) for v in p(f'M {x} {y}').split()[1:]]; i.put(disc(*q, r), '#0b1524'); i.put(disc(q[0] + r * .3, q[1] - r * .34, r * .32), '#ffffff')
w = area('M 40 800 C 130 700 240 690 330 760 C 420 830 500 830 590 770 C 690 700 800 700 960 800 L 960 960 L 40 960 Z'); i.put(w.buffer(17), LINE); i.put(w, '#eaf6fb'); i.put(affinity.translate(w, 0, 40), '#2f6ede'); i.put(affinity.translate(w, 0, 100), '#1c4bb0')

i = icon('macaw', 'Macaw: Rodrick, and the three colours of his wing. brand/macaw', '#f1e7d0'); p = lambda d: placed(d, 1.5, -556, 58)
BODY = 'M 790 172 C 764 112 706 82 640 84 C 540 88 466 160 460 266 C 456 356 434 418 396 480 C 380 510 366 560 360 620 L 780 620 C 796 560 802 520 800 474 C 802 432 798 398 784 366 Z'
i.high(area(p(BODY)), 26); i.lined(p(BODY), '#e13a37'); i.put(area(p('M 640 84 C 540 88 466 160 460 266 C 456 356 434 418 396 480 L 430 480 C 480 420 486 340 494 270 C 504 180 560 120 660 104 C 720 100 760 120 786 166 C 760 110 706 82 640 84 Z')).intersection(area(p(BODY))), '#f86c5c'); i.put(p('M 800 474 C 800 530 790 570 780 620 L 640 620 C 720 560 760 500 772 400 Z'), '#a5142a')
W = [('#2f7fe0', '#1a4fae', 0), ('#f5b521', '#c97a0c', -76), ('#e13a37', '#9d1328', -146)]
i.put(area('M 60 640 C 200 520 420 560 520 700 C 560 770 560 860 540 960 L 40 960 Z').buffer(17), LINE)
for c, d, dy in W:
    for k in range(4, -1, -1):
        a = math.radians(152 - k * 21); r = 440 + dy * 1.9; r0 = 60; f_ = feather((470 + math.cos(a) * r0, 560 + math.sin(a) * r0), (470 + math.cos(a) * r, 560 + math.sin(a) * r), 122 + dy * .2, 0, tip=.7); i.put(area(f_).buffer(9), d); i.put(f_, c)
i.put(disc(452, 590, 66), '#e13a37')
fa = p('M 634 192 C 684 154 746 150 782 172 C 774 240 768 296 774 340 C 756 376 742 410 736 446 C 684 432 634 392 614 334 C 600 284 602 226 634 192 Z'); i.lined(fa, '#fff6ea', 14)
for a, b, c in (((632, 336), (680, 376), (752, 352)), ((652, 372), (696, 404), (744, 386))): i.put(stroke([tuple(float(v) for v in p(f'M {x} {y}').split()[1:]) for x, y in curve(a, b, c)], 17), '#d93a3c')
lo = area(p('M 764 338 C 802 358 842 380 856 414 C 860 454 836 486 796 486 C 754 482 730 444 734 404 C 738 376 748 352 764 338 Z')); up = area(p('M 774 172 C 852 148 934 204 948 300 C 958 380 938 450 888 512 C 884 446 862 408 826 388 C 788 368 768 334 766 290 C 764 246 764 204 774 172 Z'))
i.lined(lo, '#3b4452', 17); i.lined(up, '#f8ecd0', 17); i.put(up.intersection(area(p('M 940 330 C 940 420 916 470 880 530 L 860 420 C 900 420 926 380 940 330 Z'))), '#c9a878'); i.put(p('M 790 190 C 850 176 906 214 926 272 C 890 226 840 206 786 214 Z'), '#ffffff')
q = [float(v) for v in p('M 702 258').split()[1:]]; i.put(disc(*q, 66), LINE); i.put(disc(*q, 51), '#ffd95e'); i.put(disc(q[0] + 9, q[1], 30), '#0b1524'); i.put(disc(q[0] + 19, q[1] - 11, 11), '#ffffff')

# ---- things
i = icon('terminal', 'Terminal: where commands are typed', '#24404f'); a = stroke([(250, 330), (430, 500), (250, 670)], 84); b = stroke([(510, 680), (740, 680)], 84)
i.high(a); i.high(b); i.put(a, '#8fdbe0'); i.put(b, WHITE); i.put(affinity.translate(stroke([(250, 330), (430, 500)], 26), -2, -16), '#c9f1f2')
i = icon('files_', 'Files', '#dc9a35'); a = area('M 190 312 C 190 270 214 246 256 246 L 404 246 C 424 246 440 254 452 270 L 490 320 L 744 320 C 786 320 810 344 810 386 L 810 690 C 810 732 786 756 744 756 L 256 756 C 214 756 190 732 190 690 Z'); i.high(a); i.put(a, '#8a5415'); i.put(rounded(240, 296, 760, 560, 30), WHITE); i.put(rounded(240, 330, 760, 560, 30), PALE)
i.put(rounded(190, 404, 810, 756, 66), '#ffe0a0'); i.put(area(rounded(190, 404, 810, 756, 66)).difference(area(rounded(190, 384, 810, 734, 66))), '#c98a35')
i = icon('pictures', 'Pictures', '#5f9256'); a = rounded(170, 220, 830, 780, 66); i.high(area(a)); i.put(a, WHITE); v = area(rounded(218, 268, 782, 732, 34)); i.put(v, '#a5d8e0'); i.put(disc(652, 392, 62), '#f5c04a')
i.put(area('M 218 740 L 420 430 L 640 740 Z').buffer(8).intersection(v), '#41606e'); i.put(area('M 420 430 L 352 534 L 398 512 L 426 552 L 456 508 L 490 530 Z').buffer(6), WHITE); i.put(area('M 470 740 L 640 540 L 800 740 Z').buffer(8).intersection(v), '#2d4654')
i = icon('drawing', 'Drawing: a pen and its line', '#f1e7d0'); a = stroke(curve((190, 700), (300, 440), (420, 900), (560, 690)) + curve((560, 690), (640, 570), (720, 700), (800, 740)), 62); i.high(a, 18); i.put(a, '#1c7288')
T = lambda q: affinity.translate(affinity.rotate(q, 42, origin=(0, 0)), 520, 560)
pen = T(area(rounded(-62, -470, 62, -110, 30))); tip = T(area('M -62 -124 L 62 -124 L 14 -14 C 8 0 -8 0 -14 -14 Z')); al = unary_union([pen, tip]); i.high(al, 24); i.lined(al, '#e2694f'); i.put(T(area('M -62 -440 C -62 -462 -54 -470 -32 -470 L -20 -470 L -20 -124 L -62 -124 Z')), '#f59a80'); i.put(T(area('M 24 -470 L 62 -440 L 62 -124 L 24 -124 Z')), '#b8452f'); i.put(tip, '#f3d6a6'); i.put(T(area('M -26 -50 L 26 -50 L 14 -14 C 8 0 -8 0 -14 -14 Z')), LINE); i.put(T(area('M -62 -412 L 62 -412 L 62 -366 L -62 -366 Z')), '#f7efe0')
i = icon('calculator', 'Calculator', '#4a3a3e'); a = rounded(222, 190, 778, 350, 44); i.high(area(a), 14); i.put(a, '#d6ead9'); i.put(area(a).difference(affinity.translate(area(a), 0, 18)), '#a9c7b0'); i.put(stroke([(690, 240), (690, 300)], 26), '#2b4a3a'); i.put(stroke([(630, 240), (630, 300)], 26), '#2b4a3a')
for r in range(3):
    for c in range(3): a = rounded(222 + c * 196, 414 + r * 142, 386 + c * 196, 524 + r * 142, 38); k = '#f08a5a' if c == 2 else '#ece6da'; i.high(area(a), 14); i.put(a, k); i.put(area(a).difference(affinity.translate(area(a), 0, -14)), deep(k, .2))
i = icon('clock', 'Clock', '#d15f48'); a = disc(500, 500, 312); i.high(a, 26); i.put(a, WHITE); i.put(a.difference(affinity.translate(a, -16, -20)), PALE)
for k in range(12): g = math.radians(k * 30); i.put(stroke([(500 + math.sin(g) * 262, 500 - math.cos(g) * 262), (500 + math.sin(g) * (262 - (36 if k % 3 == 0 else 14)), 500 - math.cos(g) * (262 - (36 if k % 3 == 0 else 14)))], 24 if k % 3 == 0 else 16), LINE if k % 3 == 0 else '#8aa3ab')
i.put(stroke([(500, 500), (500, 300)], 46), LINE); i.put(stroke([(500, 500), (640, 580)], 46), LINE); i.put(disc(500, 500, 44), '#d15f48')
i = icon('ice', 'Thin Ice: a game with a penguin', '#17506f'); a = area('M 150 650 L 318 536 L 470 590 L 640 500 L 850 640 L 738 780 L 290 800 Z').buffer(10); i.high(a, 26); i.put(a, '#8ccbd2'); i.put(area('M 150 650 L 318 536 L 470 590 L 640 500 L 850 640 L 640 668 L 470 700 Z').buffer(10), WHITE); i.put(area('M 470 700 L 640 668 L 850 640 L 738 780 L 560 788 Z').buffer(6), '#6db4bf')
b = area('M 402 584 C 372 440 412 250 520 236 C 630 236 650 420 606 610 C 550 640 460 630 402 584 Z'); i.lined(b, '#22384f', 14); i.put('M 446 590 C 420 480 440 380 500 366 C 566 372 590 470 572 600 C 530 620 480 616 446 590 Z', WHITE); i.put('M 446 590 C 440 560 436 530 436 500 C 460 560 520 590 574 580 L 572 600 C 530 620 480 616 446 590 Z', PALE); i.put(area('M 580 286 L 682 316 L 586 340 Z').buffer(8), '#f0a43a'); i.put(disc(548, 300, 15), WHITE)
i = icon('monitor', 'Task Manager: what runs, and what it uses', '#1c7288'); st = area('M 440 690 L 560 690 L 580 770 L 420 770 Z').union(area(rounded(350, 748, 650, 800, 26))); a = rounded(166, 210, 834, 696, 66); i.high(area(a).union(st)); i.put(st, PALE); i.put(a, WHITE); v = rounded(212, 256, 788, 650, 34); i.put(v, '#12303c'); i.put(stroke([(250, 480), (360, 480), (430, 350), (510, 570), (580, 430), (624, 480), (750, 480)], 38), '#7fe0a4')
i = icon('settings', 'Settings', '#66808b'); g = disc(500, 500, 226)
for k in range(8): q = math.radians(k * 45); u, n_ = (math.sin(q), -math.cos(q)), (math.cos(q), math.sin(q)); g = g.union(Polygon([(500 + u[0] * r + n_[0] * w, 500 + u[1] * r + n_[1] * w) for r, w in ((180, -74), (318, -50), (318, 50), (180, 74))]).buffer(14))
g = g.difference(disc(500, 500, 96)); i.high(g, 26); i.put(g, WHITE); i.put(g.difference(affinity.translate(g, -14, -18)), PALE); i.put(disc(500, 500, 156).difference(disc(500, 500, 136)), '#b9cbcf')
i = icon('guide', 'Guide: how to use this system', '#1c7288'); a = area('M 500 286 C 420 224 300 214 176 240 L 176 742 C 300 716 420 724 500 788 C 580 724 700 716 824 742 L 824 240 C 700 214 580 224 500 286 Z'); i.high(a); i.put(a, WHITE); i.put('M 500 286 C 480 270 456 258 430 248 L 430 748 C 456 756 480 772 500 788 C 520 772 544 756 570 748 L 570 248 C 544 258 520 270 500 286 Z', '#dfeaea'); i.put(area('M 488 280 L 512 280 L 512 786 L 488 786 Z'), '#8fb0b8')
for y in (360, 460, 560): i.put(stroke([(246, y - 12), (390, y + 4)], 32), '#7f9aa4'); i.put(stroke([(610, y + 4), (754, y - 12)], 32), '#7f9aa4')
i = icon('gallery', 'Models: a miner\'s lamp', '#2c4e6b'); h = stroke(curve((400, 268), (400, 120), (600, 120), (600, 268)), 40); al = unary_union([h, area('M 392 236 L 608 236 L 690 346 L 310 346 Z').buffer(10), area(rounded(330, 330, 670, 700, 20)), area(rounded(282, 690, 718, 856, 40))]); i.high(al); i.put(h, '#d9a441'); i.put(area(rounded(330, 330, 670, 700, 20)), '#fff0c4'); i.put('M 500 392 C 576 470 604 520 604 572 C 604 632 560 672 500 672 C 440 672 396 632 396 572 C 396 520 424 470 500 392 Z', '#f7c74e'); i.put('M 500 496 C 540 540 556 566 556 598 C 556 632 532 654 500 654 C 468 654 444 632 444 598 C 444 566 460 540 500 496 Z', '#e0662c')
for x in (330, 642): i.put(area(f'M {x} 330 L {x + 28} 330 L {x + 28} 700 L {x} 700 Z'), '#9a7026')
i.put(area('M 392 236 L 608 236 L 690 346 L 310 346 Z').buffer(10), '#d9a441'); i.put(area('M 392 236 L 470 236 L 440 346 L 310 346 Z').buffer(6), '#f0c56c'); i.put(rounded(282, 690, 718, 856, 40), '#d9a441'); i.put(area(rounded(282, 690, 718, 856, 40)).difference(area(rounded(282, 670, 718, 826, 40))), '#9a7026'); i.put(area(rounded(300, 716, 700, 740, 12)), '#f0c56c')
i = icon('program', 'A program that has no picture of its own', '#7f929b'); a = stroke([(388, 320), (232, 500), (388, 680)], 78); b = stroke([(612, 320), (768, 500), (612, 680)], 78); d = stroke([(548, 300), (452, 700)], 60)
for q in (a, b, d): i.high(q); 
i.put(a, WHITE); i.put(b, WHITE); i.put(d, '#cfe9ec')
i = icon('chat', 'A conversation', '#dd5f7a'); a = area(rounded(186, 236, 814, 664, 130)).union(area('M 330 600 L 330 806 L 540 640 Z').buffer(8)); i.high(a); i.put(a, WHITE); i.put(a.difference(affinity.translate(a, 0, -20)), '#f3cfd6')
for x in (356, 500, 644): i.put(disc(x, 450, 46), '#dd5f7a')
# ---- the marks for title bars and tabs: one colour, made to be read at 16 points, where one point is 62 units
MARKS = {}
u_ = lambda *k: unary_union([area(q) for q in k])
hat = area('M 60 420 C 70 250 230 130 430 110 C 640 90 780 190 780 330 C 780 420 700 410 600 420 C 430 440 330 500 200 500 C 110 500 56 480 60 420 Z').union(area('M 250 190 C 250 130 230 100 210 70 L 290 40 C 330 80 350 120 360 170 Z')); head = area('M 170 540 C 330 550 440 500 590 480 C 660 470 700 470 740 460 C 850 460 930 500 985 590 C 910 580 830 580 750 590 C 760 680 800 740 810 830 C 820 900 800 940 790 970 L 90 970 C 90 800 150 720 170 540 Z')
MARKS['mockingbird'] = hat.union(head.difference(disc(600, 580, 52)))
bird = area('M 460 50 C 240 50 100 200 100 400 C 100 600 130 760 60 970 L 700 970 C 680 900 670 860 690 800 C 770 830 860 850 960 850 C 930 760 860 680 780 640 L 780 300 C 740 140 620 50 460 50 Z')
MARKS['surfbird'] = bird.difference(area('M 350 300 L 990 300 L 990 660 L 350 660 Z')).difference(area('M 190 372 L 360 372 L 360 440 L 190 440 Z')).union(u_('M 420 370 L 640 370 L 640 590 L 420 590 Z', 'M 730 370 L 940 370 L 940 590 L 800 590 C 790 560 765 535 730 520 Z'))
skull = area('M 560 60 C 280 60 110 240 110 500 C 110 700 80 850 40 970 L 640 970 C 680 900 700 840 690 780 C 560 760 440 640 420 480 C 400 340 440 220 560 160 Z'); face = area('M 560 60 C 440 200 420 340 480 520 C 520 640 600 710 690 720 L 690 60 Z'); beak = area('M 660 130 C 860 110 985 260 985 480 C 985 620 940 740 860 840 C 850 720 800 650 720 620 C 640 580 610 500 610 400 C 610 280 620 200 660 130 Z')
MARKS['macaw'] = u_('M 600 60 C 300 40 110 230 110 500 C 110 700 80 850 40 970 L 660 970 C 700 900 716 850 712 790 C 600 760 520 640 510 460 C 505 320 540 200 640 72 Z').difference(disc(400, 330, 62)).union(beak)
i = icon('shop', 'The shop: where programs are found and installed. In its window stand programs', '#7a5a86')
wall = area(rounded(214, 380, 786, 812, 34)); aw = area('M 262 196 L 738 196 L 846 400 L 154 400 Z').buffer(8); ends_ = [154 + 692 * k / 5 for k in range(6)]; caps = [disc((a + b) / 2, 404, (b - a) / 2) for a, b in zip(ends_, ends_[1:])]; al = unary_union([aw, *caps]); i.high(wall.union(al)); i.put(wall, WHITE)
i.put(rounded(262, 500, 738, 724, 26), '#24364a'); i.put(rounded(262, 690, 738, 724, 12), '#c98a35')
for x, k in ((342, '#e2694f'), (500, '#2fa6a8'), (658, '#f5c04a')): i.put(rounded(x - 58, 574, x + 58, 690, 28), k); i.put(rounded(x - 40, 588, x + 40, 604, 8), lit(k, .4))
i.high(al.intersection(area('M 100 380 L 900 380 L 900 520 L 100 520 Z')), 22, '#8f9fa9')
top_ = [262 + 476 * k / 5 for k in range(6)]
for k in range(5): c_ = '#e2694f' if k % 2 == 0 else '#fff6e6'; i.put(area(f'M {top_[k]} 188 L {top_[k + 1]} 188 L {ends_[k + 1]} 404 L {ends_[k]} 404 Z').buffer(1).union(caps[k]), c_); i.put(caps[k].difference(affinity.translate(caps[k], 0, -18)), deep(c_, .2))
i.put(area('M 262 188 L 738 188 L 752 218 L 248 218 Z').buffer(4), '#b8452f')

# ---- small ones for lists of places, without a tile: read at 16 to 24 points, on light and on dark
class Small(Icon):
    def save(self, name): open(name, 'w').write(f'# {self.about}\n# Each line: a colour and a shape in a square of 1000 units, M L C Z as in SVG, O x y radius. Written by brand/make/icons.py\n' + '\n'.join(self.out) + '\n')
    def body(self, *k): a = unary_union([area(q) for q in k]); self.put(a.buffer(74, 12), ICE, False); self.put(a.buffer(48, 12), LINE, False)
def small_(name, about): A[name] = Small(about, '#ffffff'); return A[name]
i = small_('usb', 'A USB stick'); plug = area(rounded(330, 84, 670, 360, 34)); b = area(rounded(250, 330, 750, 916, 96)); i.body(plug, b); i.put(plug, '#cfdade', False); i.put(area('M 560 84 L 670 84 L 670 360 L 560 360 Z').intersection(plug), '#a9bac1', False)
for x in (424, 576): i.put(rounded(x - 34, 164, x + 34, 262, 10), LINE, False)
i.put(b, '#2f8ab0', False); i.put(area(rounded(250, 330, 330, 916, 40)).intersection(b), '#6cbbd8', False); i.put(b.difference(affinity.translate(b, -50, -46)), '#1d6283', False); i.put(disc(500, 770, 62), '#eaf6fb', False)
i = small_('disk', 'The disk inside of the computer'); t_ = area('M 262 236 L 738 236 L 904 560 L 96 560 Z').buffer(14); f = area(rounded(84, 520, 916, 800, 62)); i.body(t_, f); i.put(t_, '#e3eaec', False); i.put(area('M 262 236 L 738 236 L 756 272 L 244 272 Z').buffer(12), WHITE, False); i.put(f, '#8ba0aa', False); i.put(f.difference(affinity.translate(f, 0, -40)), '#667d88', False); i.put(rounded(170, 622, 520, 690, 30), '#4b606b', False); i.put(disc(790, 656, 54), '#57d18a', False)
i = small_('trash', 'The place for files that were deleted'); b = area('M 206 330 L 794 330 L 736 868 C 732 902 712 920 678 920 L 322 920 C 288 920 268 902 264 868 Z'); l = area(rounded(120, 200, 880, 330, 50)); h = stroke([(390, 200), (390, 110), (610, 110), (610, 200)], 70); i.body(b, l, h); i.put(h, '#a9bac1', False); i.put(b, '#c3d1d6', False); i.put(area('M 640 330 L 794 330 L 736 868 C 732 902 712 920 678 920 L 600 920 Z'), '#94a8b1', False); i.put(area('M 206 330 L 794 330 L 788 384 L 212 384 Z'), '#7f949e', False); i.put(l, '#e3eaec', False); i.put(area(rounded(120, 276, 880, 330, 40)).intersection(l), '#a9bac1', False)
for x, d_ in ((378, 16), (500, 0), (622, -16)): i.put(stroke([(x, 470), (x + d_, 800)], 56), '#566c77', False)
i = icon('tile', 'The empty tile, for what brings a picture of its own', '#1f4761')
if __name__ == '__main__':
    F = sys.argv[1]
    for k, v in A.items(): v.save(f'{F}/{k}.icon')
    for new, old in (('mockingbird', 'text'), ('surfbird', 'web')): open(f'{F}/{old}.icon', 'w').write(open(f'{F}/{new}.icon').read())
    for k, a in MARKS.items():
        d = path(a); D = f'../{k}'; os.makedirs(D + '/system', exist_ok=True)
        for n, c in (('mark', LINE), ('mark-night', WHITE)): open(f'{D}/system/{n}.icon', 'w').write(f'# {k.capitalize()} in one colour, for title bars and tabs. Written by brand/make/icons.py\n{c} {d}\n')
        open(D + '/mark.svg', 'w').write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 1000" role="img" aria-label="{k.capitalize()}"><path fill="{LINE}" d="{d}"/></svg>\n')
    print(len(A) + 2, 'icons, the largest', max(os.path.getsize(f'{F}/{k}.icon') for k in A), 'bytes')
