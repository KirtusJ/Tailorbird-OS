#!/usr/bin/env python3
"""Rodrick, a scarlet macaw, Ara macao. Writes the flat rodrick.svg."""
import sys
from flat import *
P = {
 'red': ('#fb5a4b', '#b5132b', (620, 90, 560, 780)), 'scarlet': ('#f8523f', '#b3152b', (560, 370, 440, 690)), 'deep': ('#d42a34', '#84101f', (760, 420, 560, 800)), 'ruff': ('#f24a42', '#b2142b', (520, 120, 380, 620)),
 'chest': ('#e8413c', '#980f22', (720, 440, 620, 760)), 'gold': ('#ffe05a', '#ef9a12', (500, 540, 420, 740)), 'blue': ('#4aa3fa', '#153f9c', (480, 560, 340, 880)), 'navy': ('#2f74d0', '#0f2c78', (480, 560, 340, 880)), 'tailred': ('#ee4640', '#96101f', (380, 700, 90, 960)), 'tailblue': ('#3a8be8', '#123784', (380, 700, 90, 960)),
 'face': ('#fffaf2', '#ecd3bd', (640, 170, 740, 450)), 'ivory': ('#fffaeb', '#d9b47c', (800, 160, 930, 520)), 'horn': ('#4d5663', '#161b24', (740, 360, 850, 510)), 'iris': ('#fff0a0', '#e0a92c', (680, 220, 720, 290)), 'vein': ('#e23b3a', '#c41f33', (640, 200, 760, 440)),
}
s = Svg('Rodrick, the bird of Macaw', about='Rodrick, a scarlet macaw. Flat, for places that scale; enamel.py gives it light. Written by make/rodrick.py', paints=P)
BODY = 'M 790 172 C 764 112 706 82 640 84 C 540 88 466 160 460 266 C 456 356 434 418 396 480 C 352 550 336 626 360 704 C 424 768 540 786 640 738 C 740 690 798 590 800 474 C 802 432 798 398 784 366 Z'
UPPER = 'M 774 172 C 852 148 934 204 948 300 C 958 380 938 450 888 512 C 884 446 862 408 826 388 C 788 368 768 334 766 290 C 764 246 764 204 774 172 Z'
LOWER = 'M 764 338 C 802 358 842 380 856 414 C 860 454 836 486 796 486 C 754 482 730 444 734 404 C 738 376 748 352 764 338 Z'
FACE = 'M 634 192 C 684 154 746 150 782 172 C 774 240 768 296 774 340 C 756 376 742 410 736 446 C 684 432 634 392 614 334 C 600 284 602 226 634 192 Z'
TAIL = [((420, 730), (196, 934), 52, 'tailblue', 8), ((406, 716), (148, 944), 56, 'tailblue', 6), ((392, 700), (106, 934), 58, 'tailred', 4), ((378, 680), (72, 904), 58, 'tailred', 0)]
# the feathers of the nape stand off a little: he is awake
NAPE = coat([(782, 158), (734, 112), (656, 90), (572, 102), (504, 152), (470, 230), (462, 316), (440, 400), (402, 478), (366, 560), (350, 650)],
            [(788, 176), (748, 150), (694, 142), (642, 160), (606, 212), (596, 276), (604, 336), (610, 384), (566, 444), (490, 540), (410, 650)], 18, 3, 104, 60, out=15, small=.5)
BREAST = coat([(690, 430), (690, 520), (660, 620), (580, 720)], [(796, 420), (800, 540), (750, 660), (620, 760)], 7, 3, 110, 60, small=.75)
def fan(p, a0, a1, n_, r0, r1, r2, w, bend=0):
    """a row of a wing: n feathers around the shoulder p, from angle a0 to a1; their tips go from r1 to r2"""
    out = []
    for i in range(n_):
        u = i / (n_ - 1); a = math.radians(a0 + (a1 - a0) * u); r = r1 + (r2 - r1) * u; c, q = math.cos(a), math.sin(a); out.append(((p[0] + c * r0, p[1] + q * r0), (p[0] + c * r, p[1] + q * r), w, bend * (1 - 2 * u)))
    return out
W = (612, 408)
BLUE, GOLD = fan(W, 137, 97, 8, 150, 580, 392, 64, 16), fan(W, 139, 93, 7, 90, 392, 300, 66, 9)
RED = [fan(W, 142, 90, 6, 60, 300, 236, 64, 4), fan(W, 146, 87, 6, 30, 232, 184, 60), fan(W, 152, 82, 5, 0, 168, 134, 58), fan(W, 162, 74, 5, -20, 108, 88, 54)]
SHARP = [BODY]
BLUNT = [UPPER, LOWER] + [feather(b, t, w + 4, k, tip=.45) for b, t, w, c, k in TAIL] + [feather(*q, tip=.4) for q in NAPE] + [feather(b, t, w + 2, k, tip=.5) for b, t, w, k in BLUE]
fit(s, SHARP, BLUNT); edges(s, SHARP, BLUNT)
s.shape('round', BODY); s.shape('beak', UPPER); s.shape('jaw', LOWER); s.clip('in-body', BODY); s.clip('in-face', FACE); s.clip('in-upper', UPPER)

with s.group('tail'):
    for b, t, w, c, k in TAIL: s.put(feather(b, t, w, k, tip=.45), c, r=13, lift=5); s.ink(shaft(b, t, k), 4, '#7a0d1c' if c == 'tailred' else '#0d2b6b', .7)
with s.group('body'):
    s.put(BODY, 'red', r=31, form='round:.6')
    s.put('M 800 400 C 806 520 760 640 664 700 C 580 750 470 740 372 690 L 340 760 L 600 860 L 860 700 L 860 420 Z', 'deep', r=26, form='round:.5', clip='in-body')
    for q in BREAST: s.put(feather(*q, tip=.5), 'chest', r=12, lift=3, clip='in-body', form='round:.35')
with s.group('nape'):
    for i, q in enumerate(NAPE): s.put(feather(*q, tip=.4), 'ruff', r=12, lift=3); s.ink(shaft(q[0], q[1], q[3], .5, .9), 3, '#8f0f22', .35)
with s.group('wing'):
    s.clip('in-top', circle(612, 418, 64, 54))
    s.put(' '.join([feather(*q, tip=.5) for q in BLUE] + [feather(*q, tip=.7) for q in GOLD + RED[0] + RED[1] + RED[2] + RED[3]] + [circle(612, 418, 62, 52)]), 'line', r=16, edge='line', width=36, join='round', lift=10)
    for i, (b, t, w, k) in enumerate(BLUE[::-1]): s.put(feather(b, t, w, k, tip=.5), 'navy' if i % 2 else 'blue', r=13, lift=6); s.ink(shaft(b, t, k), 4, '#0c2a6c', .6)
    for b, t, w, k in GOLD[::-1]: s.put(feather(b, t, w, k, tip=.7), 'gold', r=14, lift=7); s.ink(shaft(b, t, k), 4, '#b96a08', .5)
    for R in RED:
        for b, t, w, k in R[::-1]: s.put(feather(b, t, w, k, tip=.8), 'scarlet', r=14, lift=6)
    s.put(circle(612, 418, 62, 52), 'scarlet', r=40, lift=3)
    for q in coat([(640, 380), (580, 396), (536, 440)], [(676, 400), (650, 440), (590, 484)], 4, 3, 66, 42, small=.85): s.put(feather(*q, tip=.8), 'scarlet', r=11, lift=4, clip='in-top')
with s.group('face'):
    s.put(FACE, 'line', r=8, edge='line', width=18, join='round', clip='in-body'); s.put(FACE, 'face', r=20, form='round:.35', clip='in-body')
    # fine lines of red feathers on bare skin
    for k, (p0, p1, p2, m) in enumerate((((632, 316), (680, 356), (760, 330), 6), ((640, 346), (690, 386), (756, 356), 6), ((658, 376), (700, 410), (746, 384), 5), ((682, 404), (708, 428), (738, 412), 3))):
        for i in range(m):
            u = (i + .18) / m; v = (i + .82) / m; a_, b_ = bezier((p0, p1, p2), u), bezier((p0, p1, p2), v); s.ink(f'M {pts(a_)} L {pts(b_)}', 8, 'vein', clip='in-face')
with s.group('bill'):
    s.put(LOWER, 'horn', r=16, form='jaw:.5', edge='line', width=20, shine=.4)
    s.put(UPPER, 'ivory', r=20, form='beak:.6', lift=8, edge='line', width=20, shine=.4)
    s.put('M 756 270 C 776 324 796 350 832 372 C 872 396 890 440 892 530 L 860 500 L 800 420 L 740 340 Z', 'horn', r=8, clip='in-upper', op=.92)
    s.put('M 944 400 C 930 450 912 480 886 520 L 880 450 C 900 440 924 424 944 400 Z', 'horn', r=8, clip='in-upper', soft=7, op=.75)
    s.put(circle(796, 206, 9, 7), 'horn', r=3, op=.75)
with s.group('eye'):
    s.put(circle(704, 254, 45), 'line', r=8); s.put(circle(704, 254, 36), 'iris', r=9); s.put(circle(712, 254, 19), 'pupil', r=6); s.put(circle(719, 246, 7), '#ffffff')
    s.ink('M 662 234 C 684 206 724 204 748 230', 9, '#c9a58c', .8)
open(sys.argv[1], 'w').write(s.text())
