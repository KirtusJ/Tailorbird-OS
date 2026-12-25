"""style.py HUMBOLDT PAGES-FOLDER [NAME...] [-v]: which style has every element of the saved pages? Google Chrome (getComputedStyle) and Surfbird (lib/css.txt, lib/style.txt)
have to say the same. Compared are properties whose computed value does not depend on the layout."""
import glob, os, re, shutil, struct, subprocess, sys, tempfile, collections
import lxml.html
from chrome import *
PROPS = 'display position float clear color background-color font-size font-weight font-style text-align text-transform white-space list-style-type visibility box-sizing overflow-x overflow-y z-index opacity flex-direction flex-wrap justify-content align-items flex-grow flex-shrink order border-top-width border-left-width border-top-style border-bottom-color text-decoration-line letter-spacing cursor border-collapse text-overflow object-fit word-break overflow-wrap max-width text-indent'.split()
H = os.path.abspath(sys.argv[1]); PAGES = os.path.abspath(sys.argv[2]); V = '-v' in sys.argv; names = [a for a in sys.argv[3:] if a != '-v'] or sorted(os.listdir(PAGES))
W = tempfile.mkdtemp()
for f in glob.glob(ROOT + '/lib/*.txt'): shutil.copy(f, W)
shutil.copy(HERE + '/style.txt', W + '/style_test.txt'); shutil.copytree(ROOT + '/assets/surf', W + '/assets/surf')
JS = '''(ps) => { const o = []; const cv = document.createElement('canvas').getContext('2d', {willReadFrequently: true});
 const w = document.createTreeWalker(document, NodeFilter.SHOW_ELEMENT); let n; while (n = w.nextNode()) { const s = getComputedStyle(n); o.push([n.nodeName, ...ps.map(p => s.getPropertyValue(p))]); } return o; }'''
def colour(t):
    m = re.fullmatch(r'rgba?\(([\d.]+), ([\d.]+), ([\d.]+)(?:, ([\d.]+))?\)', t)
    if m: return tuple(round(float(x)) for x in m.groups()[:3]) + (float(m[4]) if m[4] else 1.0,)
def same(p, a, b):
    """a: Chrome, b: ours"""
    if a == b: return True
    if b.startswith('#') and len(b) == 9:
        c = colour(a); x = int(b[1:], 16)
        if c is None: return None                # a kind of colour this judge does not calculate
        q = ((x >> 16) & 255, (x >> 8) & 255, x & 255, (x >> 24) / 255)
        return abs(q[3] - c[3]) < .006 and (c[3] < .005 or all(abs(i - j) <= 1 for i, j in zip(q, c)))
    n = lambda t: float(re.match(r'-?[\d.e-]+', t)[0]) if re.match(r'-?\d', t) else None
    if n(a) is not None and n(b) is not None: return abs(n(a) - n(b)) < .02 + abs(n(a)) * .0005 and ('%' in a) == ('%' in b)
    if p == 'letter-spacing' and a == 'normal' and b in ('0px', 'normal'): return True
    if p == 'max-width' and b == 'calc' and ('calc' in a or 'min(' in a or 'max(' in a or 'clamp' in a): return True
    if p in ('overflow-x', 'overflow-y') and a == 'clip': return None                # its own sheet for pictures and fields says so
    if p == 'white-space' and b == 'pre-line': return None
    if a in ('flow-start', 'flow-end'): a = 'flex-' + a[5:]
    return {'-webkit-sticky': 'sticky', 'start': 'start'}.get(a, a) == b
c = Chrome(1000, 700); total = wrong = 0; by = collections.Counter()
for name in names:
    s = Saved(os.path.join(PAGES, name)); g = c.open(s, pictures=False); r = g.evaluate(JS, PROPS)
    # the sheets in the order Chrome has them, with those they import in their place
    sheets = []
    def add(text, base, media, deep=0):
        for m in re.finditer(r'''@import\s+(?:url\(\s*)?['"]?([^'")\s;]+)['"]?\s*\)?\s*([^;]*);''', re.sub(r'/\*.*?\*/', '', text, flags=re.S)):
            x = s.get(urljoin(base, m[1]))
            if x and deep < 4: add(x[0].decode('utf-8', 'replace'), urljoin(base, m[1]), m[2].strip(), deep + 1)
        sheets.append((f'@media {media} {{' + text + '\n}' if media and media != 'all' else text).encode())
    for e in g.query_selector_all('style, link[rel~="stylesheet" i]'):
        x = e.evaluate("e => [e.tagName, e.href || '', e.media || '', e.textContent, !!e.closest('svg'), e.disabled || (e.rel || '').includes('alternate')]")
        if x[5] and x[0] != 'STYLE': continue
        if x[0].upper() == 'STYLE': add(x[3], s.url, x[2])
        else:
            y = s.get(x[1])
            if y: add(y[0].decode('utf-8', 'replace'), x[1], x[2])
    body = s.get(s.url)[0]; g.close(); open(W + '/page', 'wb').write(body); open(W + '/sheets', 'wb').write(b''.join(struct.pack('<I', len(x)) + x for x in sheets))
    q = subprocess.run([H, 'run', 'style_test.txt', 'page', 'sheets', '=' + ''.join(p + ' ' for p in PROPS), '=1000 700 0', '--read', '.', '--allow', 'time', '--allow', 'log', '--memory', '2147483647', '--steps', '1000000000000'], cwd=W, capture_output=True)
    if q.returncode: print(name, 'stopped:', q.stderr.decode('utf-8', 'replace')[:300]); wrong += 1; continue
    l = [x.split('\t') for x in q.stdout.decode('utf-8', 'replace').split('\n')[:-1]]; bad = collections.Counter(); show = []
    if len(l) != len(r) or any(a[0].lower() != b[0].lower() for a, b in zip(r, l)): k = next((i for i, (a, b) in enumerate(zip(r, l)) if a[0].lower() != b[0].lower()), min(len(l), len(r))); print(name, 'other elements', len(r), len(l), 'from', k, [a[0] for a in r[k:k + 4]], [a[0] for a in l[k:k + 4]])
    n = 0
    for i, (a, b) in enumerate(zip(r, l)):
        if a[1] == '' or a[0] in ('NOSCRIPT',): continue
        for p, x, y in zip(PROPS, a[1:], b[1:]):
            z = same(p, x, y)
            if z is None: continue
            n += 1
            if not z:
                bad[p] += 1
                if V and len([1 for t in show if t[2] == p]) < 4: show.append((i, a[0], p, x, y))
    total += n; wrong += sum(bad.values()); by.update(bad); print(f'{name}: {sum(bad.values())} of {n} other', dict(bad.most_common(8)), q.stderr.decode().strip())
    for t in show: print('    ', *t)
c.end(); print(f'{wrong} of {total} values are not those of Chrome ({100 * wrong / max(total, 1):.3f} %)', dict(by.most_common(12))); shutil.rmtree(W)
