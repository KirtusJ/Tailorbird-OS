"""Writes the flat SVG that enamel.py lights: paints, plates, feathers. What is common to Scout, Kai and Rodrick stands here."""
import math, re

# The paints of the family, cool corner and warm corner: they come from design/render.py
FAMILY = {'line': ('#143754', '#081528'), 'ice': ('#d6f4f5', '#93cacc'), 'white': ('#fffefa', '#f5f9f5'), 'pupil': ('#061726', '#030a20')}
def n(v): return f'{round(v, 1):g}'
def pts(*p): return ' '.join(f'{n(x)} {n(y)}' for x, y in p)
def circle(x, y, r, q=None):
    q = q or r; k = .5523; a, b = r * k, q * k
    return (f'M {pts((x + r, y))} C {pts((x + r, y + b), (x + a, y + q), (x, y + q))} C {pts((x - a, y + q), (x - r, y + b), (x - r, y))} '
            f'C {pts((x - r, y - b), (x - a, y - q), (x, y - q))} C {pts((x + a, y - q), (x + r, y - b), (x + r, y))} Z')
def turned(d, deg, cx=0, cy=0, sc=1, dx=0, dy=0, sy=None):
    """the same shape turned, scaled and moved"""
    a = math.radians(deg); c, s = math.cos(a), math.sin(a); sy = sc if sy is None else sy; out = []; t = re.findall(r'[MLCZ]|-?\d*\.?\d+', d); i = 0
    while i < len(t):
        if t[i].isalpha(): out.append(t[i]); i += 1; continue
        x, y = (float(t[i]) - cx) * sc, (float(t[i + 1]) - cy) * sy; i += 2; out.append(f'{round(x * c - y * s + cx + dx, 1):g} {round(x * s + y * c + cy + dy, 1):g}')
    return ' '.join(out)
class Along:
    """places beside a line from b to t that bends sideways by `bend` in its middle"""
    def __init__(self, b, t, bend=0):
        self.b, self.l = b, math.dist(b, t); self.c, self.s, self.k = (t[0] - b[0]) / self.l, (t[1] - b[1]) / self.l, bend
    def __call__(self, u, v):
        v += self.k * 4 * u * (1 - u); u *= self.l; return self.b[0] + u * self.c - v * self.s, self.b[1] + u * self.s + v * self.c
def feather(b, t, w, bend=0, root=.4, tip=.55, point=0):
    """from its base to its tip, w wide. root: how wide at the base; tip: how round; point: how far the end is drawn out"""
    f = Along(b, t, bend); h = w / 2; r = h * root; e = 1 - min(w * .75 / f.l, .5)
    return (f'M {pts(f(0, -r))} C {pts(f(.2, -h * .9), f(.42, -h), f(e - .06, -h))} C {pts(f(e + (1 - e) * .55, -h), f(1, -h * tip), f(1 + point / f.l, 0))} '
            f'C {pts(f(1, h * tip), f(e + (1 - e) * .55, h), f(e - .06, h))} C {pts(f(.42, h), f(.2, h * .9), f(0, r))} Z')
def shaft(b, t, bend=0, a=.12, e=.94):
    f = Along(b, t, bend); g = lambda u: f(u, 0); q = (e - a) / 3
    # through four places, close enough to the bend
    p0, p3 = g(a), g(e); d0 = [(y - x) for x, y in zip(g(a), g(a + .02))]; d3 = [(y - x) for x, y in zip(g(e - .02), g(e))]; k = q / .02
    return f'M {pts(p0)} C {pts((p0[0] + d0[0] * k, p0[1] + d0[1] * k), (p3[0] - d3[0] * k, p3[1] - d3[1] * k), p3)}'

class Svg:
    def __init__(self, name, box=(0, 0, 1000, 1000), about='', paints=None):
        self.name, self.box, self.about, self.paints, self.defs, self.out, self.used, self.deep = name, box, about, dict(FAMILY, **(paints or {})), [], [], [], 0
        self.soft = set()
    def paint(self, k):
        if k.startswith('#') or k == 'none' or k.startswith('url'): return k
        if k not in self.used: self.used.append(k)
        return f'url(#{k})'
    def shape(self, i, d): self.defs.append(f'<path id="{i}" d="{d}"/>'); return i
    def clip(self, i, *ds): self.defs.append(f'<clipPath id="{i}">' + ''.join(f'<path d="{d}"/>' for d in ds) + '</clipPath>'); return i
    def put(self, d, fill='none', r=None, form=None, lift=0, hole=None, edge=None, width=0, soft=0, op=1, shine=None, clip=None, join=None, cap=None):
        if edge and fill != 'none' and fill != edge:
            # a line around a plate lies behind it, so that the rounded edge of the plate stays whole
            self.put(d, edge, min(r or 8, 8), None, lift, None, edge, width, clip=clip, join=join, op=op, shine=.05); edge = None; lift = 0
        a = f' fill="{self.paint(fill)}"'
        if edge: a += f' stroke="{self.paint(edge)}" stroke-width="{width:g}"' + (f' stroke-linejoin="{join}"' if join else ' stroke-miterlimit="4.5"') + (f' stroke-linecap="{cap}"' if cap else '')
        if op != 1: a += f' opacity="{op:g}"'
        if soft: self.soft.add(soft); a += f' filter="url(#soft{soft:g})"'
        if clip: a += f' clip-path="url(#{clip})"'
        for k, v in (('r', r), ('form', form), ('lift', lift or None), ('hole', hole), ('shine', shine)):
            if v is not None: a += f' data-{k}="{v:g}"' if not isinstance(v, str) else f' data-{k}="{v}"'
        self.out.append('  ' * self.deep + f'<path{a} d="{d}"/>')
    def ink(self, d, width, colour, op=1, cap='round', **k): self.put(d, 'none', edge=colour, width=width, join='round', cap=cap, op=op, **k)
    def group(self, name=None, **k):
        a = f' class="{name}"' if name else ''
        for q, v in k.items(): a += f' {q.replace("_", "-")}="{v}"'
        self.out.append('  ' * self.deep + f'<g{a}>'); self.deep += 1; return self
    def __enter__(self): return self
    def __exit__(self, *a): self.deep -= 1; self.out.append('  ' * self.deep + '</g>')
    def note(self, t): self.out.append('  ' * self.deep + f'<!-- {t} -->')
    def text(self):
        x, y, w, h = self.box; g = []
        for k in self.used:
            v = self.paints[k]; r = v[-1] if isinstance(v[-1], tuple) else None; c = [q for q in v if isinstance(q, str)]
            stops = ''.join(f'<stop offset="{i / (len(c) - 1):g}" stop-color="{q[:7]}"' + (f' stop-opacity="{int(q[7:], 16) / 255:.3g}"' if len(q) == 9 else '') + '/>' for i, q in enumerate(c))
            if r and len(r) == 3: g.append(f'<radialGradient id="{k}" gradientUnits="userSpaceOnUse" cx="{r[0]}" cy="{r[1]}" r="{r[2]}">{stops}</radialGradient>'); continue
            r = r or (0, 0, 600, 1200); g.append(f'<linearGradient id="{k}" gradientUnits="userSpaceOnUse" x1="{r[0]}" y1="{r[1]}" x2="{r[2]}" y2="{r[3]}">{stops}</linearGradient>')
        g += [f'<filter id="soft{s:g}" filterUnits="userSpaceOnUse" x="{x}" y="{y}" width="{w}" height="{h}"><feGaussianBlur stdDeviation="{s:g}"/></filter>' for s in sorted(self.soft)]
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x:g} {y:g} {w:g} {h:g}" role="img" aria-label="{self.name}">\n' + (f'<!-- {self.about} -->\n' if self.about else '')
                + '<defs>\n' + '\n'.join(g + self.defs) + '\n</defs>\n' + '\n'.join(self.out) + '\n</svg>\n')
def edges(s, sharp, blunt=(), line=29, ice=50):
    """the edge of ice and the dark line around everything, one behind the other. Pointed things keep their point, blunt ones are rounded"""
    s.note('the edge of ice, and the dark line'); s.shape('all', ' '.join([*sharp, *blunt]))
    for k, w, r, g in (('ice', ice, 20, .3), ('line', line, 16, .1)):
        if blunt: s.put(' '.join(blunt), k, edge=k, width=2 * w, r=r, hole='all', shine=g, join='round')
        s.put(' '.join(sharp), k, edge=k, width=2 * w, r=r, hole='all', shine=g)
def extents(d, width=0, miter=True):
    import cairocffi as cairo
    from enamel import trace
    c = cairo.Context(cairo.ImageSurface(cairo.FORMAT_A8, 1, 1)); trace(c, d); c.set_line_width(width); c.set_miter_limit(4.5); c.set_line_join(cairo.LINE_JOIN_MITER if miter else cairo.LINE_JOIN_ROUND)
    return c.stroke_extents() if width else c.path_extents()
def fit(s, sharp, blunt=(), ice=50, room=.012):
    """a square around the whole bird, with a little room"""
    b = [extents(d, 2 * ice) for d in sharp] + [extents(d, 2 * ice, False) for d in blunt]
    x0, y0, x1, y1 = min(q[0] for q in b), min(q[1] for q in b), max(q[2] for q in b), max(q[3] for q in b); w = max(x1 - x0, y1 - y0) * (1 + 2 * room)
    s.box = (round((x0 + x1 - w) / 2), round((y0 + y1 - w) / 2), round(w), round(w))
class Letters:
    """outlines of a font as shapes: where a picture has words, they are drawn and not loaded"""
    def __init__(self, font):
        from fontTools.ttLib import TTFont
        self.f = TTFont(font); self.g = self.f.getGlyphSet(); self.m = self.f.getBestCmap(); self.u = self.f['head'].unitsPerEm
    def glyph(self, ch, x, y, size, turn=0, skew=0, middle=False):
        """standing on (x, y), or with its middle there. Returns the shape and how far it goes"""
        from fontTools.pens.recordingPen import DecomposingRecordingPen
        q = self.g[self.m[ord(ch)]]; pen = DecomposingRecordingPen(self.g); q.draw(pen); k = size / self.u; a = math.radians(turn); c, s = math.cos(a), math.sin(a); out = []; now = (0, 0)
        mx, my = (q.width / 2, 350) if middle else (0, 0)
        def at(p): u, v = (p[0] - mx + skew * (p[1] - my)) * k, -(p[1] - my) * k; return f'{x + u * c - v * s:.1f} {y + u * s + v * c:.1f}'
        for op, p in pen.value:
            if op == 'moveTo': out.append('M ' + at(p[0])); now = p[0]
            elif op == 'lineTo': out.append('L ' + at(p[0])); now = p[0]
            elif op == 'curveTo': out.append('C ' + ' '.join(at(r) for r in p)); now = p[2]
            elif op == 'qCurveTo':
                for i in range(len(p) - 1):
                    e = p[-1] if i == len(p) - 2 else ((p[i][0] + p[i + 1][0]) / 2, (p[i][1] + p[i + 1][1]) / 2); m = p[i]
                    out.append('C ' + ' '.join(at(r) for r in ((now[0] + 2 / 3 * (m[0] - now[0]), now[1] + 2 / 3 * (m[1] - now[1])), (e[0] + 2 / 3 * (m[0] - e[0]), e[1] + 2 / 3 * (m[1] - e[1])), e))); now = e
            else: out.append('Z')
        return ' '.join(out), q.width * k
    def word(self, t, x, y, size, close=0):
        out = []
        for i, ch in enumerate(t):
            d, w = self.glyph(ch, x, y, size); out.append(d); x += w - close * size / 1000
            # the hook of an f must not touch the letter behind it
            if t[i:i + 2] == 'fb': x += .03 * size
        return ' '.join(o for o in out if o), x
def bezier(p, t):
    """a place on a curve through control points p, any number of them"""
    p = list(p)
    while len(p) > 1: p = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for a, b in zip(p, p[1:])]
    return p[0]
def through(p, t):
    """a place on a smooth line through all places of p"""
    n_ = len(p) - 1; i = min(int(t * n_), n_ - 1); u = t * n_ - i; q = [p[max(i - 1, 0)], p[i], p[i + 1], p[min(i + 2, n_)]]
    return tuple(.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3) for a, b, c, d in zip(*q))
def coat(a, b, rows, cols, long, wide, out=0, small=.6, seed=3):
    """feathers that cover the field between the lines a and b like tiles, the last first. Each points along the field.
    out: how far those at a stand off, in degrees; small: the size of the first row against the last"""
    import random
    r = random.Random(seed); o = []
    for j in range(rows - 1, -1, -1):
        t = j / (rows - 1); k = small + (1 - small) * t; m = cols + (j % 2)
        for i in range(m):
            u = (i + (0 if j % 2 else .5)) / cols; u = min(max(u, .04), .96)
            at = lambda v: tuple(p + (q - p) * u for p, q in zip(through(a, v), through(b, v))); p, q, z = at(t), at(max(t - .03, 0)), at(min(t + .03, 1)); g = math.atan2(z[1] - q[1], z[0] - q[0]) + math.radians(out * (1 - u) * min(1, t * 3) + r.uniform(-4, 4))
            l, w = long * k, wide * k; o.append(((p[0] - math.cos(g) * l * .7, p[1] - math.sin(g) * l * .7), (p[0] + math.cos(g) * l * .3, p[1] + math.sin(g) * l * .3), w, r.uniform(-3, 3)))
    return o
