#!/usr/bin/env python3
"""Draws everything in brand/mockingbird, brand/surfbird and brand/macaw anew: first the flat SVGs, then the pictures, then what the system carries.
A tool for whoever draws. The system uses the pictures it writes and none of these programs.

usage: make.py LibreBodoni-Regular.ttf [mockingbird surfbird macaw]
needs python 3, numpy, scipy, pillow, fonttools, shapely, cairocffi and opencv-python-headless. The other letters are those in assets/fonts."""
import hashlib, os, struct, subprocess, sys, zlib
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE); sys.dont_write_bytecode = True; os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
from enamel import Picture, cv2, save, straight
from flat import Letters, Svg
WHO = {'mockingbird': ('Mockingbird', 'scout'), 'surfbird': ('Surfbird', 'kai'), 'macaw': ('Macaw', 'rodrick')}
FONT = sys.argv[1]; ALL = sys.argv[2:] or list(WHO); PLEX = '../../assets/fonts/IBMPlex'
def light(name, w, over=2): return Picture(open(name).read(), os.path.dirname(name)).draw(w, None, over)
def small(q, w, h): return cv2.resize(q, (w, h), interpolation=cv2.INTER_AREA)
def sprite(q, name):
    """what lib/sprite.txt reads: TP01, width, height, then blue, green, red and how much is seen, packed"""
    q = straight(q); h, w = q.shape[:2]; open(name, 'wb').write(b'TP01' + struct.pack('<II', w, h) + zlib.compress(np.ascontiguousarray(q[..., [2, 1, 0, 3]]).tobytes(), 9))
def wordmark(folder, name, dark):
    """the emblem and the name on one of the two grounds, as everybody in the family has them. A long name gets smaller letters; all stand on line 239"""
    W, H, side, gap = 1440, 360, 304, 48; f = Letters(FONT); wide = lambda em: f.word(name, 0, 0, em, 6)[1]; em = min(211, 211 * (W - side - gap - 78) / wide(211)); left = round((W - side - gap - wide(em)) / 2)
    a, b, ink = ('#142f45', '#081726', '#f8f6ef') if dark else ('#f2f5f4', '#fffcf5', '#102437'); k = (3 * W + 2 * H) / 13
    s = Svg(name, (0, 0, W, H), f'The wordmark on a {"dark" if dark else "light"} ground. Written by make/make.py', {'ground': (a, b, (0, 0, round(3 * k, 2), round(2 * k, 2)))}); s.put(f'M 0 0 L {W} 0 L {W} {H} L 0 {H} Z', 'ground')
    s.out.append(f'<image href="mascot-1024.png" x="{left}" y="28" width="{side}" height="{side}"/>'); s.put(f.word(name, left + side + gap, 239, em, 6)[0], ink); n = f'{folder}/{"dark" if dark else "light"}'; open(n + '.svg', 'w').write(s.text()); save(light(n + '.svg', W, 4), n + '.png')
def letters(name, high, ink, out):
    """the name alone, for a bar of the system"""
    f = Letters(FONT); d, w = f.word(name, 0, 0, 1000, 6); s = Svg(name, (-10, -760, w + 20, 1000)); s.put(d, ink); q = Picture(s.text()).draw(round((w + 20) * high / 1000), high, 6); sprite(q, out)
for k in ALL:
    name, who = WHO[k]; d = f'../{k}'; os.makedirs(d + '/system', exist_ok=True)
    subprocess.run([sys.executable, who + '.py', f'{d}/{who}.svg', FONT], check=True, stderr=subprocess.DEVNULL)
    big = light(f'{d}/{who}.svg', 1024); save(big, d + '/mascot-1024.png'); save(small(big, 512, 512), d + '/mascot.png'); save(small(big, 64, 64), d + '/icon.png')
    if k == 'macaw': save(small(big, 200, 200), d + '/window.png')
    wordmark(d, name, False); wordmark(d, name, True)
    for z in (24, 44, 96, 160): sprite(small(big, z, z), f'{d}/system/mark{z}.sprite')
    letters(name, 28, '#f8f6ef', d + '/system/name-dark.sprite'); letters(name, 28, '#102437', d + '/system/name-light.sprite')
subprocess.run([sys.executable, 'scenes.py', FONT, PLEX + 'Sans-Regular.ttf', PLEX + 'Mono-Regular.ttf'], check=True, stderr=subprocess.DEVNULL)
subprocess.run([sys.executable, 'icons.py', '../../assets/icons'], check=True)
for k in ALL:
    d = f'../{k}'; save(light(d + '/banner.svg', 1600), d + '/banner.png'); q = light(d + '/about.svg', 480, 4); save(q, d + '/about.png')
    # about.png may have 120 KB. Without the last bit of each colour it is smaller, and nobody sees the difference
    if os.path.getsize(d + '/about.png') > 118000: p = straight(q)[..., :3]; Image.fromarray(np.minimum((p.astype(int) + 1) // 2 * 2, 255).astype(np.uint8)).save(d + '/about.png', optimize=True)
    files = sorted(os.path.relpath(os.path.join(r, n), d) for r, _, m in os.walk(d) for n in m if n not in ('SHA256SUMS', 'README.md', 'colours.txt'))
    open(d + '/SHA256SUMS', 'w').write(''.join(f'{hashlib.sha256(open(f"{d}/{n}", "rb").read()).hexdigest()}  {n}\n' for n in files)); print(k, len(files), 'files')
