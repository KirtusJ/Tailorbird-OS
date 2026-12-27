#!/usr/bin/env python3
"""Kai, a surfbird, Calidris virgata. Writes the flat kai.svg. usage: kai.py OUT.svg LibreBodoni-Regular.ttf"""
import sys, random
from flat import *
P = {
 'coat': ('#c4ad97', '#7a6151', (560, 140, 420, 640)), 'crown': ('#bfa791', '#82695a', (600, 150, 700, 400)), 'mask': ('#efe4d6', '#c9b5a0', (600, 200, 720, 400)),
 'breast': ('#fffaf0', '#ddccb6', (620, 340, 480, 650)), 'spot': ('#7b6152', '#4a372e', (500, 200, 560, 620)), 'rufous': ('#e3a262', '#a45f2c', (420, 280, 540, 460)),
 'quill': ('#77675d', '#3b302b', (320, 100, 260, 480)), 'covert': ('#a68e7c', '#6a5548', (480, 180, 300, 460)), 'rim': ('#e9dccb', '#b7a390', (320, 100, 260, 480)), 'far': ('#8b7768', '#4c3e36', (700, 380, 860, 560)), 'snow': ('#ffffff', '#e4e6e6', (480, 180, 300, 500)),
 'card': ('#ffffff', '#dfe3e0', (580, 220, 800, 340)), 'arm': ('#eef0ec', '#c3cac8', (520, 220, 590, 270)), 'cyan': ('#38cdf2', '#0a63b8', (600, 250, 690, 330)), 'red': ('#ff5a52', '#bb1226', (720, 250, 800, 330)),
 'horn': ('#ffc53c', '#e8871a', (690, 310, 760, 400)), 'nib': ('#4a4643', '#191615', (740, 340, 810, 430)), 'leg': ('#ffd24a', '#d8901a', (400, 580, 460, 780)), 'claw': ('#3f3a38', '#191615'),
 'teal': ('#22a7a2', '#0a5f6b', (420, 660, 560, 860)), 'rail': ('#fff6e2', '#d9c096', (420, 660, 560, 900)), 'stringer': ('#f0c078', '#b9813a', (0, 700, 0, 800)), 'chalk': ('#fffaf0', '#e8e2d2', (420, 660, 560, 860)),
 'sea': ('#3f7fee', '#112f86', (300, 500, 480, 980)), 'foam': ('#f2fbff', '#b4d9f0', (120, 480, 260, 620)), 'deep': ('#2453b8', '#0c2060', (300, 560, 480, 980)), 'digit': ('#ffffff', '#bfdcff', (300, 500, 480, 980)),
}
s = Svg('Kai, the bird of Surfbird', about='Kai, a surfbird. Flat, for places that scale; enamel.py gives it light. Written by make/kai.py', paints=P)
F = Letters(sys.argv[2])

BODY = 'M 560 330 C 680 340 756 420 750 512 C 742 598 650 640 548 634 C 440 628 352 588 306 536 C 330 470 400 400 470 358 C 500 340 530 328 560 330 Z'
HEAD = 'M 538 292 C 530 206 588 150 662 150 C 738 150 788 204 788 280 C 788 352 736 402 662 400 C 592 398 544 356 538 292 Z'
FRAME = 'M 596 224 L 812 240 C 822 241 828 248 828 258 L 826 316 C 826 326 820 332 810 332 L 760 330 C 750 330 746 324 742 316 C 736 304 716 302 708 314 C 702 324 698 330 688 330 L 600 324 C 590 323 584 317 584 307 L 584 236 C 584 228 588 223 596 224 Z'
TEMPLE = 'M 592 230 L 544 214 C 534 222 530 244 534 254 L 592 268 Z'
BILL = 'M 690 334 C 694 306 736 296 758 320 C 794 350 814 392 816 440 C 778 430 730 404 704 372 C 694 360 688 348 690 334 Z'
BOARD = 'M 84 838 C 110 770 330 720 560 690 C 730 668 880 662 948 676 C 916 730 780 800 590 844 C 380 892 130 902 84 838 Z'
DECK = 'M 112 834 C 146 782 344 736 564 708 C 722 688 858 680 916 688 C 874 732 752 786 582 824 C 386 868 152 880 112 834 Z'
WAVE = 'M 900 742 C 860 868 710 966 500 968 C 280 970 84 890 48 734 C 24 626 70 520 172 494 C 246 476 318 510 320 578 C 292 544 238 540 214 572 C 186 612 214 670 280 700 C 460 770 740 780 900 742 Z'
# the wing that is lifted: where its feathers begin and end, how wide they are, how they bend
QUILLS = [((430, 330), (72, 96), 58, -22), ((436, 344), (54, 176), 60, -18), ((444, 360), (62, 250), 62, -14), ((454, 376), (92, 318), 64, -10), ((466, 392), (138, 376), 66, -6), ((478, 404), (196, 424), 66, 0), ((490, 412), (258, 460), 66, 4), ((500, 418), (322, 488), 62, 6)]
FAR = [((640, 452), (772, 590), 54, -8), ((646, 444), (828, 582), 56, -10), ((652, 436), (880, 562), 58, -12), ((656, 426), (926, 536), 58, -14), ((660, 414), (962, 504), 54, -16)]
TAIL = [((400, 590), (246, 640), 52, 6), ((396, 572), (222, 612), 54, 4), ((394, 556), (214, 578), 54, 2)]
def leg(k): return ' '.join(k)
NEAR = ('M 432 596 C 418 640 380 664 356 692 C 344 712 336 740 330 768 L 366 776 C 372 748 384 724 398 708 C 432 680 470 650 482 610 Z',
        'M 330 760 C 300 770 262 786 236 806 C 246 820 262 822 276 816 C 292 808 306 804 318 804 C 306 820 296 838 292 856 C 306 864 320 858 328 846 C 334 832 344 818 354 808 C 374 818 398 824 424 822 C 432 812 428 800 416 796 C 394 792 376 782 366 768 Z')
AWAY = ('M 600 600 C 640 622 690 622 716 640 C 730 654 742 676 752 698 L 784 690 C 776 664 762 636 742 616 C 716 594 680 590 660 568 Z',
        'M 750 692 C 728 700 706 712 692 726 C 700 738 714 738 726 732 C 738 726 748 722 758 722 C 754 734 752 746 754 758 C 766 760 776 752 780 740 C 784 730 790 722 798 716 C 814 720 832 722 852 716 C 856 706 850 698 840 696 C 820 696 802 692 786 684 Z')
SHARP = [BODY, HEAD, BILL, BOARD, WAVE]
BLUNT = [FRAME, TEMPLE, *NEAR, *AWAY] + [feather(b, t, w + 4, k, tip=.5) for b, t, w, k in QUILLS + FAR + TAIL]
fit(s, SHARP, BLUNT); edges(s, SHARP, BLUNT)
s.shape('round', BODY); s.shape('ball', HEAD); s.shape('plank', BOARD); s.shape('swell', WAVE)
for k, d in (('in-body', BODY), ('in-head', HEAD), ('in-wave', WAVE), ('in-deck', DECK), ('in-bill', BILL)): s.clip(k, d)

with s.group('wave'):
    s.put(WAVE, 'sea', r=26, form='swell:.55')
    s.put('M 900 742 C 860 868 710 966 500 968 C 300 970 120 900 66 780 C 170 880 340 918 520 906 C 690 894 820 830 900 742 Z', 'deep', r=20, form='swell:.4', clip='in-wave')
    # its digits run along the water, and grow towards the front
    def on(p, u):
        i = min(int(u * (len(p) - 1)), len(p) - 2); q = u * (len(p) - 1) - i; return p[i][0] * (1 - q) + p[i + 1][0] * q, p[i][1] * (1 - q) + p[i + 1][1] * q
    OUT = [(890, 768), (810, 880), (690, 940), (520, 964), (340, 952), (190, 896), (90, 800), (50, 690), (66, 580), (130, 512), (210, 494)]
    IN = [(890, 752), (800, 768), (700, 770), (540, 760), (400, 738), (290, 704), (220, 660), (198, 612), (206, 578), (228, 552), (270, 540)]
    random.seed(7)
    for lane, size, first, last in ((.17, .40, .06, .97), (.52, .30, .05, .93), (.8, .17, .30, .8)):
        def at(u): a, b = on(OUT, u), on(IN, u); return (a[0] + (b[0] - a[0]) * lane, a[1] + (b[1] - a[1]) * lane), math.dist(a, b)
        u = first
        while u < last:
            (x, y), wide = at(u); (x2, y2), _ = at(min(u + .02, 1)); (x1, y1), _ = at(max(u - .02, 0)); z = wide * size + 7
            d, w = F.glyph(random.choice('01'), x, y, z, math.degrees(math.atan2(y2 - y1, x2 - x1)) + 180, .16, True); s.put(d, 'digit', op=.95 if lane < .6 else .7, clip='in-wave')
            far = 0
            while far < w * .95 + 2 and u < last: q = u + .002; far += math.dist(at(u)[0], at(min(q, 1))[0]); u = q
    s.put('M 172 494 C 246 476 318 510 320 578 C 292 544 238 540 214 572 C 204 588 204 604 208 620 C 180 600 176 566 196 540 C 160 544 128 566 110 600 C 104 552 126 508 172 494 Z', 'foam', r=14, clip='in-wave', lift=5)
with s.group('far wing'):
    for b, t, w, k in FAR: s.put(feather(b, t, w, k, tip=.4), 'rim', r=8, lift=5); f = Along(b, t, k); s.put(feather(f(0, 3), f(.98, 3), w * .8, k, tip=.4), 'quill', r=12)
    for b, t, w, k in [((640, 440), (742, 540), 58, -6), ((650, 430), (786, 520), 58, -8), ((660, 416), (820, 484), 60, -10)]: s.put(feather(b, t, w, k, tip=.7), 'snow', r=10, lift=5); f = Along(b, t, k); s.put(feather(b, f(.86, 0), w * .94, k * .8, tip=.8), 'far', r=12)
with s.group('board'):
    s.put(BOARD, 'rail', r=20, form='plank:.3', lift=8, edge='line', width=16)
    s.put(DECK, 'teal', r=12, form='plank:.4', shine=.3); s.ink('M 112 834 C 330 800 640 752 916 688', 9, 'stringer', clip='in-deck')
    # on its deck: a wave, and the net of the earth
    s.put('M 470 838 C 540 830 590 804 606 772 C 612 752 594 740 574 746 C 600 726 640 732 648 756 C 654 780 700 772 740 750 C 700 800 580 850 470 838 Z', 'chalk', r=5, clip='in-deck')
def toes(*k):
    for x, y, a in k: s.put(turned('M -8 -10 C 6 -12 18 -6 26 8 C 14 6 2 8 -8 8 Z', a, dx=x, dy=y), 'claw', r=5, edge='line', width=8)
def scales(*k):
    for x, y, a, w in k: s.ink(turned(f'M {-w} -2 C {-w / 2} 5 {w / 2} 5 {w} -2', a, dx=x, dy=y), 4, '#a5680f', .8)
with s.group('leg, away'):
    toes((700, 734, 150), (764, 760, 80), (852, 706, 0))
    for d in AWAY: s.put(d, 'leg', r=12, lift=5, edge='line', width=16, join='round')
    scales((733, 634, -52, 12), (746, 654, -38, 12), (757, 676, -24, 12), (716, 616, -64, 12))
with s.group('tail'):
    for b, t, w, k in TAIL: s.put(feather(b, t, w, k, tip=.6), 'claw', r=10, lift=4, edge='line', width=7); f = Along(b, t, k); s.put(feather(b, f(.66, 0), w * .96, k * .5, tip=.8), 'snow', r=10)
with s.group('body'):
    s.put(BODY, 'breast', r=31, form='round:.55')
    s.put('M 300 540 C 360 440 480 330 600 326 L 560 380 C 520 420 500 470 430 520 C 390 548 350 560 310 560 Z', 'coat', r=22, form='round:.5', clip='in-body')
    # its spots are drops that point to the head, in rows, smaller towards the belly
    for row, (x0, y0, x1, y1, m, z) in enumerate(((600, 412, 712, 440, 4, .8), (560, 440, 734, 478, 6, .9), (560, 476, 736, 514, 6, .92), (520, 502, 730, 552, 6, .86), (520, 540, 690, 582, 5, .7), (500, 572, 640, 604, 4, .5))):
        for i in range(m):
            u = i / (m - 1); s.put(turned('M 0 -18 C 6 -8 12 0 12 8 C 12 16 6 19 0 19 C -6 19 -12 16 -12 8 C -12 0 -6 -8 0 -18 Z', 34 - 34 * u, sc=z, dx=x0 + (x1 - x0) * u, dy=y0 + (y1 - y0) * u + 10 * math.sin(u * 3.1)), 'spot', r=5, clip='in-body')
with s.group('leg, near'):
    toes((246, 814, 150), (302, 858, 100), (424, 812, 10))
    for d in NEAR: s.put(d, 'leg', r=12, lift=6, edge='line', width=16, join='round')
    s.put('M 398 566 C 420 556 480 560 510 584 C 512 610 500 636 478 650 C 470 640 462 640 452 644 C 446 632 436 630 424 634 C 416 612 404 590 398 566 Z', 'covert', r=14, lift=5, form='round:.3')
    scales((372, 704, 34, 15), (358, 726, 24, 15), (350, 748, 16, 15), (392, 684, 44, 15))
with s.group('wing'):
    ROW2 = [((520, 356), (236, 236), 60, -8), ((526, 372), (244, 290), 62, -6), ((530, 388), (268, 342), 62, -4), ((534, 402), (304, 388), 62, 0), ((538, 412), (350, 424), 60, 4), ((542, 420), (398, 452), 56, 6)]
    ROW1 = [((560, 356), (356, 258), 60, -4), ((562, 372), (366, 306), 60, -2), ((564, 388), (390, 350), 60, 0), ((566, 402), (424, 388), 58, 2), ((568, 414), (462, 420), 54, 4)]
    TOP = 'M 440 270 C 486 264 560 300 590 346 C 606 380 600 416 574 436 C 544 444 508 436 486 416 C 470 400 480 384 458 366 C 440 352 444 330 432 312 C 424 298 426 280 440 270 Z'
    s.clip('in-top', TOP); s.put(' '.join([feather(*q, tip=.5) for q in QUILLS] + [feather(*q, tip=.7) for q in ROW2 + ROW1] + [TOP]), 'line', r=16, edge='line', width=34, join='round', lift=8)
    for b, t, w, k in QUILLS[::-1]: s.put(feather(b, t, w, k, tip=.5), 'rim', r=8, lift=5); f = Along(b, t, k); s.put(feather(f(0, 4), f(.985, 3), w * .82, k, tip=.5), 'quill', r=12)
    for R, e, c in ((ROW2, .8, 'covert'), (ROW1, .86, 'covert')):
        for b, t, w, k in R[::-1]: s.put(feather(b, t, w, k, tip=.7), 'snow' if R is ROW2 else 'rim', r=10, lift=6); f = Along(b, t, k); s.put(feather(b, f(e, 0), w * .94, k * .8, tip=.8), c, r=12)
    s.put(TOP, 'covert', r=22, lift=7)
    for b, t, w in (((560, 330), (452, 294), 44), ((570, 350), (464, 336), 46), ((580, 370), (480, 378), 46), ((586, 390), (504, 414), 44), ((590, 334), (500, 296), 46), ((594, 352), (516, 336), 46), ((598, 372), (534, 376), 46), ((600, 392), (556, 414), 42), ((604, 346), (556, 318), 40), ((606, 366), (574, 356), 42)):
        s.put(feather(b, t, w, 0, tip=.8), 'rufous', r=10, lift=4, clip='in-top')
        f = Along(b, t); s.put(feather(b, f(.72, 0), w * .5, 0, tip=.5), 'spot', r=5, clip='in-top')
with s.group('head'):
    s.put(HEAD, 'mask', r=30, form='ball:.6', lift=8, edge='line', width=0)
    s.put('M 520 330 C 560 330 580 300 600 268 C 640 214 740 214 800 262 L 800 120 L 500 120 Z', 'crown', r=22, form='ball:.6', clip='in-head')
    for x, y, a in ((600, 206, -40), (636, 182, -20), (676, 174, 0), (716, 184, 18), (750, 206, 34), (616, 232, -34), (656, 208, -10), (698, 206, 8), (736, 224, 22), (572, 236, -50)): s.put(turned('M -5 -14 C 0 -18 6 -14 6 -6 C 6 4 3 12 0 16 C -4 10 -7 0 -5 -14 Z', a, dx=x, dy=y), 'spot', r=3, clip='in-head')
    for x, y in ((566, 300), (584, 344), (618, 366), (654, 380), (572, 322), (604, 346), (640, 356), (676, 366)): s.put(circle(x, y, 7, 9), 'spot', r=3, op=.75, clip='in-head')
    s.put(BILL, 'horn', r=13, lift=6, edge='line', width=16, shine=.35)
    s.put('M 772 300 L 740 396 L 820 460 L 840 380 Z', 'nib', r=12, clip='in-bill', shine=.35); s.ink('M 704 338 C 746 352 786 392 808 430', 6, '#1b1310')
with s.group('glasses'):
    s.put(TEMPLE, 'arm', r=8, lift=5, edge='line', width=14, join='round')
    s.put(FRAME, 'card', r=9, lift=9, edge='line', width=14, join='round')
    s.put('M 606 246 L 686 252 L 684 308 L 606 303 Z', 'cyan', r=8, edge='line', width=8, join='round', shine=.5); s.put('M 742 256 L 806 260 L 804 312 L 756 309 C 754 300 748 292 742 288 Z', 'red', r=8, edge='line', width=8, join='round', shine=.5)
    for x, y, r in ((656, 280, 17), (782, 286, 14)): s.put(circle(x, y, r), 'pupil', op=.86); s.put(circle(x + 5, y - 6, r * .32), '#ffffff')
    s.put('M 612 250 L 634 252 L 618 300 L 611 300 Z', '#ffffff', op=.28)
open(sys.argv[1], 'w').write(s.text())
