#!/usr/bin/env python3
"""The picture behind the windows. At no moment may there be bars, squares or a flash: at the start a soft form of the same picture, then the picture; after
a change between light and dark the old picture until the new one is there. Reported by Kirtus Justus on 25 December 2026: flat bars for some seconds.
Looks at the screen again and again meanwhile, and compares it with what Pillow makes of the files.
usage: backdrop.py IMAGE [WIDExHIGH ...]        default: 1280x800 1024x768 1920x1080 2560x1440"""
import io, os, sys, time
import numpy as np
from PIL import Image, ImageFilter
from vm import *
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); bad = []; sizes = [tuple(map(int, a.split('x'))) for a in sys.argv[2:]] or [(1280, 800), (1024, 768), (1920, 1080), (2560, 1440)]
def say(ok, w): print('good ' if ok else 'WRONG', w, flush=True); ok or bad.append(w)
def want(k, W, H):
    n = k + ('-1280' if W <= 1280 and H <= 800 else '-1920' if W <= 1920 and H <= 1200 else ''); im = Image.open(f'{R}/assets/wallpaper/{n}.jpg').convert('RGB'); q = min(im.width / W, im.height / H); w, h = W * q, H * q
    return im.resize((W, H), Image.BOX if q > 1 else Image.BILINEAR, ((im.width - w) / 2, (im.height - h) / 2, (im.width + w) / 2, (im.height + h) / 2))
def seen(v, W, H):
    'the part of the screen that no window and no pointer covers: a strip on the left and one on the right'
    a = np.asarray(v.picture().convert('RGB')).astype(int); return np.concatenate([a[60:, :W // 8], a[60:, -W // 8:]], 1)
def strip(im, W): a = np.asarray(im).astype(int); return np.concatenate([a[60:, :W // 8], a[60:, -W // 8:]], 1)
def far(a, b): return float(np.abs(a - b).mean())
for W, H in sizes:
    t = f'{W}x{H}: '; F = {k: strip(want(k, W, H), W) for k in ('day', 'night')}; S = {k: strip(want(k, W, H).filter(ImageFilter.GaussianBlur(W / 180)), W) for k in F}
    v = VM(disk(sys.argv[1]), vga='none', more=USER + f' -device VGA,edid=on,xres={W},yres={H},vgamem_mb=64', name=f'backdrop-{W}'); v.until('ready after', 90)
    a = time.time(); soft = 0; odd = []; came = None
    while time.time() - a < 40:
        x = seen(v, W, H)
        if x.shape != F['day'].shape: odd.append(f'{x.shape}'); time.sleep(1); continue
        d, q = far(x, F['day']), far(x, S['day'])
        if d < 2.5: came = time.time() - a; break
        if q < 6: soft += 1
        elif x.max() > 60: odd.append((round(time.time() - a, 2), round(d, 1), round(q, 1))); v.picture().save(OUT + f'backdrop-odd-{len(odd)}.png')
        time.sleep(.05)
    say(came is not None, f'{t}the picture is there, {came and round(came, 1)} s after the desk is ready; {soft} looks at the soft one before'); say(len(odd) <= 1, f'{t}nothing else was seen meanwhile {odd[:5]}')
    if came is None: v.end(); continue
    def change(n, wait, label, end):
        a = time.time(); odd = []; done = None
        for _ in range(n): v.key('meta_l-l'); time.sleep(.12)
        while time.time() - a < wait:
            x = seen(v, W, H); m = {k: far(x, F[k]) for k in F}; k = min(m, key=m.get)
            # a picture can be taken while the screen is painted: then a part of it is the old one and the rest the new one
            if m[k] > 2.5 and np.minimum(np.abs(x - F['day']).max(2), np.abs(x - F['night']).max(2)).mean() > 5: odd.append(round(m[k], 1)); v.picture().save(OUT + 'backdrop-change.png')
            if k == end and done is None and m[k] < 2.5: done = time.time() - a
            if k != end and done is not None: odd.append('back again')
            if done is not None and time.time() - a > done + 1.5: break
            time.sleep(.05)
        say(done is not None and not odd, f'{t}{label}: {end} after {done and round(done, 2)} s, only the old and the new picture were seen {odd[:4] or ""}')
    change(1, 40, 'at once, while the other one may still be read', 'night'); time.sleep(6)
    change(1, 40, 'back', 'day'); time.sleep(4); change(1, 40, 'and again', 'night'); change(7, 40, 'seven times as fast as a hand can', 'day'); change(6, 40, 'six times', 'day')
    l = re.findall(r'(\w+ stopped: (?!0\b|43\b)\d+[^\r\n]*)', v.log()); say(not l, f'{t}no program stopped {l or ""}'); v.end()
if (1280, 800) in sizes:
    # a computer where it is changed before the first picture has come, and pictures of the person: one that is none, and then a good one
    W, H = 1280, 800; F = {k: strip(want(k, W, H), W) for k in ('day', 'night')}; v = VM(disk(sys.argv[1]), name='backdrop-first'); v.until('ready after', 90); v.key('meta_l-l'); a = time.time(); seen_ = []
    while time.time() - a < 25: x = seen(v, W, H); m = min(('day', 'night'), key=lambda k: far(x, F[k])); seen_.append(m); time.sleep(.1); done = far(x, F[m]) < 2.5 and m == 'night'; done and time.time() - a > 8 and sys.stdout.flush(); 0
    say(done and far(x, F['night']) < 2.5, 'changed while the first picture was still being read: the right one is there in the end'); say('day' not in seen_[seen_.index('night'):], 'and it does not go back'); v.end()
print(f'{len(bad)} wrong'); sys.exit(bool(bad))
