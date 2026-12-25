#!/usr/bin/env python3
"""Scout, a northern mockingbird, Mimus polyglottos. Writes the flat scout.svg."""
import sys
from flat import *
P = {
 'grey': ('#c3c7ca', '#767d87', (560, 160, 420, 760)), 'mantle': ('#a3a9b0', '#656c77', (620, 380, 360, 760)), 'crown': ('#b4b9be', '#8b929b', (640, 180, 600, 460)),
 'pale': ('#fffef9', '#e6e0d2', (760, 300, 560, 820)), 'shade': ('#f0e8d8', '#cdbd9f', (800, 420, 560, 830)), 'cheek': ('#eceeec', '#c6cacb', (760, 220, 700, 400)),
 'slate': ('#6a717c', '#343a45', (640, 440, 380, 820)), 'dark': ('#565d69', '#262b35', (640, 480, 340, 840)), 'rim': ('#c6ccd1', '#878e98', (640, 480, 340, 840)),
 'snow': ('#ffffff', '#e8ecee', (600, 460, 500, 900)), 'tail': ('#555c68', '#20252e', (400, 680, 90, 940)),
 'felt': ('#4a4f5b', '#14171e', (600, 90, 680, 330)), 'band': ('#363a44', '#0f1218', (560, 210, 660, 330)),
 'hide': ('#cf8a48', '#83491f', (360, 360, 440, 640)), 'flap': ('#dd9a57', '#a05e2b', (360, 420, 440, 560)), 'strap': ('#b87236', '#6d3d1a', (560, 340, 760, 640)), 'brass': ('#ffe39a', '#b98427', (0, 0, 600, 1200)),
 'inside': ('#5a3215', '#3a1f0d'), 'paper': ('#fffaf0', '#e4d6b6', (380, 250, 460, 400)), 'cover': ('#c9b48c', '#957a4c', (360, 250, 460, 400)),
 'yellow': ('#ffd84a', '#f0a010', (455, 250, 505, 270)), 'wood': ('#f6dcb0', '#d9ac70'), 'lead': ('#3b4049', '#171a20'), 'iris': ('#f7dc86', '#c98f22', (735, 245, 770, 300)), 'bill': ('#4c5561', '#171c24', (840, 240, 860, 340)),
}
s = Svg('Scout, the bird of Mockingbird', about='Scout, a northern mockingbird. Flat, for places that scale; enamel.py gives it light. Written by make/scout.py', paints=P)

BODY = 'M 806 262 C 798 192 748 150 684 150 C 610 150 556 210 548 290 C 542 360 512 410 476 464 C 430 534 380 596 322 646 C 296 676 296 730 330 756 C 400 748 460 770 530 770 C 630 770 726 734 786 662 C 844 590 856 500 828 424 C 812 384 798 356 802 318 Z'
BERET = 'M 842 176 C 836 112 760 74 680 82 C 590 92 500 158 484 230 C 474 278 506 304 554 292 C 606 278 642 246 704 234 C 770 222 846 232 842 176 Z'
BAND = 'M 566 262 L 560 296 C 610 296 640 268 690 256 C 740 244 780 242 820 246 L 822 200 Z'
STEM = 'M 590 124 C 584 98 578 84 568 70 C 576 54 598 52 608 64 C 616 80 620 98 624 114 Z'
BILL = 'M 800 258 C 848 249 916 264 954 308 C 904 300 850 301 800 314 Z'
SATCHEL = 'M 330 404 C 376 378 452 372 500 390 C 514 452 498 546 464 616 C 422 646 346 648 308 620 C 288 556 296 470 330 404 Z'
BOOK = 'M 322 296 C 322 288 326 282 334 280 L 424 258 C 432 256 438 260 440 268 L 472 404 L 350 430 Z'
PENCIL = 'M 462 250 L 490 284 L 504 400 L 462 404 L 446 292 Z'
TAIL = [((436, 740), (182, 936), 44, 'snow', -3), ((428, 726), (144, 936), 48, 'snow', -4), ((416, 708), (106, 918), 52, 'tail', -5), ((400, 684), (74, 886), 56, 'tail', -7)]

SHARP = [BODY, BILL, SATCHEL, BOOK] + [feather(b, t, w + 4, k, root=.9, tip=.6) for b, t, w, c, k in TAIL]
BLUNT = [BERET, STEM, PENCIL]
fit(s, SHARP, BLUNT); edges(s, SHARP, BLUNT)
s.shape('round', BODY); s.clip('in-body', BODY); s.clip('in-beret', BERET); s.clip('in-pencil', PENCIL); s.clip('in-satchel', SATCHEL); s.shape('hat', BERET); s.shape('bag', SATCHEL)

with s.group('tail'):
    # the outer feathers are white, the inner ones dark. The upper ones cover the lower ones
    for b, t, w, c, k in TAIL:
        s.put(feather(b, t, w, k, root=.9, tip=.6), c, r=12, lift=5); s.ink(shaft(b, t, k), 4, '#8a929c' if c == 'tail' else '#b9c0c4', .8)
with s.group('body'):
    s.put(BODY, 'pale', r=31, form='round:.5')
    s.put('M 836 440 C 838 540 800 620 730 676 C 640 744 520 750 400 734 L 330 760 L 330 800 L 700 860 L 900 700 L 880 440 Z', 'shade', r=24, form='round:.5', clip='in-body')
    s.put('M 830 300 C 780 300 760 336 716 366 C 660 404 640 420 600 460 C 540 520 470 640 400 720 L 330 830 L 200 700 L 480 100 L 840 100 Z', 'grey', r=26, form='round:.5', clip='in-body', shine=.1)
with s.group('rump'):
    for b, t_, w, k in [((452, 726), (268, 800), 60, 0), ((440, 690), (244, 786), 66, 0), ((430, 630), (232, 746), 72, 0)]: s.put(feather(b, t_, w, k, tip=.6), 'mantle', r=14, lift=5)
with s.group('satchel, behind'):
    s.put(BOOK, 'cover', r=10); s.put('M 344 300 L 420 282 C 426 280 430 284 431 290 L 462 410 L 372 426 Z', 'paper', r=8)
    for i in range(3):
        y = 314 + i * 30; x = 330 + i * 7; s.ink(f'M {x} {y} C {x + 4} {y - 14} {x + 24} {y - 16} {x + 28} {y - 4}', 8, 'brass')
    s.put(PENCIL, 'yellow', r=9, edge='line', width=9, join='round'); s.put('M 440 240 L 500 240 L 500 288 L 488 290 L 480 284 L 470 296 L 460 288 L 448 300 L 440 296 Z', 'wood', r=6, clip='in-pencil'); s.put('M 452 240 L 472 240 L 480 264 L 472 268 L 466 262 L 458 276 L 450 276 Z', 'lead', r=4, clip='in-pencil')
with s.group('satchel'):
    s.put(SATCHEL, 'hide', r=26, form='bag:.5', lift=10, edge='line', width=20)
    s.put('M 308 456 C 360 434 450 430 506 442 C 506 486 498 524 486 552 C 438 570 350 570 304 552 C 298 520 300 488 308 456 Z', 'flap', r=18, form='bag:.4', lift=8, clip='in-satchel')
    s.put('M 382 486 L 426 484 L 420 602 C 414 614 388 614 382 602 Z', 'strap', r=10, lift=5)
    s.put('M 372 514 L 434 512 L 430 562 L 370 564 Z M 386 528 L 384 550 L 416 548 L 418 527 Z', 'brass', r=6, lift=4)
with s.group('strap'):
    d = 'M 486 420 C 530 372 640 356 706 404 C 766 448 792 520 774 600 C 764 656 744 710 704 780'
    s.ink(d, 48, 'line', cap='butt', clip='in-body'); s.put(d, 'none', edge='strap', width=32, r=14, join='round', cap='butt', clip='in-body')
    s.put(turned('M -20 -26 L 20 -26 L 20 26 L -20 26 Z M -9 -13 L -9 13 L 9 13 L 9 -13 Z', 4, dx=779, dy=540), 'brass', r=6, lift=4)
with s.group('wing'):
    L = [((700, 616), (322, 822), 52, 24), ((690, 600), (326, 800), 56, 20), ((676, 588), (340, 770), 60, 18), ((656, 576), (358, 736), 62, 16), ((640, 562), (380, 698), 64, 14), ((620, 546), (404, 656), 68, 12)]
    C2 = [((698, 530), (690, 640), 54), ((684, 520), (650, 658), 60), ((662, 502), (602, 660), 62), ((634, 494), (550, 646), 62), ((606, 486), (504, 618), 60), ((584, 474), (472, 582), 54)]
    C1 = [((694, 486), (700, 554), 48), ((682, 476), (668, 570), 54), ((658, 470), (624, 568), 56), ((632, 466), (578, 554), 56), ((606, 466), (536, 530), 52)]
    TOP = 'M 522 506 C 536 446 590 414 644 416 C 698 418 728 462 728 520 C 706 528 686 508 662 518 C 640 526 620 504 596 510 C 572 516 556 494 522 506 Z'
    s.put(' '.join([feather(*q, root=.8, tip=.5) for q in L] + [feather(*q, 0, tip=.7) for q in C2 + C1] + [TOP]), 'line', r=16, edge='line', width=38, join='round', lift=8)
    for b, t, w, k in L: s.put(feather(b, t, w, k, root=.8, tip=.5), 'rim', r=8, lift=5); f = Along(b, t, k); s.put(feather(f(0, 5), f(.985, 4), w * .8, k, root=.8, tip=.5), 'dark', r=12)
    # the greater coverts with their white tips: the lower bar. Above them the median coverts: the upper bar
    for C, e in ((C2, .78), (C1, .74)):
        for b, t, w in C: s.put(feather(b, t, w, 0, tip=.7), 'snow', r=12, lift=6); f = Along(b, t); s.put(feather(b, f(e, 0), w * .94, 0, tip=.8), 'slate', r=12)
    s.put(TOP, 'mantle', r=22, lift=7)
with s.group('head'):
    s.ink('M 700 250 C 730 230 776 232 800 246', 16, '#e4e7e8', .7, soft=5)
    s.ink('M 804 286 C 786 280 770 276 740 280', 13, '#3a424e', .9)
    s.put(BILL, 'bill', r=14, shine=.4); s.ink('M 798 288 C 850 280 900 288 938 303', 6, '#0b1220'); s.ink('M 801 252 C 796 280 796 300 801 322', 12, 'line')
    s.put(circle(746, 278, 37), 'line', r=8); s.put(circle(746, 278, 29), 'iris', r=8); s.put(circle(749, 278, 20), 'pupil', r=6); s.put(circle(757, 269, 7), '#ffffff')
with s.group('beret'):
    s.clip('under', BAND); s.put(BAND, 'band', r=10, lift=6, clip='in-body', edge='line', width=10)
    s.put(STEM, 'felt', r=10, edge='line', width=12, join='round'); s.put(BERET, 'felt', r=30, form='hat:.75', lift=12, edge='line', width=18, join='round', shine=.2)
    # soft folds, from the stem outward
    for d, w, c, o in (('M 600 128 C 556 160 520 208 508 262', 10, '#0c0f16', .5), ('M 612 124 C 640 150 640 190 610 250', 9, '#0c0f16', .4), ('M 626 118 C 700 130 760 160 800 216', 10, '#0c0f16', .4), ('M 588 140 C 552 170 530 204 520 244', 8, '#7d8494', .5), ('M 634 112 C 700 112 764 130 808 168', 9, '#7d8494', .45)): s.ink(d, w, c, o, soft=6, clip='in-beret')
open(sys.argv[1] if len(sys.argv) > 1 else '../mockingbird/scout.svg', 'w').write(s.text())
