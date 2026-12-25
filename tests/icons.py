#!/usr/bin/env python3
"""Draws every icon of the list of programs with lib/icon.txt, as the system does, and beside it with cairo, which shares nothing with it.
Fails if a line of an icon cannot be read, lies outside of the square, or if the two pictures differ. Writes a sheet to look at.
usage: tests/icons.py HALL.humboldt SHEET.png [ICON...]      HALL.humboldt: made by hall/make.sh. needs numpy, pillow, cairocffi"""
import glob, os, re, shutil, subprocess, sys, tempfile
import cairocffi as cairo, numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); GROUND = 0xf4f1e8; NIGHT = 0x1d282d; SIZES = [104, 52, 48, 24, 16]
TEXT = '''use icon
# colour of the ground and size, as text; then the icon. Writes its points
fn main(n, g, d) {
    n = number(n)
    c = canvas(bytes(n * n * 4), n, n, n)
    fill(c, c[C_SIZE], number(g))
    icon(c, d, c[C_SIZE])
    put(c[C_BUF])
    return 0
}
'''
def lines(text): return [l for l in text.split('\n') if len(l) > 10 and l[1] != ' ']
def drawn(hall, folder, file, n, g):
    r = subprocess.run([hall, 'run', folder + '/one.txt', f'={n}', f'={g}', file, '--allow', 'functions'], capture_output=True)
    if r.returncode or len(r.stdout) != n * n * 4: sys.exit(f'{file}: {r.stderr.decode()}')
    return np.frombuffer(r.stdout, np.uint8).reshape(n, n, 4)[..., 2::-1].astype(int)
def judge(text, n, g):
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, n, n); c = cairo.Context(s); c.set_antialias(cairo.ANTIALIAS_BEST); c.scale(n / 1000); rgb = lambda v: [(v >> k & 255) / 255 for k in (16, 8, 0)]; c.set_source_rgb(*rgb(g)); c.paint()
    for l in lines(text):
        c.set_source_rgb(*rgb(int(l[1:7], 16))); t = re.findall(r'[A-Z]|-?\d+', l[7:]); i = 0
        while i < len(t):
            k = t[i]; i += 1; m = {'M': 2, 'L': 2, 'C': 6, 'Z': 0, 'O': 3}[k]
            while True:
                p = [int(v) for v in t[i:i + m]]; i += m
                if k == 'O': c.new_sub_path(); c.arc(*p, 0, 7); c.close_path()
                else: {'M': c.move_to, 'L': c.line_to, 'C': c.curve_to, 'Z': c.close_path}[k](*p)
                if i >= len(t) or t[i].isalpha(): break
        c.fill()
    s.flush(); return np.frombuffer(s.get_data(), np.uint8).reshape(n, -1, 4)[:, :n, 2::-1].astype(int)
def main():
    hall, sheet = os.path.abspath(sys.argv[1]), sys.argv[2]; files = sys.argv[3:] or sorted(glob.glob(HERE + '/../assets/icons/*.icon')); wrong = 0; rows = {GROUND: [], NIGHT: []}
    with tempfile.TemporaryDirectory() as d:
        for f in glob.glob(HERE + '/../lib/*.txt'): shutil.copy(f, d)
        open(d + '/one.txt', 'w').write(TEXT)
        for f in files:
            text = open(f).read(); name = os.path.basename(f)
            for l in lines(text):
                v = [int(q) for q in re.findall(r'-?\d+', l[7:])]
                if not re.fullmatch(r'#[0-9a-f]{6} [MLCZO0-9 -]+', l) or min(v) < 0 or max(v) > 1000: print(name, 'cannot be read, or lies outside:', l[:60]); wrong += 1
            if len(text) > 16000: print(name, 'is larger than 16000 bytes'); wrong += 1
            for g in rows:
                one = []
                for n in SIZES:
                    a = drawn(hall, d, f, n, g); b = judge(text, n, g); far = np.abs(a - b).max(2)
                    # single points of an edge may differ, areas may not
                    if (far > 60).mean() > .02 or far.mean() > 4: print(f'{name} at {n}: {(far > 60).mean():.1%} of the points are not as cairo draws them, {far.mean():.1f} on average'); wrong += 1
                    if n != 104 or len(files) <= 24: p = np.zeros((116, n + 12, 3), int) + [g >> 16, g >> 8 & 255, g & 255]; y = (116 - n) // 2; p[y:y + n, 6:6 + n] = a; one.append(p)
                rows[g].append(np.concatenate(one, 1))
    cols = 3; blank = lambda g: np.zeros_like(rows[g][0]) + [g >> 16, g >> 8 & 255, g & 255]; half = []
    for g, r in rows.items(): r += [blank(g)] * (-len(r) % cols); half.append(np.concatenate([np.concatenate(r[i:i + cols], 1) for i in range(0, len(r), cols)], 0))
    Image.fromarray(np.concatenate(half, 0).astype(np.uint8)).save(sheet); print(f'{len(files)} icons, {wrong} wrong'); return wrong > 0
if __name__ == '__main__': sys.exit(main() if len(sys.argv) > 2 else __doc__)
