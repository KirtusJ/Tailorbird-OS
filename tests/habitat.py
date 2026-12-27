#!/usr/bin/env python3
"""Looks at the desktop background, by day and by night. Fails if
 - brand/make/habitat.py does not draw the same bytes again,
 - a file for the system is no plain JPEG in full colour, has another size, or is larger than 2.5 MB,
 - bands can be seen in the sky: the mean of 9 x 9 points has to follow a smooth sky more closely than whole numbers without a pattern would,
 - the system reads other points out of a file than Pillow does (lib/jpeg.txt in HALL.humboldt),
 - the parts that windows cover, above and in the middle, have hard edges.
With --plant it breaks each of these on purpose and has to notice it. usage: tests/habitat.py HALL.humboldt [--plant]
needs what brand/make/habitat.py needs. Other versions of cairo or numpy may draw a few points differently: then only the first line fails"""
import glob, hashlib, io, os, shutil, subprocess, sys, tempfile
import cv2, numpy as np
from PIL import Image
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); PLANT = '--plant' in sys.argv; wrong = 0
def say(ok, what):
    global wrong
    wrong += not ok; print(('      ' if ok else 'WRONG ') + what)
def bands(a):
    """how far the mean of small squares is from a smooth sky, on the left where no light and few stars are"""
    a = a.astype(np.float32); return float(np.median(np.abs(cv2.blur(a, (9, 9)) - cv2.GaussianBlur(a, (0, 0), 12))[150:900, 150:1500], (0, 1)).max())
def plain(b):
    """size, whether it is baseline (SOF0), and whether every part of the colour has all points"""
    at = 2
    while at + 4 < len(b):
        k, n = b[at + 1], b[at + 2] << 8 | b[at + 3]
        if 0xc0 <= k <= 0xcf and k not in (0xc4, 0xc8, 0xcc): return (b[at + 7] << 8 | b[at + 8], b[at + 5] << 8 | b[at + 6]), k == 0xc0, all(b[at + 11 + 3 * i] == 0x11 for i in range(b[at + 9]))
        at += 2 + n
def edges(a):
    """the largest step between two points beside each other in the calm part, stars and moon left out: the 99.9th of 100"""
    q = cv2.GaussianBlur(a.astype(np.float32), (0, 0), 1)[80:1000, 200:2300]; return float(np.percentile(np.abs(np.diff(q, axis=1)).max(2), 99.9))
def main(hall):
    with tempfile.TemporaryDirectory() as d:
        for f in glob.glob(R + '/lib/*.txt'): shutil.copy(f, d)
        open(d + '/p.txt', 'w').write('use picture\nfn main(d) { p = picture_of(d, 0) if kind(p) != 3 { return 1 } put(p[C_BUF]) return 0 }\n')
        for k in ('day', 'night'):
            subprocess.run([sys.executable, '-B', '-W', 'ignore', R + '/brand/make/habitat.py', k, d + '/x.png', '--jpeg', d + '/x.jpg'], check=True)
            for new, old in (('x.png', f'brand/tailorbird/habitat-{k}.png'), ('x.jpg', f'assets/wallpaper/{k}.jpg')):
                a = open(f'{d}/{new}', 'rb').read(); n = len(a) // 2; a = a[:n] + bytes([a[n] ^ 1]) + a[n + 1:] if PLANT else a; say(a == open(f'{R}/{old}', 'rb').read(), f'{old} is drawn again byte for byte')
            png = np.asarray(Image.open(f'{R}/brand/tailorbird/habitat-{k}.png').convert('RGB'))
            if PLANT: png = np.round(cv2.GaussianBlur(png.astype(np.float32), (0, 0), 12)).astype(np.uint8); png[300:900, 1600:2300:8] = 0
            say(png.shape == (2400, 3840, 3), f'{k}: 3840 x 2400'); b = bands(png); say(b < .07, f'{k}: the sky is {b:.3f} from a smooth one (without a pattern: 0.13 and more)'); e = edges(png); say(e < 14, f'{k}: the largest step in the calm part is {e:.1f} of 255')
            for name, size in ((k, (3840, 2400)), (k + '-1920', (1920, 1200))):
                f = f'{R}/assets/wallpaper/{name}.jpg'; b = open(f, 'rb').read()
                if PLANT: o = io.BytesIO(); Image.open(f).resize((size[0] - 2, size[1])).save(o, 'JPEG', quality=95, progressive=True, subsampling=2); b = o.getvalue() + bytes(2_500_000)
                s, base, full = plain(b); say(s == size and base and full and len(b) <= 2_500_000, f'{name}.jpg: {s[0]} x {s[1]}, baseline {base}, full colour {full}, {len(b):,} bytes'); open(d + '/y.jpg', 'wb').write(b)
                r = subprocess.run([hall, 'run', d + '/p.txt', d + '/y.jpg', '--allow', 'functions', '--memory', '300000000', '--steps', '1000000000000'], capture_output=True)
                if len(r.stdout) != size[0] * size[1] * 4: say(False, f'{name}.jpg cannot be read by the system {r.stderr[:80].decode()}'); continue
                x = np.abs(np.frombuffer(r.stdout, np.uint8).reshape(size[1], size[0], 4)[..., 2::-1].astype(int) - np.asarray(Image.open(f).convert('RGB'))); say(x.max() <= 4, f'{name}.jpg: the system reads the same as Pillow, but for {x.max()} of 255 at most, {x.mean():.3f} on average')
    print(wrong, 'wrong'); return (wrong != 16) if PLANT else (wrong > 0)
if __name__ == '__main__': sys.exit(main(os.path.abspath(sys.argv[1])) if len(sys.argv) > 1 else __doc__)
