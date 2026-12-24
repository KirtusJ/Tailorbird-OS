#!/usr/bin/env python3
"""Taylor at work: her emblem (design/render.py) taken apart into pieces that move, in the same raised enamel, with the helmet, the lamp and the
hammer that she wears inside of the system only. A tool for whoever draws; the system uses the pictures it writes.
usage: taylor.py LibreBodoni-Regular.ttf            needs numpy, opencv-python-headless and cairocffi"""
import math, os, re, sys
import cairocffi as cairo, cv2, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = HERE + '/../taylor/'; sys.path.insert(0, HERE + '/../../design')
sys.dont_write_bytecode = True
import render
INK = dict(render.INK, **{'hat': ((0xff, 0xdc, 0x58), (0xe8, 0xa4, 0x14)), 'brim': ((0xff, 0xcc, 0x3c), (0xc8, 0x84, 0x10)), 'lamp': ((0xff, 0xff, 0xf0), (0xff, 0xf0, 0xb0)), 'steel': ((0xc8, 0xd6, 0xe0), (0x78, 0x8e, 0xa0)),
    'wood': ((0xc8, 0x90, 0x5c), (0x86, 0x54, 0x30)), 'bark': ((0x9c, 0x6c, 0x48), (0x5c, 0x3a, 0x26)), 'foot': ((0xf0, 0xb4, 0x84), (0xc4, 0x7c, 0x50))})
# The window into the drawing: 1700 x 1275 units, and one unit is Z points while drawing
X0, Y0, UW, UH, Z = -280, -100, 1700, 1275, 1.024
W, H = round(UW * Z), round(UH * Z)
# name of the piece: its outline, then its plates, later ones on top. A dark line and the edge of ice lie around all pieces together
def lens(x, y, a, l, w): return render_lens(x, y, a, l, w)
def render_lens(x, y, a, l, w):
    c, q = math.cos(a), math.sin(a); f = lambda u, v: '%d %d' % (round(x + u * c - v * q), round(y + u * q + v * c)); h = l / 2
    return f'M {f(-h, 0)} C {f(-h * .6, -w)} {f(h * .6, -w)} {f(h, 0)} C {f(h * .6, w)} {f(-h * .6, w)} {f(-h, 0)} Z'
SEAM = [(624, 508, 1.75), (601, 588, 2.05), (552, 657, 2.45), (478, 712, 2.75), (394, 748, 2.95)]
PIECES = {
 'branch': ('M -190 962 C 120 1010 520 960 900 975 C 1060 980 1180 955 1290 930 C 1312 926 1316 958 1294 964 C 1190 1000 1060 1026 900 1022 C 560 1012 180 1060 -190 1010 C -214 1004 -214 966 -190 962 Z',
   [('bark', None), ('wood', 'M -190 962 C 120 1010 520 960 900 975 C 1060 980 1180 955 1290 930 L 1290 944 C 1180 976 1040 1000 880 994 C 560 984 180 1030 -190 988 Z')]),
 'twig': ('M 1010 972 C 1050 930 1090 900 1150 880 C 1160 878 1166 892 1156 898 C 1110 920 1080 950 1058 982 Z', [('bark', None)]),
 'leaf': ('M 1140 886 C 1160 820 1230 780 1320 790 C 1310 860 1240 910 1140 886 Z', [('leaf', None), ('moss', 'M 1140 886 C 1200 860 1260 830 1320 790 C 1310 860 1240 910 1140 886 Z')]),
 'legs': ('M 478 840 L 508 840 L 500 930 L 548 958 L 546 972 L 440 972 L 440 958 L 470 936 Z M 590 830 L 620 822 L 632 926 L 680 958 L 678 972 L 572 972 L 572 958 L 602 934 Z', [('foot', None)]),
 'tail': ('M 112 140 C 106 112 134 90 166 86 C 200 82 226 98 232 128 C 262 250 322 372 402 450 L 440 560 L 320 700 L 252 604 C 180 460 132 304 112 140 Z',
   [('moss', None), ('leaf', 'M 176 60 L 300 60 L 440 470 L 360 600 C 262 420 206 250 176 60 Z'), ('line', 'M 164 60 L 184 60 C 214 250 270 420 360 580 L 344 588 C 250 420 194 250 164 60 Z')]),
 'far': ('M 730 470 C 800 440 900 452 970 494 C 990 510 984 540 962 548 C 880 580 780 580 720 556 Z', [('moss', None), ('deep', 'M 730 530 C 820 548 900 540 976 516 L 984 540 L 962 548 C 880 580 780 580 720 556 Z')]),
 'handle': ('M 860 500 L 1190 500 C 1204 500 1204 536 1190 536 L 860 536 C 846 536 846 500 860 500 Z', [('wood', None)]),
 'iron': ('M 1168 412 L 1262 412 C 1274 412 1280 420 1280 430 L 1280 604 C 1280 616 1274 622 1262 622 L 1168 622 C 1156 622 1150 616 1150 604 L 1150 430 C 1150 420 1156 412 1168 412 Z',
   [('steel', None), ('line', 'M 1140 468 L 1290 468 L 1290 480 L 1140 480 Z'), ('line', 'M 1140 556 L 1290 556 L 1290 568 L 1140 568 Z')]),
 'torso': ('M 372 480 C 440 440 500 410 528 350 C 640 300 780 300 806 344 C 824 404 836 470 826 544 C 804 704 694 828 544 868 C 430 896 330 862 280 780 C 240 712 246 650 252 604 C 280 560 330 510 372 480 Z',
   [('cream', None), ('buff', 'M 806 338 C 826 410 838 480 826 556 C 800 704 694 828 544 868 C 430 896 330 862 290 800 C 420 838 560 812 660 730 C 760 640 802 500 776 344 Z'),
    ('line', 'M 520 330 C 596 350 640 400 632 470 C 612 590 520 690 400 720 L 250 740 L 230 590 L 400 440 Z'), ('leaf', 'M 470 330 L 520 344 C 588 362 622 404 612 460 C 560 470 450 520 330 600 L 252 640 L 236 596 L 400 440 Z')]),
 'head': ('M 516 372 C 532 244 594 174 678 174 C 742 174 788 206 808 268 C 858 276 902 300 936 344 C 894 340 850 340 806 344 C 812 400 740 440 660 436 C 600 430 540 410 516 372 Z',
   [('cream', None), ('line', 'M 840 300 L 806 246 C 760 220 712 222 668 250 C 620 282 586 340 516 390 L 440 420 L 560 120 L 840 120 Z'), ('rust', 'M 830 262 L 800 234 C 752 204 700 206 656 234 C 606 268 572 322 516 362 L 440 400 L 560 120 L 830 120 Z'),
    ('line', 'M 784 232 L 970 270 L 970 380 L 800 380 C 772 340 768 280 784 232 Z'), ('bill', 'M 800 240 L 960 260 L 960 370 C 910 332 860 318 792 318 C 788 292 790 266 800 240 Z'), ('horn', 'M 793 331 C 846 331 884 338 930 356 L 930 380 L 800 380 Z')]),
 'eye': (None, [('white', (716, 286, 37)), ('pupil', (719, 286, 28)), ('white', (729, 276, 9))]),
 'shut': (None, [('line', 'M 676 280 C 690 312 742 312 756 280 L 768 286 C 750 330 682 330 664 286 Z')]),
 'dome': ('M 530 256 C 524 150 590 84 680 84 C 770 84 824 140 828 214 Z', [('hat', None), ('brim', 'M 540 262 C 534 160 580 100 640 88 C 596 130 578 190 584 258 Z'), ('line', 'M 668 70 L 690 70 L 700 230 L 684 232 Z')]),
 'brim': ('M 498 262 C 600 216 740 196 880 206 C 902 210 900 236 880 238 C 750 236 620 250 516 288 C 494 292 482 270 498 262 Z', [('hat', None), ('brim', 'M 498 280 C 620 238 740 222 900 224 L 880 238 C 750 236 620 250 516 288 Z')]),
 'lamp': (None, [('line', (806, 156, 46)), ('steel', (806, 156, 38)), ('lamp', (810, 156, 24))]),
 'wing': ('M 600 408 C 664 452 672 540 622 616 C 560 706 440 764 300 772 C 262 770 240 740 262 710 C 320 640 380 560 430 480 C 480 410 550 384 600 408 Z',
   [('line', None), ('moss', 'M 586 428 C 640 466 646 536 604 600 C 548 684 436 738 304 748 C 284 746 276 734 288 718 C 340 652 398 574 446 498 C 490 432 546 408 586 428 Z'),
    ('deep', 'M 604 520 C 604 556 596 582 580 606 C 520 690 420 738 304 748 C 284 746 276 734 288 718 L 316 682 C 440 680 560 630 604 520 Z')]),
 'seam': (None, [('line', lens(x, y, a + 0, 100, 21)) for x, y, a in [(p[0] + 8, p[1], p[2] - 1.45) for p in SEAM]] + [('thread', lens(x, y, a, 80, 12)) for x, y, a in [(p[0] + 8, p[1], p[2] - 1.45) for p in SEAM]]),
}
# A wing that is open, for flying: the feathers point away from the shoulder at 560 450
def open_wing(a):
    tips = [(-1.0, 560), (-.72, 640), (-.44, 640), (-.16, 560), (.12, 430)]; plates = []; out = []
    for k, (b, l) in enumerate(tips):
        t = a + b * .62; out.append((lens(560 + math.cos(t) * l / 2, 450 + math.sin(t) * l / 2, t, l, 78), 'moss' if k % 2 else 'leaf'))
    return out
PIVOT = {'head': (600, 380), 'tail': (340, 580), 'arm': (770, 515), 'wing': (580, 440), 'all': (520, 700)}
GROUP = {'eye': 'head', 'shut': 'head', 'dome': 'head', 'brim': 'head', 'lamp': 'head', 'far': 'arm', 'handle': 'arm', 'iron': 'arm'}
ORDER = ['branch', 'twig', 'leaf', 'legs', 'tail', 'handle', 'iron', 'far', 'torso', 'head', 'eye', 'shut', 'dome', 'brim', 'lamp', 'wing', 'seam']

def matrix(name, m):
    """first the piece about its own place, then all of her"""
    r = np.eye(3)
    if name in ('branch', 'twig', 'leaf'): return r
    for g in (GROUP.get(name, name), 'all'):
        if g not in m or (g == 'all' and name == 'legs' and 'stand' in m): continue
        a, dx, dy = m[g]; a = math.radians(a); px, py = PIVOT.get(g, (0, 0)); c, s = math.cos(a), math.sin(a)
        r = np.array([[c, -s, px - c * px + s * py + dx], [s, c, py - s * px - c * py + dy], [0, 0, 1]]) @ r
    return r
def plates(m, leave, wing):
    s = cairo.ImageSurface(cairo.FORMAT_A8, W, H); c = cairo.Context(s); c.set_antialias(cairo.ANTIALIAS_NONE); c.set_operator(cairo.OPERATOR_SOURCE); c.set_miter_limit(4.5); names = [None]
    def ink(k):
        if k in ('cream', 'line', 'ice') and k in names: c.set_source_rgba(0, 0, 0, names.index(k) / 255); return
        names.append(k); c.set_source_rgba(0, 0, 0, (len(names) - 1) / 255)
    def place(n):
        a = matrix(n, m); c.set_matrix(cairo.Matrix(Z * a[0, 0], Z * a[1, 0], Z * a[0, 1], Z * a[1, 1], Z * (a[0, 2] - X0), Z * (a[1, 2] - Y0)))
    def draw(p):
        if isinstance(p, tuple): c.new_sub_path(); c.arc(*p, 0, 7)
        else: render.trace(c, p)
    parts = [(n, *PIECES[n]) for n in ORDER if n not in leave]
    if wing is not None:
        at = [n for n, *_ in parts].index('torso') + 1 + (wing[0] == 'near') * 0; extra = [('wing', p, [('line', None), (k, None)]) for p, k in open_wing(wing[1])]
        i = [n for n, *_ in parts].index('lamp') + 1 if 'lamp' in [n for n, *_ in parts] else len(parts); parts[i:i] = extra
    for k, w in (('ice', 50), ('line', 29)):
        ink(k)
        for n, o, pl in parts:
            for p in ([o] if o else [q[1] for q in pl if n == 'lamp']):
                place(n); c.new_path(); draw(p); c.fill_preserve(); c.set_line_width(2 * w * (.8 if n in ('legs', 'branch', 'twig') else 1)); c.stroke()
    for n, o, pl in parts:
        place(n); c.save()
        if o:
            if n in ('far', 'brim', 'iron', 'handle') or n == 'wing' and wing is not None:
                ink('line'); c.new_path(); draw(o); c.set_line_width(40); c.stroke()
            c.new_path(); draw(o); c.clip()
        for k, p in pl:
            if p is None and k == 'line' and wing is not None: continue
            ink(k); c.new_path(); draw(o if p is None else p); c.fill()
        c.restore()
    s.flush(); return np.frombuffer(s.get_data(), np.uint8).reshape(H, s.get_stride())[:, :W].copy(), names
def picture(m, leave=(), wing=None):
    """the enamel of design/render.py: rounded edges, light from above left"""
    ids, names = plates(m, leave, wing); used = [i for i in range(1, len(names)) if (ids == i).any()]
    d = np.zeros((H, W), np.float32)
    for i in used:
        ys, xs = np.where(ids == i); a, b, e, f = max(ys.min() - 2, 0), ys.max() + 3, max(xs.min() - 2, 0), xs.max() + 3
        q = cv2.copyMakeBorder((ids[a:b, e:f] == i).astype(np.uint8), 1, 1, 1, 1, cv2.BORDER_CONSTANT); t = cv2.distanceTransform(q, cv2.DIST_L2, 5)[1:-1, 1:-1]; d[a:b, e:f] = np.maximum(d[a:b, e:f], t)
    d = np.minimum(d * 1.5, 48); h = d * (96 - d) / 2304 * 6.8
    gy, gx = np.gradient(h); light = ((.72 + gx * .42 + gy * .55) / np.sqrt(gx * gx + gy * gy + 1) / .72).astype(np.float32); soft = np.zeros_like(light)
    for i in used:
        k = (ids == i).astype(np.float32); n = cv2.GaussianBlur(light * k, (0, 0), 1.9); w = cv2.GaussianBlur(k, (0, 0), 1.9); soft = np.where(k > 0, n / np.maximum(w, 1e-6), soft)
    y, x = np.mgrid[0:H, 0:W]; ramp = np.clip((2 * (y / Z + Y0) + x / Z + X0) / 3000, 0, 1)[..., None]; out = np.zeros((H, W, 4), np.float32)
    for i in used:
        a, b = (np.array(v, float) for v in INK[names[i]]); base = a * (1 - ramp) + b * ramp; q = 1 + (soft - 1)[..., None] * (.30 if names[i] in ('line', 'pupil') else .58)
        out = np.where((ids == i)[..., None], np.concatenate([np.clip(base * q + np.maximum(q - 1.012, 0) * (255 - base) * .62, 0, 255), np.full((H, W, 1), 255.)], 2), out).astype(np.float32)
    out[..., :3] *= out[..., 3:] / 255; return out
def small(p, w, h):
    q = cv2.resize(p, (w, h), interpolation=cv2.INTER_AREA); a = q[..., 3:]; q[..., :3] = np.where(a > 0, q[..., :3] * 255 / np.maximum(a, 1e-3), 0); return q.clip(0, 255).round().astype(np.uint8)

M = lambda a=0, x=0, y=0: (a, x, y)
SIT = ('shut',)
BLINK = ('eye',)
DOWN = M(72)            # the hammer rests on the ground beside her
FRAMES = {
 'rest0': ({'arm': DOWN}, SIT), 'rest1': ({'arm': DOWN, 'head': M(0, 0, 9), 'torso': M(0, 0, 2)}, SIT), 'rest2': ({'arm': DOWN}, BLINK), 'rest3': ({'arm': DOWN, 'head': M(-8), 'tail': M(6)}, SIT),
 'work0': ({'arm': M(-24), 'head': M(-3)}, SIT), 'work1': ({'arm': M(-52), 'head': M(-7), 'tail': M(-5)}, SIT), 'work2': ({'arm': M(6), 'head': M(3, 4, 4)}, SIT), 'work3': ({'arm': M(38), 'head': M(6, 8, 10), 'tail': M(7)}, BLINK),
 'wait0': ({'arm': DOWN, 'head': M(-13)}, SIT), 'wait1': ({'arm': DOWN, 'head': M(-16), 'tail': M(8)}, SIT),
 'done0': ({'arm': M(-58), 'tail': M(-6)}, SIT), 'done1': ({'arm': M(-60), 'tail': M(9), 'head': M(-5), 'all': M(0, 0, -48)}, BLINK),
 'stop0': ({'arm': DOWN, 'head': M(7, 0, 12), 'tail': M(-20)}, BLINK)}
def save(q, n):
    """what lib/sprite.txt reads: TP01, width, height, then blue, green, red and how much is seen, packed"""
    import struct, zlib
    h, w = q.shape[:2]; open(OUT + n + '.sprite', 'wb').write(b'TP01' + struct.pack('<II', w, h) + zlib.compress(np.ascontiguousarray(q[..., [2, 1, 0, 3]]).tobytes(), 9))
def word(name, high):
    """the name in the letters of the wordmark, near white, for dark grounds. Needs the font as an argument"""
    import tempfile
    d = np.array(render.wordmark(np.zeros((512, 512, 4), np.uint8), sys.argv[1], True, name)).astype(np.float32)
    e = np.array(render.wordmark(np.zeros((512, 512, 4), np.uint8), sys.argv[1], True, ' ')).astype(np.float32)
    a = ((d - e)[..., 0] / (0xf8 - e[..., 0])).clip(0, 1); xs = np.where(a.max(0) > .5)[0]; a = a[64:252, xs.min() - 4:xs.max() + 5]
    q = np.concatenate([np.ones((*a.shape, 3), np.float32) * (0xf8, 0xf6, 0xef) * a[..., None], a[..., None] * 255], 2).astype(np.float32)
    save(small(q, round(a.shape[1] * high / a.shape[0]), high), 'name')
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); home = ('branch', 'twig', 'leaf'); flip = lambda q: q[:, ::-1]
    for n, (m, leave) in FRAMES.items(): save(flip(small(picture(m, leave), 277, 208)), n)
    save(flip(small(picture({}, tuple(n for n in ORDER if n not in home)), 277, 208)), 'away')
    fly = lambda dy: {'all': M(-6, 0, dy), 'tail': M(-44), 'arm': M(34), 'head': M(6)}; air = home + ('shut', 'legs', 'wing', 'seam')
    o = [picture(fly(30), air, ('near', -2.25)), picture(fly(0), air, ('near', -2.95)), picture(fly(-30), air, ('near', 2.35)), picture(fly(0), air, ('near', -2.95))]
    o += [picture(FRAMES[a][0], FRAMES[a][1] + home) for a in 'rest0 rest1 rest2 rest3 work0 work1 work2 work3 wait0 wait1 done0 done1 stop0'.split()]
    o += [picture({'arm': DOWN, 'head': M(16, 10, 40), 'tail': M(-34)}, BLINK + home), picture({'arm': M(-10), 'head': M(3), 'tail': M(8)}, SIT + home), picture({'arm': M(4), 'head': M(7)}, SIT + home)]
    save(np.concatenate([flip(small(p, 144, 108)) for p in o], 0), 'out')
    # the emblem itself, for the bar and for the list of programs
    e = cv2.cvtColor(cv2.imread(HERE + '/../../design/mascot.png', cv2.IMREAD_UNCHANGED), cv2.COLOR_BGRA2RGBA).astype(np.float32); e[..., :3] *= e[..., 3:] / 255
    for n, z in (('mark24', 26), ('mark44', 44), ('mark96', 96)): save(small(e, z, z), n)
    word('Tailorbird', 34)
