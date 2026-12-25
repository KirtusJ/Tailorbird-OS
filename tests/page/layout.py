"""layout.py HUMBOLDT [PAGES-FOLDER] [NAME...] [-v] [-w WIDTH]: where does every element of a page stand? Google Chrome (getBoundingClientRect) and Surfbird
(lib/layout.txt) have to say the same, within one point. Without a folder: the small pages in tests/page/cases, one for each thing a page can ask for.
With one: the saved real pages. For each page: how many elements are in their place, and the first ones that are not though what holds them is."""
import collections, glob, os, shutil, struct, subprocess, sys, tempfile
from chrome import *
from sheets import sheets_of
args = sys.argv[1:]; V = '-v' in args; args = [a for a in args if a != '-v']; WIDE = 1000
if '-w' in args: i = args.index('-w'); WIDE = int(args[i + 1]); del args[i:i + 2]
H = os.path.abspath(args[0]); PAGES = os.path.abspath(args[1]) if len(args) > 1 and os.path.isdir(args[1]) else None; names = args[2:] if PAGES else args[1:]
W = tempfile.mkdtemp()
for f in glob.glob(ROOT + '/lib/*.txt'): shutil.copy(f, W)
shutil.copy(HERE + '/layout.txt', W + '/layout_test.txt'); shutil.copytree(ROOT + '/assets/surf', W + '/assets/surf')
for a, b in (('sans', 'Sans-Regular'), ('bold', 'Sans-SemiBold'), ('mono', 'Mono-Regular'), ('serif', 'Serif-Medium')): shutil.copy(f'{ROOT}/assets/fonts/IBMPlex{b}.ttf', f'{W}/assets/surf/{a}')
r = subprocess.run([H, 'make', 'layout_test.txt', 'layout.hb'], cwd=W, capture_output=True, text=True)
if r.returncode: sys.exit(r.stderr)
JS = '''() => { const o = [], p = []; const w = document.createTreeWalker(document, NodeFilter.SHOW_ELEMENT); let n; const ids = new Map(); let i = 0;
 while (n = w.nextNode()) { ids.set(n, i++); const r = n.getBoundingClientRect(); const has = n.getClientRects().length > 0; const up = ids.has(n.parentNode) ? ids.get(n.parentNode) : -1;
  o.push([n.nodeName.toLowerCase(), has ? [r.left + scrollX, r.top + scrollY, r.width, r.height] : null, up, (n.id ? '#' + n.id : '') + (typeof n.className == 'string' && n.className ? '.' + n.className.trim().split(/\\s+/).join('.') : ''), n.closest('svg') && n.nodeName.toLowerCase() != 'svg' ? 1 : 0]);
  if (n.nodeName == 'IMG') p.push([n.naturalWidth, n.naturalHeight]); }
 return [o, p]; }'''
SKIP = {'br', 'option', 'optgroup', 'wbr', 'area', 'source', 'col', 'colgroup', 'noscript', 'legend'}
def judge(c, name, s):
    g = c.open(s); els, pics = g.evaluate(JS); sh = sheets_of(g, s); g.close()
    for k, v in (('page', s.get(s.url)[0]), ('sheets', b''.join(struct.pack('<I', len(x)) + x for x in sh)), ('pics', b''.join(b'%d %d\n' % tuple(p) for p in pics))): open(W + '/' + k, 'wb').write(v)
    q = subprocess.run([H, 'run', 'layout.hb', 'page', 'sheets', 'pics', f'={WIDE} 700 0', '--read', '.', '--allow', 'time', '--allow', 'log', '--memory', '2147483647', '--steps', '1000000000000'], cwd=W, capture_output=True)
    if q.returncode: print(name, 'stopped:', q.stderr.decode('utf-8', 'replace')[:300]); return 0, 1, 0
    out = [l.split(' ') for l in q.stdout.decode('utf-8', 'replace').split('\n')[:-1]]; n = good = 0; ok = {}; first = []; size = 0
    if len(out) != len(els): print(name, 'other elements', len(els), len(out)); return 0, 1, 0
    for i, ((t, r, up, what, insvg), l) in enumerate(zip(els, out)):
        mine = None if l[1] == '-' else [int(x) / 64 for x in l[1:5]]
        if t in SKIP or insvg: ok[i] = ok.get(up, True); continue
        if r is None and (mine is None or mine[2] == 0 and mine[3] == 0): continue
        n += 1; same = r is not None and mine is not None and all(abs(a - b) <= 1 for a, b in zip(r, mine)); ok[i] = same; good += same
        size += r is not None and mine is not None and all(abs(a - b) <= 1 for a, b in zip(r[2:], mine[2:]))
        if not same and ok.get(up, True): first.append((i, t + what[:60], [round(x, 1) for x in r] if r else None, [round(x, 1) for x in mine] if mine else None))
    print(f'{name}: {good} of {n} in their place ({100 * good / max(n, 1):.1f} %), {size} as large.', q.stderr.decode().strip() if PAGES else '')
    if V:
        for f in first[:int(os.environ.get('N', 12))]: print('    ', *f)
    return good, n, size
if __name__ == '__main__':
    c = Chrome(WIDE, 700); a = b = z = 0
    if PAGES: todo = [(n, Saved(os.path.join(PAGES, n))) for n in names or sorted(os.listdir(PAGES))]
    else: todo = [(os.path.basename(f)[:-5], Made(open(f, encoding='utf-8').read())) for f in sorted(glob.glob(HERE + '/cases/*.html')) if not names or os.path.basename(f)[:-5] in names]
    for name, s in todo:
        try: x, y, w = judge(c, name, s)
        except Exception as e: print(name, 'could not be judged:', str(e)[:200]); continue
        a += x; b += y; z += w
    c.end(); shutil.rmtree(W); print(f'{a} of {b} elements stand where Chrome puts them ({100 * a / max(b, 1):.2f} %), {z} are as large')
