#!/usr/bin/env python3
"""The banners and the pictures for the windows "about". Writes flat SVGs into the three folders beside this one; enamel.py lights them.
usage: scenes.py LibreBodoni-Regular.ttf IBMPlexSans-Regular.ttf IBMPlexMono-Regular.ttf"""
import random, sys
from flat import *
BODONI, SANS, MONO = (Letters(p) for p in sys.argv[1:4])
def words(s, font, t, x, y, size, colour, op=1, shade=False):
    d, end = font.word(t, x, y, size, 0)
    if shade: s.put(turned(d, 0, dx=0, dy=6), '#04101c', soft=7, op=.55)
    s.put(d, colour, op=op); return end
def bird(s, x, y, z, lift=16): s.out.append(f'<image href="mascot-1024.png" x="{x}" y="{y}" width="{z}" height="{z}" data-lift="{lift}"/>')
def leaf(b, t, w, k=0):
    f = Along(b, t, k); h = w / 2
    return f'M {pts(b)} C {pts(f(.18, -h * .9), f(.55, -h * 1.25), t)} C {pts(f(.6, h * 1.15), f(.2, h * 1.05), b)} Z', shaft(b, t, k, .06, .92)
def plume(s, b, t, w, k, c, v, z=1):
    """one long feather, with its shaft and a few of the barbs beside it"""
    f = Along(b, t, k); h = w / 2; d = f'M {pts(f(0, -h * .5))} C {pts(f(.3, -h * 1.1), f(.72, -h * 1.35), f(.93, -h * .5))} C {pts(f(.97, -h * .3), f(.99, -h * .12), f(1, 0))} C {pts(f(.97, h * .5), f(.92, h * .75), f(.86, h * .85))} C {pts(f(.7, h * 1.15), f(.3, h * 1.05), f(0, h * .5))} Z'
    i = s.clip(f'plume-{len(s.defs)}', d); s.put(d, c, r=20 * z, lift=14 * z, shine=.25)
    for q in range(7):
        u = .3 + q * .085
        for m in (-1, 1): s.ink(f'M {pts(f(u, m * h * .12))} C {pts(f(u + .03, m * h * .5), f(u + .05, m * h * .8), f(u + .075, m * h * 1.25))}', 2.4 * z, v, .3, clip=i)
    s.ink(shaft(b, t, k, .05, .95), 5 * z, v, .65)
def save(s, name): open(name, 'w').write(s.text())

# ---- Mockingbird: ruled lines that become a staff. What stands on them is what one writes
def song(s, W, H, y0, gap, rise, wide=2.4):
    lines = []
    for i in range(5):
        y = y0 + i * gap; p = [(-20, y + rise * .55), (W * .2, y + rise * .75), (W * .42, y + rise * .35), (W * .62, y - rise * .1), (W * .8, y - rise * .62), (W + 20, y - rise * 1.0)]; lines.append(p)
        d = f'M {pts(p[0])}'
        for a in range(40): q = [through(p, (a + v) / 40) for v in (1 / 3, 2 / 3, 1)]; d += f' C {pts(*q)}'
        s.ink(d, wide, '#8fc3cf', .42 if i % 2 else .55)
    return lines
def mockingbird():
    P = {'sky': ('#1b3c58', '#0b1c2d', (200, 0, 1100, 900)), 'glow': ('#f3cf8c66', '#f3cf8c00', (1080, 250, 560)), 'bark': ('#9a7358', '#4a3226', (900, 610, 940, 700)), 'moss': ('#5f8f6c', '#24523f', (1200, 480, 1500, 720)), 'moss2': ('#3f7359', '#173d31', (1100, 560, 1300, 760)),
         'petal': ('#fffdf6', '#e9dccb', (1330, 480, 1440, 630)), 'heart': ('#f0c94a', '#b98422', (1370, 530, 1420, 590)), 'cream': ('#fffaf0', '#e4d6b6', (700, 60, 1500, 500)), 'brass': ('#ffe39a', '#c08c2c', (700, 60, 1500, 500)), 'ice': ('#e6fafa', '#8fc6cd', (700, 60, 1500, 500)), 'hide': ('#e0a066', '#a8632f', (700, 60, 1500, 500))}
    s = Svg('Mockingbird', (0, 0, 1600, 720), 'The banner of Mockingbird. Written by make/scenes.py', P)
    s.put('M 0 0 L 1600 0 L 1600 720 L 0 720 Z', 'sky'); s.put('M 0 0 L 1600 0 L 1600 720 L 0 720 Z', 'glow')
    L = song(s, 1600, 720, 96, 40, 62)
    # notes: letters and signs, standing on the lines
    for ch, u, i, z, c, a in (('{', .075, 2, 112, 'brass', 2), ('s', .15, 1, 104, 'cream', 1), ('o', .215, 3, 104, 'cream', 0), ('n', .275, 2, 104, 'hide', -1), ('g', .34, 0, 104, 'ice', -3), (';', .405, 2, 96, 'cream', -3), ('}', .455, 1, 112, 'brass', -4), ('a', .885, 3, 104, 'cream', -4), ('b', .932, 2, 104, 'ice', -5)):
        x, y = through(L[i], u); d, w = BODONI.glyph(ch, x, y - 6, z, a, 0, False); s.put(d, c, r=5, lift=6, shine=.3, op=1)
    # the branch of a magnolia
    for b, t, w, k, c in (((1240, 572), (1140, 700), 78, 10, 'moss2'), ((1290, 566), (1330, 706), 80, -8, 'moss'), ((1500, 560), (1580, 440), 84, 10, 'moss'), ((1460, 566), (1560, 676), 80, -10, 'moss2'), ((900, 606), (800, 700), 66, 10, 'moss2'), ((880, 606), (740, 676), 58, 8, 'moss')):
        d, v = leaf(b, t, w, k); s.put(d, c, r=14, lift=10); s.ink(v, 4, '#12352a', .6)
    s.put('M 850 604 C 960 566 1080 568 1200 556 C 1340 542 1480 560 1620 520 L 1620 558 C 1480 596 1340 576 1200 590 C 1080 602 970 604 856 628 C 844 622 842 610 850 604 Z', 'bark', r=14, lift=10)
    bird(s, 726, 58, 618)
    for a in (200, 250, 300, 340, 20, 160): d, v = leaf((1400, 560), (1400 + 92 * math.cos(math.radians(a)), 564 + 78 * math.sin(math.radians(a))), 78, 0); s.put(d, 'petal', r=16, lift=7)
    s.put(circle(1400, 556, 22, 18), 'heart', r=12, lift=5)
    words(s, BODONI, 'Mockingbird', 84, 430, 128, '#f8f6ef', shade=True)
    words(s, SANS, 'Write text and programs.', 90, 494, 31, '#dbe9ec'); words(s, SANS, 'The text editor of Tailorbird OS.', 90, 538, 25, '#a9c3cb')
    save(s, '../mockingbird/banner.svg')
    s = Svg('Mockingbird', (0, 0, 480, 300), 'The picture for the window about Mockingbird. Written by make/scenes.py', dict(P, sky=('#1b3c58', '#0b1c2d', (60, 0, 330, 380)), glow=('#f3cf8c55', '#f3cf8c00', (330, 110, 200)), cream=('#fffaf0', '#e4d6b6', (20, 20, 200, 200)), brass=('#ffe39a', '#c08c2c', (20, 20, 200, 200)), ice=('#e6fafa', '#8fc6cd', (20, 20, 200, 200))))
    s.put('M 0 0 L 480 0 L 480 300 L 0 300 Z', 'sky'); s.put('M 0 0 L 480 0 L 480 300 L 0 300 Z', 'glow')
    L = song(s, 480, 300, 72, 17, 42, 1.1)
    for ch, u, i, z, c, a in (('{', .085, 1, 46, 'brass', 3), ('a', .19, 3, 46, 'cream', 0), (';', .26, 2, 38, 'ice', -2), ('}', .345, 0, 46, 'brass', -4)):
        x, y = through(L[i], u); d, w = BODONI.glyph(ch, x, y - 2, z, a); s.put(d, c, r=2, lift=2.5, shine=.3)
    bird(s, 226, 4, 246, 6); words(s, BODONI, 'Mockingbird', 20, 280, 44, '#f8f6ef', shade=False)
    save(s, '../mockingbird/about.svg')

# ---- Surfbird: water of digits
def crest(W, y, amp, n_, seed, H):
    """a line of swell, closed at the foot of the picture"""
    r = random.Random(seed); p = [(W * i / n_, y + (amp if i % 2 else -amp) * r.uniform(.7, 1.2)) for i in range(-1, n_ + 2)]; d = f'M {pts(p[0])}'
    for a, b in zip(p, p[1:]): m = (b[0] - a[0]) * .5; d += f' C {pts((a[0] + m, a[1]), (b[0] - m, b[1]), b)}'
    return d + f' L {p[-1][0]:.0f} {H + 20} L {p[0][0]:.0f} {H + 20} Z', p
def digits(s, p, dy, z, colour, op, seed, gap=1.25, clip=None):
    r = random.Random(seed); u = 0; size = p[-1][0] - p[0][0]; m = len(p) - 1
    def at(v): v = min(max(v, 0), .9999) * m; i = int(v); t = v - i; a, b = p[i], p[i + 1]; e = t * t * (3 - 2 * t); return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * e
    while u < 1:
        (x, y), (x1, y1), (x2, y2) = at(u), at(u - .004), at(u + .004); d, w = BODONI.glyph(r.choice('01'), x, y + dy, z, math.degrees(math.atan2(y2 - y1, x2 - x1)), .16, True); s.put(d, colour, op=op, clip=clip); u += (w * gap + r.uniform(0, 3)) / size
def globe(s, x, y, r, width, colour, op):
    s.ink(circle(x, y, r), width, colour, op)
    for k in (.36, .74): s.ink(circle(x, y, r * k, r), width * .8, colour, op)
    s.ink(f'M {x} {y - r} L {x} {y + r}', width * .8, colour, op)
    for k in (-.5, 0, .5): q = r * math.sqrt(1 - k * k); s.ink(f'M {x - q:.1f} {y + r * k:.1f} C {x - q * .5:.1f} {y + r * k + r * .07:.1f} {x + q * .5:.1f} {y + r * k + r * .07:.1f} {x + q:.1f} {y + r * k:.1f}', width * .8, colour, op)
def surfbird():
    P = {'sky': ('#0e2740', '#1b5568', '#2f8a8c', (500, 0, 700, 560)), 'glow': ('#ffe2a088', '#ffb86a33', '#ffb86a00', (1416, 330, 520)), 'sun': ('#ffe9b0', '#f3a24e', (1340, 120, 1480, 540)),
         'back': ('#2c7ab8', '#163f86', (0, 420, 100, 720)), 'mid': ('#2f6ee0', '#143a9c', (0, 480, 100, 720)), 'front': ('#214db4', '#0b1f63', (0, 560, 100, 730)), 'foam': ('#f2fbff', '#a9d5ee', (0, 0, 600, 1200)), 'spray': ('#ffffff', '#8fc0f4', (1100, 60, 1500, 460))}
    s = Svg('Surfbird', (0, 0, 1600, 720), 'The banner of Surfbird. Written by make/scenes.py', P)
    s.put('M 0 0 L 1600 0 L 1600 720 L 0 720 Z', 'sky'); s.put('M 0 0 L 1600 0 L 1600 720 L 0 720 Z', 'glow'); s.put(circle(1416, 330, 224), 'sun', op=.34); globe(s, 1416, 330, 224, 4, '#ffe9b8', .55)
    a, pa = crest(1600, 486, 16, 7, 4, 720); s.put(a, 'back', r=10, lift=8); digits(s, pa, 34, 34, '#cfe9ff', .42, 1)
    b, pb = crest(1600, 556, 22, 6, 9, 720); s.put(b, 'mid', r=14, lift=12); digits(s, pb, 44, 50, '#dcecff', .62, 2)
    bird(s, 800, 34, 640, 18)
    c, pc = crest(1600, 652, 20, 5, 12, 720); s.put(c, 'front', r=16, lift=14); digits(s, pc, 54, 72, '#d6e6ff', .8, 5)
    # the spray: every digit has room
    r = random.Random(5); put = []
    while len(put) < 15:
        u = r.random(); x = 1420 + 150 * u ** .8 + r.uniform(-30, 30); y = 470 - 400 * u + r.uniform(-50, 50); z = r.uniform(30, 64) * (1.1 - .55 * u)
        if x > 1575 or y < 40 or any(math.dist((x, y), q[:2]) < (z + q[2]) * .52 for q in put): continue
        put.append((x, y, z)); s.put(BODONI.glyph(r.choice('01'), x, y, z, r.uniform(-24, 20), .12, True)[0], 'spray', r=3, lift=4)
    words(s, BODONI, 'Surfbird', 84, 340, 150, '#f8f6ef', shade=True)
    words(s, SANS, 'Read the web.', 92, 404, 31, '#e6f2f3'); words(s, SANS, 'The browser of Tailorbird OS.', 92, 446, 25, '#c3dade')
    save(s, '../surfbird/banner.svg')
    s = Svg('Surfbird', (0, 0, 480, 300), 'The picture for the window about Surfbird. Written by make/scenes.py', dict(P, sky=('#0e2740', '#1b5568', '#2f8a8c', (150, 0, 210, 240)), glow=('#ffe2a088', '#ffb86a33', '#ffb86a00', (344, 140, 190)), sun=('#ffe9b0', '#f3a24e', (300, 60, 360, 210)), back=('#2c7ab8', '#163f86', (0, 180, 20, 300)), front=('#214db4', '#0b1f63', (0, 220, 20, 300)), spray=('#ffffff', '#8fc0f4', (20, 20, 160, 180))))
    s.put('M 0 0 L 480 0 L 480 300 L 0 300 Z', 'sky'); s.put('M 0 0 L 480 0 L 480 300 L 0 300 Z', 'glow'); s.put(circle(120, 120, 78), 'sun', op=.3); globe(s, 120, 120, 78, 1.6, '#ffe9b8', .55)
    a, pa = crest(480, 192, 6, 5, 4, 300); s.put(a, 'back', r=4, lift=3); digits(s, pa, 13, 13, '#cfe9ff', .5, 1)
    c, pc = crest(480, 224, 7, 4, 9, 300); s.put(c, 'front', r=6, lift=4); digits(s, pc, 66, 20, '#9fc0f4', .35, 5)
    bird(s, 204, 4, 268, 6); words(s, BODONI, 'Surfbird', 20, 276, 50, '#f8f6ef')
    save(s, '../surfbird/about.svg')

# ---- Macaw: three feathers of paint, and the lines of text they come from
TEXT = ['new 1024 1024 none', 'layer new Wing', 'path "M 396 500 C 414 424 458 370 522 370" #d7263d', 'ramp 430 380 620 570 inside #f55f56 #b0182f', 'enamel 18 100', 'layer new Coverts', 'path "M 400 476 C 500 464 612 492 678 532" #f2b01c', 'brush round 40 soft 20', 'layer new Flight', 'smooth 474 622 452 690 400 764 300 846 #2f7fe0', 'light 4 -2', 'save rodrick.ora']
def macaw():
    P = {'sky': ('#164450', '#071a26', (100, 0, 1100, 900)), 'glow': ('#f2c14e4c', '#5fae6a26', '#5fae6a00', (1130, 330, 560)), 'red': ('#ff6b58', '#b3132b', (0, 40, 40, 240)), 'gold': ('#ffe05a', '#e8910f', (0, 140, 40, 320)), 'blue': ('#4fa6fb', '#1746a8', (0, 230, 40, 420)), 'bark': ('#a87c5c', '#4a3023', (900, 610, 940, 700)),
         'leaf': ('#58c06c', '#1c6a41', (1300, 60, 1600, 420)), 'leaf2': ('#2f8a58', '#114a35', (1300, 260, 1600, 640))}
    s = Svg('Macaw', (0, 0, 1600, 720), 'The banner of Macaw. Written by make/scenes.py', P)
    s.put('M 0 0 L 1600 0 L 1600 720 L 0 720 Z', 'sky')
    for i, t in enumerate(TEXT): words(s, MONO, t, 716 + (i % 3) * 14, 66 + i * 52, 22, '#8fd0c8', .20)
    s.put('M 0 0 L 1600 0 L 1600 720 L 0 720 Z', 'glow')
    for b, t, w, c, k, v in (((-260, 192), (520, 256), 78, 'blue', 60, '#0f327c'), ((-260, 114), (584, 154), 82, 'gold', 60, '#a65f04'), ((-260, 30), (648, 44), 86, 'red', 60, '#84101f')): plume(s, b, t, w, k, c, v)
    for b, t, w, k, c in (((1610, 40), (1400, 150), 110, 12, 'leaf2'), ((1620, 170), (1380, 250), 116, 16, 'leaf'), ((1620, 330), (1420, 420), 104, 14, 'leaf2'), ((1400, 610), (1540, 706), 88, 10, 'leaf'), ((1360, 606), (1290, 716), 74, 8, 'leaf2'), ((930, 640), (820, 712), 60, 8, 'leaf')): d, v = leaf(b, t, w, k); s.put(d, c, r=18, lift=12); s.ink(v, 5, '#0f4a30', .55)
    s.put('M 890 640 C 1000 606 1100 612 1220 600 C 1350 586 1480 606 1620 566 L 1620 606 C 1480 644 1350 622 1220 636 C 1100 648 1000 646 896 666 C 884 660 882 646 890 640 Z', 'bark', r=14, lift=10)
    bird(s, 790, 34, 644, 18)
    words(s, BODONI, 'Macaw', 84, 470, 160, '#f8f6ef', shade=True); words(s, SANS, 'A picture editor in which everything', 92, 534, 29, '#dbe9ec'); words(s, SANS, 'is a line of text.', 92, 572, 29, '#dbe9ec'); words(s, SANS, 'Written in Canary and Humboldt.', 92, 620, 23, '#a9c3cb')
    save(s, '../macaw/banner.svg')
    s = Svg('Macaw', (0, 0, 480, 300), 'The picture for the window about Macaw. Written by make/scenes.py', dict(P, sky=('#164450', '#071a26', (30, 0, 330, 380)), glow=('#f2c14e4c', '#5fae6a26', '#5fae6a00', (340, 130, 210)), red=('#ff6b58', '#b3132b', (0, 20, 10, 60)), gold=('#ffe05a', '#e8910f', (0, 50, 10, 95)), blue=('#4fa6fb', '#1746a8', (0, 80, 10, 128))))
    s.put('M 0 0 L 480 0 L 480 300 L 0 300 Z', 'sky')
    for i, t in enumerate(TEXT[:9]): words(s, MONO, t, 168 + (i % 3) * 5, 26 + i * 24, 10, '#7fb4c4', .22)
    s.put('M 0 0 L 480 0 L 480 300 L 0 300 Z', 'glow')
    for b, t, w, c, k, v in (((-90, 94), (170, 112), 28, 'blue', 18, '#0f327c'), ((-90, 60), (196, 76), 29, 'gold', 18, '#a65f04'), ((-90, 26), (222, 36), 30, 'red', 18, '#84101f')): plume(s, b, t, w, k, c, v, .36)
    bird(s, 222, 4, 248, 6); words(s, BODONI, 'Macaw', 20, 276, 56, '#f8f6ef')
    save(s, '../macaw/about.svg')
mockingbird(); surfbird(); macaw()
