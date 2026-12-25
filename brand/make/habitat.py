#!/usr/bin/env python3
"""The desktop background of Tailorbird OS: where the common tailorbird lives, by day and by night. brand/tailorbird/habitat.md says what is true in it.
Everything is drawn here from numbers, at full size, and comes out the same every time.
usage: habitat.py day|night OUT.png [--width 3840] [--no-mine] [--jpeg OUT.jpg]        needs numpy, pillow, shapely, opencv-python-headless and cairocffi"""
import math, sys
import cairocffi as cairo, cv2, numpy as np
from PIL import Image
from shapely.geometry import Polygon
W0, H0 = 3840, 2400
arg = lambda k, d=None: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
if len(sys.argv) < 3: sys.exit(__doc__)
NIGHT = sys.argv[1] == 'night'; MINE = '--no-mine' not in sys.argv; W = int(arg('--width', W0)); Z = W / W0; H = round(H0 * Z)
pick = lambda day, night: night if NIGHT else day
def rgb(c): return np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)], np.float32)
def blend(a, b, t): return '#%02x%02x%02x' % tuple(int(round(v)) for v in rgb(a) * (1 - t) + rgb(b) * t)
Y, X = np.mgrid[0:H, 0:W].astype(np.float32); X = (X + .5) / Z; Y = (Y + .5) / Z
out = np.zeros((H, W, 3), np.float32)

# ---- Tools
def mask(draw):
    s = cairo.ImageSurface(cairo.FORMAT_A8, W, H); c = cairo.Context(s); c.set_antialias(cairo.ANTIALIAS_BEST); c.scale(Z); c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_line_cap(cairo.LINE_CAP_ROUND); draw(c); s.flush()
    return np.frombuffer(s.get_data(), np.uint8).reshape(H, -1)[:, :W].astype(np.float32) / 255
def down(a, b, y0, y1, bend=1.):
    """a colour that changes from a at height y0 to b at y1"""
    t = np.clip((Y[:, :1] - y0) / (y1 - y0), 0, 1) ** bend; return (rgb(a) * (1 - t) + rgb(b) * t)[:, None, :]
def lay(m, colour, op=1.):
    global out
    c = rgb(colour)[None, None] if isinstance(colour, str) else colour
    m = (m * op)[..., None]; out *= 1 - m; out += m * c
def glow(x, y, r, colour, op, flat=1.):
    d = np.hypot(X - x, (Y - y) / flat) / r; lay(np.clip(1 - d, 0, 1) ** 2 * op, colour)
class Chance(np.random.RandomState): pass
def wave(xs, seed, longest, high, n=5, rough=.48):
    """a line of hills: waves of chance, each shorter and lower than the one before"""
    v = np.zeros_like(xs, float); r = Chance(seed); a = 1.; tot = 0
    for i in range(n):
        k = r.rand(int((W0 + 800) / longest) + 6); p = (xs + 400) / longest; j = p.astype(int); t = p - j; t = t * t * t * (t * (6 * t - 15) + 10); v += (k[j] * (1 - t) + k[j + 1] * t) * a; tot += a; a *= rough; longest *= .46
    return v / tot * high
XS = np.arange(-40, W0 + 44, 4.)
def under(c, ys):
    c.move_to(XS[0], H0 + 40)
    for x, y in zip(XS, ys): c.line_to(x, y)
    c.line_to(XS[-1], H0 + 40); c.close_path()
def crowns(c, ys, seed, small, large, every, sink=.35, where=lambda x: 1.):
    """the tops of trees along a line"""
    r = Chance(seed); x = -40.
    while x < W0 + 40:
        k = r.uniform(small, large) * where(x)
        if k > 2:
            y = np.interp(x, XS, ys) + k * sink
            for dx, dy, q in ((0, 0, 1), (-.62, .28, .66), (.6, .3, .7), (-.22, -.34, .58), (.28, -.26, .6)): c.new_sub_path(); c.save(); c.translate(x + dx * k, y + dy * k); c.scale(1, .86); c.arc(0, 0, k * q, 0, 7); c.restore()
        x += max(k, small) * every * r.uniform(.7, 1.3)
def curve(p, n_=24):
    o = []
    for i in range(n_ + 1):
        q = list(p); t = i / n_
        while len(q) > 1: q = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for a, b in zip(q, q[1:])]
        o.append(q[0])
    return o
def line(c, pts):
    c.move_to(*pts[0])
    for p in pts[1:]: c.line_to(*p)
def palmyra(c, x, y, high, lean=0., seed=1, r0=None):
    """a palmyra palm, Borassus flabellifer: a bare stem and a round head of stiff fans"""
    r = Chance(seed); top = (x + lean * high, y - high); w = high * .022; p = curve([(x, y), (x + lean * high * .2, y - high * .5), top], 14)
    for i, (a, b) in enumerate(zip(p, p[1:])): c.set_line_width(w * (1.5 - .5 * i / 14)); c.move_to(*a); c.line_to(*b); c.stroke()
    R = r0 or high * .17
    for i in range(26):
        a = math.radians(i * 360 / 26 + r.uniform(-6, 6)); low_ = math.sin(a) > .35; l = R * r.uniform(.86, 1.1) * (.72 if low_ else 1); hx, hy = top[0] + math.cos(a) * l * .55, top[1] + math.sin(a) * l * .52; c.set_line_width(w * .3); c.move_to(*top); c.line_to(hx, hy); c.stroke(); n_ = 5; c.move_to(hx - math.cos(a) * l * .06, hy - math.sin(a) * l * .06)
        for k in range(-n_, n_ + 1): g = a + k * .19; q = l * .60 * (1 - abs(k) * .045); c.line_to(hx + math.cos(g) * q, hy + math.sin(g) * q); c.line_to(hx + math.cos(g + .095) * q * .72, hy + math.sin(g + .095) * q * .72)
        c.close_path(); c.fill()
    c.new_sub_path(); c.arc(*top, R * .62, 0, 7); c.fill()
def bamboo(c, x, y, high, seed, n_=17, spread=.42):
    """a clump of bamboo: many stems from one place, that bend outwards under the weight of their leaves"""
    r = Chance(seed)
    for i in range(n_):
        u = (i + .5) / n_ * 2 - 1 + r.uniform(-.06, .06); h = high * r.uniform(.82, 1.05) * (1 - abs(u) * .30); foot = x + u * high * .13; p = curve([(foot, y + 8), (foot + u * high * .04, y - h * .60), (foot + u * high * spread * .55, y - h * 1.04), (foot + u * high * spread * 1.15, y - h * .84)], 30); w = high * .010
        for j, (a, b) in enumerate(zip(p, p[1:])): c.set_line_width(max(w * (1 - j / 34), .8)); c.move_to(*a); c.line_to(*b); c.stroke()
        for j in range(7, 31):
            for k in range(4):
                q = p[j]; a = math.radians(r.choice([20, 160]) + r.uniform(-10, 60) * (1 if r.rand() < .5 else 1)); a = math.radians(r.uniform(8, 172)); l = high * r.uniform(.045, .085) * (.7 + .3 * j / 30); e = (q[0] + math.cos(a) * l, q[1] + math.sin(a) * l * .8); nx, ny = -math.sin(a) * l * .10, math.cos(a) * l * .10; m = ((q[0] + e[0]) / 2, (q[1] + e[1]) / 2)
                c.move_to(*q); c.curve_to(m[0] + nx, m[1] + ny, m[0] + nx, m[1] + ny, *e); c.curve_to(m[0] - nx, m[1] - ny, m[0] - nx, m[1] - ny, *q); c.fill()
def tree(c, x, y, r_, seed):
    """a round, wide tree, as a mango stands beside a field"""
    r = Chance(seed); c.set_line_width(r_ * .15); c.move_to(x, y); c.line_to(x + r_ * .03, y - r_ * .6); c.stroke(); c.set_line_width(r_ * .08)
    for s_ in (-1, 1): c.move_to(x, y - r_ * .32); c.line_to(x + s_ * r_ * .5, y - r_ * .78); c.stroke()
    for i in range(34):
        a, d = r.uniform(0, 6.28), math.sqrt(r.rand()); ex, ey = x + math.cos(a) * d * r_ * 1.02, y - r_ * 1.02 + math.sin(a) * d * r_ * (.52 if math.sin(a) < 0 else .30); c.new_sub_path(); c.save(); c.translate(ex, ey); c.scale(1, .8); c.arc(0, 0, r_ * r.uniform(.17, .32), 0, 7); c.restore()
    c.fill()

# ---- Sky
haze = pick('#f8ecd2', '#35586a'); top = pick('#bcd9df', '#081624'); mid = pick('#e3ece4', '#16334a')
t = np.clip(Y / 1300, 0, 1)[..., None]; out[:] = np.where(t < .55, rgb(top) + (rgb(mid) - rgb(top)) * (t / .55) ** 1.05, rgb(mid) + (rgb(haze) - rgb(mid)) * np.clip((t - .55) / .45, 0, 1) ** 1.15)
if NIGHT:
    r = Chance(5)
    def stars(c):
        for i in range(330): x, y = r.uniform(0, W0), r.uniform(60, 1050) ; k = r.rand() ** 5; c.set_source_rgba(0, 0, 0, (.20 + .6 * k) * (1 - y / 1250)); c.arc(x, y, 1.5 + 2.2 * k, 0, 7); c.fill()
    lay(mask(stars), '#e6eef2')
    glow(2700, 620, 900, '#7fa9b8', .30); glow(2700, 620, 260, '#dfe9e2', .28); moon = mask(lambda c: (c.arc(2700, 620, 84, 0, 7), c.fill())); lay(moon, '#e3e7da')
    seas = cv2.GaussianBlur(mask(lambda c: [(c.save(), c.translate(x, y), c.scale(q, q * .72), c.arc(0, 0, 1, 0, 7), c.restore(), c.fill()) for x, y, q in ((2674, 590, 30), (2712, 604, 22), (2662, 632, 24), (2738, 640, 17), (2700, 650, 14))]), (0, 0), 6 * Z); lay(seas * moon, '#cdd5cc', .6)
else:
    glow(2560, 1080, 1500, '#ffe9bd', .75, .8); glow(2560, 1080, 420, '#fff6dc', .8); lay(mask(lambda c: (c.arc(2560, 1070, 104, 0, 7), c.fill())), '#fffaea')

# ---- Hills, each nearer than the last. In the valleys between them lies haze
R = [pick(a, b) for a, b in (('#d5e2dc', '#284a5d'), ('#bfd5cf', '#203f52'), ('#a3c3bb', '#193547'), ('#82aaa0', '#132b3b'))]
xs = XS; peak = lambda x0, w, h: h * np.exp(-((xs - x0) / w) ** 2)
r1 = 1240 - wave(xs, 21, 1500, 190) - peak(1500, 420, 130) - peak(1220, 260, 50); r2 = 1330 - wave(xs, 34, 1150, 200) - peak(3300, 620, 90); r3 = 1450 - wave(xs, 47, 900, 190) - peak(560, 560, 70); r4 = 1560 - wave(xs, 60, 760, 170) - peak(3700, 700, 60)
def hill(ys, k, trees=None, depth=420):
    def d(c): under(c, ys); c.fill(); (trees and (crowns(c, ys, *trees), c.fill()))
    m = mask(d); y0 = float(ys.min()); lay(m, down(R[k], blend(R[k], haze, pick(.62, .34)), y0 + 60, y0 + depth))
    return m
hill(r1, 0); hill(r2, 1, (3, 5, 11, 1.1)); 
# the mine: the frame over a shaft, with its wheels, and the house of the winding engine. Small, far away, and whole
if MINE:
    x0 = 1010; g = float(np.interp(x0, xs, r3)) + 16; k = .84
    def works(c):
        c.translate(x0, g); c.scale(k)
        for a, b, w in (((-30, 0), (-13, -168), 7), ((30, 0), (13, -168), 7), ((13, -160), (122, 16), 7), ((-24, -56), (24, -56), 3.4), ((-19, -106), (19, -106), 3.4), ((-28, -8), (21, -56), 2.8), ((28, -8), (-21, -56), 2.8), ((-22, -56), (17, -106), 2.8), ((22, -56), (-17, -106), 2.8), ((-17, -106), (12, -152), 2.8), ((17, -106), (-12, -152), 2.8), ((-34, -168), (36, -168), 7), ((44, -104), (30, -128), 2.4), ((14, -196), (212, -52), 2.), ((-14, -200), (212, -56), 2.)): c.set_line_width(w); c.move_to(*a); c.line_to(*b); c.stroke()
        for x, y in ((-13, -192), (14, -188)):
            c.set_line_width(4.6); c.new_sub_path(); c.arc(x, y, 21, 0, 7); c.stroke(); c.set_line_width(1.7)
            for i in range(4): a = i * math.pi / 4; c.move_to(x - math.cos(a) * 20, y - math.sin(a) * 20); c.line_to(x + math.cos(a) * 20, y + math.sin(a) * 20); c.stroke()
        line(c, [(200, 90), (200, -52), (206, -52), (246, -78), (286, -52), (292, -52), (292, 90)]); c.close_path(); c.fill(); c.rectangle(296, -132, 13, 220); c.fill()
    lay(mask(works), blend(R[2], pick('#4d7a78', '#0a1826'), pick(.5, .7)))
hill(r3, 2, (4, 9, 20, 1.0))
if MINE and NIGHT:
    for x, y, q in ((x0 + 195, g - 24, .8), (x0 + 215, g - 24, .8), (x0, g - 147, .7)): glow(x, y, 46 * q, '#f2b75c', .55); lay(mask(lambda c: (c.rectangle(x - 5 * q, y - 6 * q, 10 * q, 12 * q), c.fill())), '#ffe3a4')
def far_trees(c): palmyra(c, 2350, 1500, 150, .05, 3); palmyra(c, 2410, 1510, 118, -.06, 4); palmyra(c, 330, 1500, 132, .04, 5)
lay(mask(far_trees), blend(R[2], R[3], .7))
hill(r4, 3, (5, 14, 32, .95), 360)

# ---- The valley: fields with water in them, as rice is planted
low = 1640; base = pick('#97bb97', '#183540'); water = pick('#e3ecd9', '#365a69'); greens = pick(['#a4c79a', '#90b98d', '#b4d0a0'], ['#1b3b44', '#17333d', '#1f434a'])
land = low - wave(xs, 71, 1400, 60); lay(mask(lambda c: (under(c, land), c.fill())), down(blend(base, haze, pick(.45, .25)), base, 1600, 1900))
r = Chance(12); rows = [land + 14]; step = 15.
for i in range(13): rows.append(rows[-1] + np.maximum(step * (1 + .30 * np.sin(xs / (520 + 40 * i) + i * 1.7)) + wave(xs, 80 + i, 860, step * .7) - step * .35, step * .55)); step *= 1.17
cells = []
for i in range(13):
    x = -40 - r.uniform(0, 300); wide = 150 * 1.15 ** i
    while x < W0 + 40:
        e = x + wide * r.uniform(.6, 2.2); cells.append((i, x, e, r.rand(), r.randint(3), 0, 0)); x = e
lean = {}
for i, x, e, *_ in cells: lean.setdefault((i, x), r.uniform(-1.5, 1.5)); lean.setdefault((i, e), r.uniform(-1.5, 1.5))
cells = [(i, x, e, q, g_, lean[i, x], lean[i, e]) for i, x, e, q, g_, *_ in cells]
def field(c, i, x, e, s0, s1):
    """one field between two banks of earth, with round corners"""
    h = np.interp([x, e], XS, rows[i + 1] - rows[i]); u = np.linspace(0, 1, 40); a = x + h[0] * s0 + (e - x + h[1] * s1 - h[0] * s0) * u; b = x + (e - x) * u; gap = 1.2 + i * .34; k = 3 + i * 2.2
    p = Polygon(list(zip(a, np.interp(a, XS, rows[i]))) + list(zip(b, np.interp(b, XS, rows[i + 1])))[::-1]).buffer(0).buffer(-gap - k).buffer(k, 12)
    for q in (p.geoms if hasattr(p, 'geoms') else [p]):
        if not q.is_empty: line(c, list(q.exterior.coords)); c.close_path(); c.fill()
WET = [q for q in cells if q[3] < .44]; soft = pick(.35, .2)
for kind in range(3): lay(mask(lambda c: [field(c, i, x, e, a, b) for i, x, e, q, g_, a, b in cells if (i, x, e, q, g_, a, b) not in WET and g_ == kind]), down(blend(greens[kind], haze, soft), greens[kind], 1620, 1880), pick(.85, .9))
wet = mask(lambda c: [field(c, i, x, e, a, b) for i, x, e, q, g_, a, b in WET]); near_ = np.clip((Y - 1680) / 380, 0, 1); lay(wet * (.94 - .56 * near_), down(blend(water, haze, soft), blend(water, greens[0], .25), 1620, 1960))
# what the water shows of the sky
lay(wet * np.exp(-((X - pick(2560, 2700)) / pick(620, 380)) ** 2), pick('#fff3cf', '#a9c0c2'), pick(.75, .6))
tone5 = pick('#5d8f7c', '#0f2632')
def middle(c):
    for x, y, q, s_ in ((250, 1760, 62, 1), (380, 1772, 48, 2), (1890, 1712, 30, 6), (1950, 1718, 24, 7), (700, 1706, 30, 9)): tree(c, x, y, q, s_)
    palmyra(c, 480, 1780, 250, .05, 11); palmyra(c, 566, 1772, 200, -.04, 12); palmyra(c, 2090, 1716, 128, .03, 13); bamboo(c, 118, 1790, 330, 21, 13); bamboo(c, 2400, 1748, 210, 22, 12)
lay(mask(middle), down(blend(tone5, haze, pick(.3, .12)), tone5, 1480, 1790))
if NIGHT:
    # a few houses are awake
    for x, y in ((1884, 1700), (1908, 1704), (2010, 1712), (716, 1700)): glow(x, y, 60, '#f2b75c', .5); lay(mask(lambda c: (c.rectangle(x - 5, y - 6, 10, 12), c.fill())), '#ffdf9c')

# ---- The near bank, and what grows at the edges. Only here a dark line runs around things
bank = 2110 - wave(xs, 91, 1300, 90) - 120 * np.clip((xs - 2400) / 1400, 0, 1) ** 1.4 - 110 * np.clip((900 - xs) / 900, 0, 1) ** 1.3; dark = pick('#2f6350', '#0a1c26'); darker = pick('#1f4a3e', '#07151e')
def grass(c, ys, seed, n_, a, b):
    r = Chance(seed)
    for i in range(n_):
        x = r.uniform(-30, W0 + 30); y = float(np.interp(x, XS, ys)) + 14; l = r.uniform(a, b); g_ = r.uniform(-.5, .5); w = l * .055; c.move_to(x - w, y); c.curve_to(x - w * .6, y - l * .5, x + g_ * l * .4, y - l * .8, x + g_ * l, y - l); c.curve_to(x + g_ * l * .4 + w, y - l * .7, x + w, y - l * .5, x + w, y); c.close_path()
    c.fill()
lay(mask(lambda c: (under(c, bank), c.fill(), grass(c, bank, 31, 620, 26, 84))), down(dark, darker, 2000, 2400))
bank2 = bank + 170 - 60 * np.clip((xs - 2600) / 1200, 0, 1) + wave(xs, 95, 700, 40); lay(mask(lambda c: (under(c, bank2), c.fill(), grass(c, bank2, 32, 420, 50, 150))), darker)

class Near:
    """What is near is painted by itself, with its lines, and laid over the rest"""
    def __init__(self): self.s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); self.c = c = cairo.Context(self.s); c.set_antialias(cairo.ANTIALIAS_BEST); c.scale(Z); c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_line_cap(cairo.LINE_CAP_ROUND)
    def ink(self, k, a=1.): self.c.set_source_rgba(*[v / 255 for v in rgb(k)], a)
    def shade(self, a, b, x0, y0, x1, y1):
        g_ = cairo.LinearGradient(x0, y0, x1, y1); g_.add_color_stop_rgb(0, *[v / 255 for v in rgb(a)]); g_.add_color_stop_rgb(1, *[v / 255 for v in rgb(b)]); self.c.set_source(g_)
    def done(self):
        global out
        self.s.flush(); q = np.frombuffer(self.s.get_data(), np.uint8).reshape(H, W, 4).astype(np.float32); out *= 1 - q[..., 3:] / 255; out += q[..., 2::-1]
LINE = pick('#12303a', '#040d15'); THICK = 9
G = [tuple(pick(a, b)) for a, b in ((('#a9c65a', '#6f9a3c'), ('#2d5150', '#1c3a40')), (('#7fae4e', '#4a7f38'), ('#234548', '#15303a')), (('#5f9450', '#33683a'), ('#1b3a40', '#102834')), (('#c3d774', '#8db04a'), ('#3a6260', '#25494c')))]
def banana(n_, axis, wide, tone, tears, seed, line_=THICK):
    """a leaf of a banana plant: a strong rib, and a blade that the wind has torn"""
    c = n_.c; p = curve(axis, 60); r = Chance(seed); L, Rr = [], []; cuts = {m: sorted({int(10 + 40 * (j + r.uniform(.15, .85)) / max(tears // 2, 1)) for j in range(tears // 2)}) for m in (1, -1)}
    def side(m):
        o = []; skip = 0.
        for i, (x, y) in enumerate(p):
            a, b = p[max(i - 1, 0)], p[min(i + 1, 60)]; g_ = math.atan2(b[1] - a[1], b[0] - a[0]); u = i / 60; w = wide * max(math.sin(math.pi * (u * .985 + .015) ** .72), 0) ** .66; f = (x - math.sin(g_) * w * m, y + math.cos(g_) * w * m); o.append(f)
            # a tear runs from the edge towards the rib, along a vein, and stands open
            if i in cuts[m]:
                k, s_ = r.uniform(.24, .44), r.uniform(.42, .62) * wide; v = lambda q, d: (x - math.sin(g_) * w * q * m + math.cos(g_) * d, y + math.cos(g_) * w * q * m + math.sin(g_) * d)
                o += [v(.86, -s_ * .06), v(.6, -s_ * .16), v(k, -s_ * .30), v(k + .04, -s_ * .20), v(.66, s_ * .22), v(.88, s_ * .52)]; skip = s_ * .52
            elif skip > 0: skip -= math.dist(p[i], p[max(i - 1, 0)]); o.pop()
        return o
    A, B = side(1), side(-1); a, b = tone; x0, y0 = p[0]; x1, y1 = p[-1]
    line(c, A + p[::-1][:1] + B[::-1]); c.close_path(); n_.ink(LINE); c.set_line_width(line_ * 2); c.stroke_preserve(); c.fill()
    line(c, p + A[::-1]); c.close_path(); n_.shade(a, b, x0, y0, x1, y1); c.fill(); line(c, p + B[::-1]); c.close_path(); n_.shade(blend(a, b, .55), blend(b, LINE, .22), x0, y0, x1, y1); c.fill()
    n_.ink(LINE, .16); c.set_line_width(2.4)
    for m, o in ((1, A), (-1, B)):
        for i in range(4, 58, 2):
            x, y = p[i]; f = o[min(int(i * len(o) / 61) + 1, len(o) - 1)]; c.move_to(x, y); c.line_to(x + (f[0] - x) * .82, y + (f[1] - y) * .82); c.stroke()
    n_.shade(blend(a, '#ffffff', .35), a, x0, y0, x1, y1)
    for i, (q, z) in enumerate(zip(p[:57], p[1:57])): c.set_line_width(wide * .075 * (1 - i / 66)); c.move_to(*q); c.line_to(*z); c.stroke()
def leaf(n_, b, t_, wide, tone, bend=0., line_=THICK, veins=7, dark_side=1):
    """a broad leaf with a rib and veins, as figs and teak have them"""
    c = n_.c; l = math.dist(b, t_); u, v = ((t_[0] - b[0]) / l, (t_[1] - b[1]) / l); f = lambda q, s_: (b[0] + u * q * l - v * (s_ + bend * 4 * q * (1 - q)), b[1] + v * q * l + u * (s_ + bend * 4 * q * (1 - q))); h = wide / 2
    def half(m): return curve([f(0, 0), f(.03, m * h * .95), f(.30, m * h * 1.5), f(.72, m * h * 1.05), f(.90, m * h * .10), f(1, 0)], 30)
    A, B, M = half(1), half(-1), [f(i / 20, 0) for i in range(21)]
    line(c, A + B[::-1]); c.close_path(); n_.ink(LINE); c.set_line_width(line_ * 2); c.stroke_preserve(); c.fill(); a, d = tone
    for o, k in ((A, dark_side), (B, 1 - dark_side)): line(c, M + o[::-1]); c.close_path(); n_.shade(*((blend(a, d, .6), blend(d, LINE, .25)) if k else (a, d)), *b, *t_); c.fill()
    n_.ink(blend(a, '#ffffff', pick(.45, .12)), .75); c.set_line_width(max(wide * .02, 2)); line(c, M[:-1]); c.stroke(); c.set_line_width(max(wide * .010, 1.4)); n_.ink(blend(a, '#ffffff', pick(.45, .12)), .5)
    for i in range(veins):
        q = .10 + i * .74 / veins
        for o in (A, B): e = o[min(int((q + .16) * 30), 29)]; s_ = f(q, 0); c.move_to(*s_); m = ((s_[0] + e[0]) / 2 + u * l * .02, (s_[1] + e[1]) / 2 + v * l * .02); c.curve_to(*m, *m, s_[0] + (e[0] - s_[0]) * .86, s_[1] + (e[1] - s_[1]) * .86); c.stroke()
def twig(n_, axis, w0, w1, tone, line_=THICK):
    c = n_.c; p = curve(axis, 40)
    for add, k in ((line_ * 2, None), (0, tone)):
        if k: n_.shade(*k, p[0][0], p[0][1] - 40, p[0][0], p[0][1] + 60)
        else: n_.ink(LINE)
        for i, (a, b) in enumerate(zip(p, p[1:])): c.set_line_width(w0 + (w1 - w0) * i / 40 + add); c.move_to(*a); c.line_to(*b); c.stroke()
BARK = pick(('#a88460', '#6d5038'), ('#2c3a40', '#17242b'))

N = Near()
# a banana plant at the right edge, behind the bush
banana(N, [(4010, 1980), (3820, 1330), (3640, 1010), (3300, 1000)], 118, G[1], 5, 41); banana(N, [(3990, 2060), (3960, 1500), (3860, 1080), (3700, 640)], 132, G[2], 6, 42)
banana(N, [(4020, 2320), (3820, 1960), (3700, 1700), (3860, 1330)], 120, G[1], 4, 44)
# the bush in which she builds
twig(N, [(3600, 2460), (3520, 2020), (3420, 1560), (3250, 1210)], 30, 13, BARK); twig(N, [(3448, 1700), (3300, 1610), (3060, 1566), (2716, 1600)], 17, 8, BARK); twig(N, [(3500, 1920), (3620, 1760), (3700, 1690), (3760, 1560)], 16, 9, BARK)
for b, t_, w, g_, k in (((3400, 1500), (3650, 1330), 170, 2, 14), ((3330, 1360), (3480, 1120), 160, 1, -12), ((3252, 1214), (3300, 1000), 150, 0, 10), ((3490, 1850), (3760, 1960), 180, 1, 16), ((3560, 1810), (3640, 1560), 160, 0, -14), ((3470, 1760), (3300, 1960), 170, 2, -16)): leaf(N, b, t_, w, G[g_], k)
c = N.c
# ---- the nest: two living leaves, sewn together at their edges, and down in between
twig(N, [(3256, 1220), (3180, 1186), (3100, 1194), (3046, 1240)], 11, 8, BARK); twig(N, [(3256, 1216), (3256, 1230), (3258, 1246), (3258, 1262)], 9, 8, BARK)
def pocket():
    """what lies between the two leaves: the shade inside, and the soft lining that looks out"""
    line(c, curve([(3070, 1400), (3090, 1520), (3130, 1600), (3148, 1790)]) + curve([(3152, 1790), (3176, 1600), (3214, 1520), (3234, 1400)]) + curve([(3234, 1400), (3190, 1440), (3110, 1440), (3070, 1400)])); c.close_path(); N.ink(LINE); c.set_line_width(THICK * 2); c.stroke_preserve(); N.shade(pick('#5a5236', '#0e1c22'), pick('#2f2c20', '#08131a'), 3150, 1380, 3150, 1500); c.fill()
def lining():
    """down and fine fibres, a cushion that looks out between the leaves"""
    r = Chance(9)
    for i in range(230):
        u = r.uniform(-1, 1); x, y = 3140 + u * 66, 1454 - (1 - u * u) * 10 + r.uniform(-14, 34); g_ = -math.pi / 2 + u * .9 + r.uniform(-.8, .8); l = r.uniform(16, 36) * (1 - .3 * max(u, 0)); N.ink(pick(['#fff8e6', '#ead9b4', '#d3bd8c', '#fffdf4'], ['#55707a', '#43606b', '#38525d', '#64808a'])[i % 4]); c.set_line_width(r.uniform(3, 5.5)); c.move_to(x, y); c.curve_to(x + math.cos(g_) * l * .4, y + math.sin(g_) * l * .5, x + math.cos(g_ + .5) * l * .7, y + math.sin(g_ + .5) * l * .7, x + math.cos(g_ + .8) * l, y + math.sin(g_ + .8) * l * .7); c.stroke()
def half_nest(outer, inner, rib, tone, shady):
    """one of the two leaves, pulled together with the other one. Its rib and its veins follow the pull"""
    O, I, M = curve(outer, 30), curve(inner, 30), curve(rib, 30); a, d = tone; line(c, O + I[::-1]); c.close_path(); N.ink(LINE); c.set_line_width(THICK * 2); c.stroke_preserve(); c.fill()
    for o, k in ((O, shady), (I, not shady)): line(c, M + o[::-1]); c.close_path(); N.shade(*((blend(a, d, .6), blend(d, LINE, .25)) if k else (a, d)), *M[0], *M[-1]); c.fill()
    N.ink(blend(a, '#ffffff', pick(.45, .12)), .75); c.set_line_width(5); line(c, M[:-1]); c.stroke(); N.ink(blend(a, '#ffffff', pick(.45, .12)), .5); c.set_line_width(2.6)
    for i in range(3, 24, 3):
        for o in (O, I): s_, e = M[i], o[min(i + 4, 29)]; m = ((s_[0] + e[0]) / 2, (s_[1] + e[1]) / 2 + 12); c.move_to(*s_); c.curve_to(*m, *m, s_[0] + (e[0] - s_[0]) * .88, s_[1] + (e[1] - s_[1]) * .88); c.stroke()
def bird(x, y, z, asleep=False):
    """a common tailorbird, by her marks: rust-coloured cap, olive above, pale below, a long fine bill, a tail held up"""
    f = lambda px, py: (x + px * z, y + py * z)
    def shape(d, a, b=None, edge=True):
        import re
        t_ = re.findall(r'[MLCZ]|-?\d+', d); i = 0
        while i < len(t_):
            k = t_[i]; i += 1
            if k == 'Z': c.close_path(); continue
            n_ = 6 if k == 'C' else 2
            while i < len(t_) and t_[i] not in 'MLCZ': p = [f(int(t_[j]), int(t_[j + 1])) for j in range(i, i + n_, 2)]; i += n_; (c.move_to if k == 'M' else c.line_to if k == 'L' else c.curve_to)(*[v for q in p for v in q])
        if edge: N.ink(LINE); c.set_line_width(THICK * 1.7); c.stroke_preserve()
        N.shade(a, b or a, *f(-60, -240), *f(60, -20)); c.fill()
    olive, moss_, rust, cream, buff = pick((('#a3b84e', '#6d8f35'), ('#7d9b3c', '#47682a'), ('#e8864a', '#b9521f'), ('#fffaea', '#efe3c2'), ('#e6d3a4', '#cdb27a')), (('#41605a', '#2a4646'), ('#2f4f4e', '#1d3639'), ('#8a5c48', '#5f3f38'), ('#9fb0ac', '#6f8786'), ('#7d918f', '#566d70')))
    N.ink(LINE)
    if not asleep:
        for a, b in (((6, -34), (22, 0)), ((32, -36), (50, 0))):
            for w, k in ((13, None), (6, pick('#e8b48a', '#7d7f78'))): N.ink(k or LINE); c.set_line_width(w); c.move_to(*f(*a)); c.line_to(*f(*b)); c.stroke(); c.move_to(*f(b[0] - 12, b[1] + 2)); c.line_to(*f(b[0] + 16, b[1] + 1)); c.stroke()
    if not asleep:
        shape('M -46 -92 L -92 -128 C -134 -176 -178 -230 -214 -276 C -222 -290 -206 -302 -196 -296 C -192 -312 -176 -318 -166 -306 C -128 -262 -92 -208 -54 -158 Z', *moss_); shape('M -52 -118 C -100 -176 -150 -238 -196 -296 C -192 -312 -176 -318 -166 -306 C -128 -262 -92 -208 -54 -158 Z', *olive, edge=False); N.ink(LINE, .5); c.set_line_width(4); c.move_to(*f(-62, -128)); c.curve_to(*f(-106, -182), *f(-150, -238), *f(-192, -290)); c.stroke()
    shape('M 96 -194 C 90 -226 62 -242 34 -238 C 4 -234 -14 -210 -22 -178 C -34 -150 -66 -134 -84 -108 C -96 -84 -84 -56 -58 -40 C -20 -18 38 -16 68 -50 C 92 -80 88 -118 86 -140 C 86 -156 94 -168 97 -180 Z', *cream)
    shape('M 84 -130 C 90 -90 78 -56 40 -40 C 4 -26 -34 -30 -62 -44 C -20 -42 30 -52 52 -82 C 66 -102 74 -118 84 -130 Z', *buff, edge=False)
    shape('M 0 -216 C -14 -200 -20 -182 -26 -168 C -40 -146 -70 -132 -84 -108 C -92 -92 -88 -76 -78 -62 C -50 -60 -8 -78 18 -106 C 34 -126 32 -150 18 -166 C 4 -178 0 -196 0 -216 Z', *olive, edge=False)
    shape('M 97 -204 C 90 -228 62 -243 34 -239 C 16 -236 4 -226 -4 -212 C 24 -224 62 -220 97 -204 Z', *rust, edge=False)
    shape('M 24 -146 C 34 -126 24 -100 -4 -82 C -34 -64 -72 -56 -112 -62 C -98 -82 -72 -104 -50 -124 C -30 -146 8 -164 24 -146 Z', *moss_); N.ink(LINE, .55); c.set_line_width(4)
    for a, b in (((-4, -122), (-92, -68)), ((4, -106), (-70, -66)), ((-14, -138), (-84, -84))): c.move_to(*f(*a)); c.curve_to(*f((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + 9), *f((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + 9), *f(*b)); c.stroke()
    shape('M 94 -204 C 122 -203 152 -195 178 -177 C 148 -183 120 -185 95 -186 Z', *pick(('#7b6a5a', '#54463c'), ('#4a5558', '#333f44')))
    if asleep: N.ink(LINE); c.set_line_width(6); c.move_to(*f(54, -200)); c.curve_to(*f(60, -194), *f(72, -194), *f(78, -200)); c.stroke()
    else: N.ink(LINE); c.arc(*f(67, -201), 9.5 * z, 0, 7); c.fill(); N.ink('#ffffff'); c.arc(*f(70, -204), 3 * z, 0, 7); c.fill()
pocket()
half_nest([(3258, 1258), (3392, 1340), (3384, 1596), (3158, 1838)], [(3258, 1258), (3248, 1360), (3166, 1440), (3150, 1560), (3158, 1838)], [(3258, 1258), (3318, 1410), (3284, 1610), (3158, 1838)], G[1], True)
if NIGHT: c.save(); c.rectangle(2900, 1100, 600, 368); c.clip(); bird(3104, 1580, .98, True); c.restore()
lining()
half_nest([(3046, 1236), (2914, 1330), (2920, 1590), (3146, 1822)], [(3046, 1236), (3060, 1360), (3136, 1440), (3154, 1560), (3146, 1822)], [(3046, 1236), (2990, 1400), (3022, 1600), (3146, 1822)], G[0], False)
# the stitches: a hole on each side, and a fibre through both, that is thick outside so that it holds
for i, y in enumerate((1496, 1538, 1580, 1622, 1664, 1706, 1746)):
    x = 3146 + i * .8; w_ = 34 - i * 1.7; a, b = (x - w_ + (i % 2) * 4, y - 5 + (i % 3) * 3), (x + w_ - (i % 2) * 3, y + 4 - (i % 3) * 3)
    for w, k in ((15, LINE), (7, pick('#fff8e6', '#8ba0a2'))): N.ink(k); c.set_line_width(w); c.move_to(*a); c.line_to(*b); c.stroke()
    for q in (a, b): N.ink(LINE); c.arc(*q, 8.5, 0, 7); c.fill(); N.ink(pick('#fffdf4', '#a4b6b6')); c.arc(*q, 5, 0, 7); c.fill()
if not NIGHT:
    bird(2842, 1586, 1.12)
    # the fibre in her bill, on its way to the next stitch
    e = (2842 + 174 * 1.12, 1586 - 178 * 1.12)
    for w, k in ((8, LINE), (4, '#fffdf4')): N.ink(k); c.set_line_width(w); c.move_to(*e); c.curve_to(e[0] + 40, e[1] + 74, 3080, 1520, 3114, 1494); c.stroke()
# ---- what stands before everything, at the lower corners
banana(N, [(3980, 2470), (3760, 2140), (3480, 2040), (3130, 2150)], 104, G[0], 5, 45); banana(N, [(3700, 2560), (3560, 2300), (3300, 2200), (2960, 2320)], 92, G[2], 4, 46)
banana(N, [(-120, 2380), (90, 2020), (330, 1890), (640, 1960)], 104, G[1], 5, 51); banana(N, [(-90, 2560), (200, 2230), (520, 2130), (880, 2240)], 96, G[0], 5, 52); banana(N, [(-140, 2180), (-30, 1900), (60, 1720), (250, 1640)], 84, G[2], 4, 53)
N.done()
if NIGHT:
    r = Chance(77)
    for x, y in ((2560, 1930), (2700, 1840), (2466, 2040), (2880, 1990), (3010, 1900), (1010, 2080), (860, 1960), (3420, 2010), (1180, 2190)): q = r.uniform(.7, 1.1); glow(x, y, 34 * q, '#d9e27a', .55); lay(mask(lambda c: (c.arc(x, y, 4.4 * q, 0, 7), c.fill())), '#f6f7c0')

# ---- The end: between two steps of a colour the points are mixed, so that no bands show. The pattern is always the same
def pattern(n_=64):
    """64 x 64 thresholds without lumps: chance, from which everything coarse is taken away, sorted"""
    v = np.random.RandomState(1).rand(n_, n_)
    for _ in range(24): f = np.fft.fft2(v); q = np.hypot(*np.meshgrid(np.fft.fftfreq(n_), np.fft.fftfreq(n_))); v = np.real(np.fft.ifft2(f * (1 - np.exp(-(q / .28) ** 2)))); v = (np.argsort(np.argsort(v.ravel())).reshape(n_, n_) + .5) / n_ / n_
    return v.astype(np.float32)
P_ = np.tile(pattern(), (H // 64 + 1, W // 64 + 1))[:H, :W, None]
img = np.floor(np.clip(out, 0, 255) + P_).clip(0, 255).astype(np.uint8); Image.fromarray(img).save(sys.argv[2], optimize=True)
if arg('--jpeg'):
    # JPEG holds brightness and two differences of colour. They are mixed in the same way, each with its own place in the pattern, before they become
    # whole numbers. Otherwise bands would come back in the blue
    r_, g_, b_ = np.moveaxis(np.clip(out, 0, 255), 2, 0); y_ = .299 * r_ + .587 * g_ + .114 * b_
    ycc = np.stack([np.floor(v + np.roll(P_[..., 0], s, (0, 1))).clip(0, 255) for v, s in ((y_, (0, 0)), ((b_ - y_) / 1.772 + 128, (21, 43)), ((r_ - y_) / 1.402 + 128, (43, 21)))], 2).astype(np.uint8)
    Image.fromarray(ycc, 'YCbCr').save(arg('--jpeg'), quality=int(arg('--quality', 98)), subsampling=0, optimize=True, progressive=False)
