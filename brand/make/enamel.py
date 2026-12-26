#!/usr/bin/env python3
"""Turns a flat SVG of the family into raised enamel. The SVG is the source: every shape in it is a plate, and what the light needs to know stands beside it.
A tool for whoever draws. The system uses the pictures it writes.

usage: enamel.py IN.svg OUT.png WIDTH [HEIGHT]        needs numpy, scipy, opencv-python-headless and cairocffi

What it reads: <path>, <g>, <clipPath>, <linearGradient>, <radialGradient>, all in user space, with absolute M L C Z. Beside the usual attributes:
  data-r     how far the rounded edge of a plate reaches in, in units. 0: a flat field. Without it: ink, painted without any light
  data-form  the name of a <path id> that is blown up like a cushion. The plate lies on it and takes its light
  data-lift  how high the plate lies. It throws a soft shadow on what is below, and nowhere else
  data-hole  the name of a <path id> that is left out when the rounded edge is measured (for the line around a bird)
  data-shine how much a plate glosses, 0 to 1
A blurred shape has filter="url(#soft20)": 20 is the width of the blur in units."""
import math, os, re, sys
import xml.etree.ElementTree as ET
import cairocffi as cairo, cv2, numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
SVG = '{http://www.w3.org/2000/svg}'
LIGHT = (.42, .55, .72)          # from above on the left: the family's
SHADOW = np.array([8, 21, 40], np.float32)

def colour(t):
    t = t.strip().lstrip('#')
    if len(t) == 3: t = ''.join(c * 2 for c in t)
    return [int(t[i:i + 2], 16) / 255 for i in (0, 2, 4)]
def trace(c, d):
    t = re.findall(r'[MLCZ]|-?\d*\.?\d+(?:e-?\d+)?', d); i = 0
    while i < len(t):
        k = t[i]; i += 1; n = {'M': 2, 'L': 2, 'C': 6, 'Z': 0}[k]
        while True:
            p = [float(v) for v in t[i:i + n]]; i += n
            {'M': c.move_to, 'L': c.line_to, 'C': c.curve_to, 'Z': c.close_path}[k](*p)
            if i >= len(t) or t[i].isalpha(): break

class Picture:
    def __init__(self, text, home='.'):
        self.home = home
        self.root = ET.fromstring(text); self.box = [float(v) for v in self.root.get('viewBox').split()]
        self.ids = {e.get('id'): e for e in self.root.iter() if e.get('id')}; self.forms = {}
    def ref(self, v): return self.ids[re.match(r'url\(#(.+)\)', v).group(1)]
    # ---- shapes
    def surface(self, fmt=cairo.FORMAT_A8):
        x, y, w, h = self.now; s = cairo.ImageSurface(fmt, w, h); c = cairo.Context(s)
        c.scale(self.z); c.translate(-self.box[0] - x / self.z, -self.box[1] - y / self.z); return s, c
    def outline(self, c, e, a):
        c.new_path(); trace(c, e.get('d'))
    def pen(self, c, a):
        c.set_line_width(float(a.get('stroke-width', 1))); c.set_miter_limit(float(a.get('stroke-miterlimit', 4)))
        c.set_line_join({'round': cairo.LINE_JOIN_ROUND, 'bevel': cairo.LINE_JOIN_BEVEL}.get(a.get('stroke-linejoin'), cairo.LINE_JOIN_MITER))
        c.set_line_cap({'round': cairo.LINE_CAP_ROUND, 'square': cairo.LINE_CAP_SQUARE}.get(a.get('stroke-linecap'), cairo.LINE_CAP_BUTT))
    def bounds(self, e, a, more=0):
        s = cairo.ImageSurface(cairo.FORMAT_A8, 1, 1); c = cairo.Context(s); self.outline(c, e, a); x0, y0, x1, y1 = c.path_extents()
        if a.get('stroke', 'none') != 'none': more += float(a.get('stroke-width', 1)) * (2.3 if a.get('stroke-linejoin') != 'round' else .6)
        x0, y0, x1, y1 = [v + m for v, m in zip((x0, y0, x1, y1), (-more, -more, more, more))]; z = self.z
        x0 = max(int((x0 - self.box[0]) * z) - 4, 0); y0 = max(int((y0 - self.box[1]) * z) - 4, 0)
        x1 = min(int((x1 - self.box[0]) * z) + 5, self.W); y1 = min(int((y1 - self.box[1]) * z) + 5, self.H)
        return (x0, y0, x1 - x0, y1 - y0) if x1 > x0 and y1 > y0 else None
    def mask(self, e, a):
        s, c = self.surface(); self.outline(c, e, a); c.set_source_rgba(0, 0, 0, 1)
        if a.get('fill', '#000') != 'none':
            if a.get('fill-rule') == 'evenodd': c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
            c.fill_preserve()
        if a.get('stroke', 'none') != 'none': self.pen(c, a); c.stroke()
        s.flush(); w, h = self.now[2:]; m = np.frombuffer(s.get_data(), np.uint8).reshape(h, -1)[:, :w].astype(np.float32) / 255
        for k in a.get('clips', ()):
            n = np.zeros_like(m)
            for q in self.ids[k]: n = np.maximum(n, self.mask(q, {'fill': '#000'}))
            m = m * n
        return m
    def paint(self, a):
        """the colours of the plate, everywhere in its box"""
        v = a.get('fill', '#000'); v = a['stroke'] if v == 'none' else v; w, h = self.now[2:]
        if not v.startswith('url'): return np.broadcast_to(np.array(colour(v) + [1], np.float32), (h, w, 4))
        g = self.ref(v); f = lambda k: float(g.get(k)); x, y = self.now[:2]; gy, gx = np.mgrid[0:h, 0:w].astype(np.float32); gx = (gx + x + .5) / self.z + self.box[0]; gy = (gy + y + .5) / self.z + self.box[1]
        if g.tag == SVG + 'linearGradient': dx, dy = f('x2') - f('x1'), f('y2') - f('y1'); t = ((gx - f('x1')) * dx + (gy - f('y1')) * dy) / (dx * dx + dy * dy)
        else: t = np.hypot(gx - f('cx'), gy - f('cy')) / f('r')
        at = [float(q.get('offset', 0)) for q in g]; c = [colour(q.get('stop-color')) + [float(q.get('stop-opacity', 1))] for q in g]
        return np.stack([np.interp(t, at, [q[i] for q in c]) for i in range(4)], 2).astype(np.float32)
    def form(self, name):
        """The slope of a cushion with this outline: where the second derivative is the same everywhere, and the root of that"""
        if name in self.forms: return self.forms[name]
        keep = self.now, self.z, self.W, self.H; e = self.ids[name]; self.z = 200 / max(self.box[2:]) if max(self.box[2:]) < 1200 else 260 / max(self.box[2:])
        self.W, self.H = int(self.box[2] * self.z) + 1, int(self.box[3] * self.z) + 1; self.now = (0, 0, self.W, self.H); m = self.mask(e, {'fill': '#000'}) > .5
        n = np.full(m.shape, -1); n[m] = np.arange(m.sum()); ys, xs = np.where(m); k = len(ys); r, cc, v = [np.arange(k)], [np.arange(k)], [np.full(k, 4.)]
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            q = n[np.clip(ys + dy, 0, self.H - 1), np.clip(xs + dx, 0, self.W - 1)]; ok = q >= 0; r.append(np.arange(k)[ok]); cc.append(q[ok]); v.append(np.full(ok.sum(), -1.))
        u = np.zeros(m.shape); u[m] = spsolve(coo_matrix((np.concatenate(v), (np.concatenate(r), np.concatenate(cc))), (k, k)).tocsc(), np.ones(k))
        u = np.sqrt(u + 14.) - math.sqrt(14.); u = cv2.GaussianBlur(u, (0, 0), 1.6).astype(np.float32); self.now, self.z, self.W, self.H = keep
        u = cv2.resize(u, (self.W, self.H), interpolation=cv2.INTER_CUBIC); u = cv2.GaussianBlur(u, (0, 0), 1.2 * self.z * 4) * (self.z * max(self.box[2:]) / (200 if max(self.box[2:]) < 1200 else 260))
        gy, gx = np.gradient(u); self.forms[name] = gx, gy; return self.forms[name]
    # ---- one plate
    def over(self, rgb, al):
        x, y, w, h = self.now; o = self.out[y:y + h, x:x + w]; al = al[..., None]; o[..., :3] = o[..., :3] * (1 - al) + rgb * al * 255; o[..., 3:] = o[..., 3:] * (1 - al) + al * 255
    def shadow(self, m, lift):
        x, y, w, h = self.now; o = self.out[y:y + h, x:x + w]; k = lift * self.z
        s = cv2.warpAffine(m, np.float32([[1, 0, k * .42], [0, 1, k * .75]]), (w, h)); s = cv2.GaussianBlur(s, (0, 0), max(k * .55, .5)) * .55
        s = (s * (1 - m))[..., None]; o[..., :3] = o[..., :3] * (1 - s) + SHADOW * (o[..., 3:] / 255) * s
    def plate(self, e, a):
        r = a.get('data-r'); lift = float(a.get('data-lift', 0)); f = a.get('filter'); blur = float(re.search(r'soft([\d.]+)', f).group(1)) if f else 0
        self.now = self.bounds(e, a, lift * 3 + blur * 3)
        if not self.now: return
        cl = a.get('clips', ()); m = self.mask(e, a if not blur else dict(a, clips=()))
        if blur:
            m = cv2.GaussianBlur(m, (0, 0), blur * self.z)
            for k in cl:
                n = np.zeros_like(m)
                for q in self.ids[k]: n = np.maximum(n, self.mask(q, {'fill': '#000'}))
                m = m * n
        c = self.paint(a); al = m * c[..., 3] * a['op']; rgb = c[..., :3]
        if r is None: return self.over(rgb, al)
        if lift: self.shadow(m * a['op'], lift)
        r = float(r); solid = (m > .5).astype(np.uint8); x, y, w, h = self.now; gx = gy = np.zeros((h, w), np.float32)
        if a.get('data-hole'):
            for k in a['data-hole'].split(): solid = solid * (self.mask(self.ids[k], {'fill': '#000'}) < .5)
        if r and solid.any():
            d = cv2.distanceTransform(cv2.copyMakeBorder(solid.astype(np.uint8), 1, 1, 1, 1, cv2.BORDER_REPLICATE), cv2.DIST_L2, 5)[1:-1, 1:-1] / self.z
            r = min(r, max(float(d.max()), .5)); t = np.minimum(d / r, 1); u = (t * (2 - t) * r * .23).astype(np.float32); u = self.inside(u, solid, max(r * .16, .8)); gy, gx = np.gradient(u * self.z)
            gx, gy = gx.astype(np.float32), gy.astype(np.float32)
        for k in a.get('data-form', '').split():
            k, _, much = k.partition(':'); fx, fy = self.form(k); much = float(much or .5); gx = gx + fx[y:y + h, x:x + w] * much; gy = gy + fy[y:y + h, x:x + w] * much
        n = np.sqrt(gx * gx + gy * gy + 1); light = (LIGHT[2] + gx * LIGHT[0] + gy * LIGHT[1]) / n / LIGHT[2]
        if r: light = self.inside(light.astype(np.float32), solid, max(r * .07, .5)) * (solid > 0) + (solid == 0)
        dark = float(rgb[h // 2, w // 2].max()) < .36; q = 1 + (light - 1)[..., None] * (.36 if dark else .62); base = rgb * 255
        low = np.minimum(q, 1)
        # what lies in the shade keeps its colour: it gets deeper there, not greyer
        col = np.clip(255 * (base / 255) ** (1 + .9 * (1 - low)) * low ** .8 * np.maximum(q, 1) + np.maximum(q - 1.012, 0) * (255 - base) * (.4 if dark else .62), 0, 255)
        shine = float(a.get('data-shine', .16))
        if shine:
            hx, hy, hz = LIGHT[0], LIGHT[1], LIGHT[2] + 1.; k = math.sqrt(hx * hx + hy * hy + hz * hz); s = np.clip((gx * hx + gy * hy + hz) / n / k, 0, 1) ** 70; s = (np.maximum(s - (hz / k) ** 70, 0) * shine)[..., None]; col = col + (255 - col) * s
        self.over(np.clip(col, 0, 255) / 255, al)
    def inside(self, v, solid, s):
        k = solid.astype(np.float32); s *= self.z
        if s < .4: return v
        return np.where(k > 0, cv2.GaussianBlur(v * k, (0, 0), s) / np.maximum(cv2.GaussianBlur(k, (0, 0), s), 1e-4), v).astype(np.float32)
    # ---- all of it
    def walk(self, e, a):
        a = dict(a); op = a.pop('op', 1) * float(e.get('opacity', 1)); clips = a.pop('clips', ())
        for k in ('filter',): a.pop(k, None)
        a.update({k: v for k, v in e.attrib.items() if k not in ('id', 'd', 'opacity', 'clip-path')})
        if e.get('clip-path'): clips = clips + (re.match(r'url\(#(.+)\)', e.get('clip-path')).group(1),)
        a['op'] = op; a['clips'] = clips
        if e.tag == SVG + 'path': self.plate(e, a)
        elif e.tag in (SVG + 'g', SVG + 'svg'):
            for q in e: self.walk(q, a)
        elif e.tag == SVG + 'image': self.image(e, a)
    def image(self, e, a):
        """a finished picture at its place, with its shadow. Its name is a file beside this one"""
        from PIL import Image
        p = np.array(Image.open(os.path.join(self.home, e.get('href'))).convert('RGBA').convert('RGBa')).astype(np.float32); z = self.z; f = lambda k: float(e.get(k))
        x, y = (f('x') - self.box[0]) * z, (f('y') - self.box[1]) * z; w, h = round(f('width') * z), round(f('height') * z); p = cv2.resize(p, (w, h), interpolation=cv2.INTER_AREA if w < p.shape[1] else cv2.INTER_CUBIC).clip(0, 255)
        m = 160; g = np.zeros((h + 2 * m, w + 2 * m, 4), np.float32); g[m:m + h, m:m + w] = p; x, y = round(x) - m, round(y) - m
        x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + g.shape[1], self.W), min(y + g.shape[0], self.H); o = self.out[y0:y1, x0:x1]; k = float(a.get('data-lift', 0)) * z
        if k: s = cv2.GaussianBlur(cv2.warpAffine(g[..., 3], np.float32([[1, 0, k * .5], [0, 1, k * .8]]), (g.shape[1], g.shape[0])), (0, 0), k * .7)[y0 - y:y1 - y, x0 - x:x1 - x, None] / 255 * .55; o[..., :3] = o[..., :3] * (1 - s) + SHADOW * s
        g = g[y0 - y:y1 - y, x0 - x:x1 - x] * a['op']; o[:] = o * (1 - g[..., 3:] / 255) + g
    def draw(self, w, h=None, over=2):
        self.z = w * over / self.box[2]; self.W = w * over; self.H = round((h or w * self.box[3] / self.box[2]) * over); self.out = np.zeros((self.H, self.W, 4), np.float32); self.forms = {}
        self.walk(self.root, {}); q = cv2.resize(self.out, (self.W // over, self.H // over), interpolation=cv2.INTER_AREA); return q
def straight(q):
    """points with premultiplied colours, 0 to 255, as PNG wants them"""
    a = q[..., 3:]; return np.concatenate([np.where(a > 0, q[..., :3] * 255 / np.maximum(a, 1e-3), 0), a], 2).clip(0, 255).round().astype(np.uint8)
def save(q, name, level=9):
    q = straight(q); q = q[..., :3] if (q[..., 3] == 255).all() else q
    from PIL import Image
    Image.fromarray(q).save(name, optimize=True)
if __name__ == '__main__':
    if len(sys.argv) < 4: sys.exit(__doc__)
    save(Picture(open(sys.argv[1]).read(), os.path.dirname(sys.argv[1])).draw(int(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else None), sys.argv[2])
