#!/usr/bin/env python3
"""Copying, moving, the trash and deleting, on this computer and on a stick, against a model that shares nothing with them.
carry.py HUMBOLDT KERNEL.canary [SEED] [ORDERS]     afterwards fsck.vfat and mtools look at the stick"""
import copy, os, random, re, subprocess, sys, time
from vm import VM, OUT, disk, USER
H, K = map(os.path.abspath, sys.argv[1:3]); seed = int(sys.argv[3]) if len(sys.argv) > 3 else 1; many = int(sys.argv[4]) if len(sys.argv) > 4 else 60
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); T = R + '/tests/tmp'; os.makedirs(T, exist_ok=True); r = random.Random(seed); bad = []; serial = 0
STICK = '/disks/HOLIDAY'; ROOTS = ('/notes', '/downloads', STICK)
def content(n):
    "bytes that differ from file to file at both ends"
    global serial; serial += 1; a = b'<%010d' % serial; return (a + bytes(65 + i % 26 for i in range(max(0, n - 24))) + a[1:] + b'>')[:max(n, 24)]
# the model: a folder is a dict, a file is bytes
tree = {'notes': {'Welcome.txt': b''}, 'downloads': {}, 'stick': {}}
def at(p):
    parts = p.strip('/').split('/'); d = tree
    if parts[0] == 'disks': parts = ['stick'] + parts[2:]
    for x in parts:
        if not isinstance(d, dict) or x not in d: return None
        d = d[x]
    return d
def split(p): a, _, b = p.rpartition('/'); return a, b
def has(folder, n, p): return any(x.lower() == n.lower() for x in folder) if p.startswith('/disks/') else n in folder
def free(p, n):
    f = at(p); base, dot, end = n.rpartition('.'); m = n; k = 1
    if not base: base, dot, end = n, '', ''
    while has(f, m, p + '/'): k += 1; m = f'{base} {k}{dot}{end}'
    return m
trash = {}                 # number: (old path, node)
def model(what, to, names):
    "does it in the model. True: carry.txt should have nothing to say"
    fine = True
    if what == 'empty': trash.clear(); return True
    for n in names:
        d, b = split(n); node = at(n) if not n.startswith('/trash/') else None
        if what in ('copy', 'move'):
            if node is None: fine = False; continue
            if what == 'move' and d == to: continue
            if (to + '/').startswith(n + '/'): fine = False; continue
            if to.startswith('/disks/') and not (what == 'move' and n.startswith('/disks/')) and sum(map(len, files(node))) + sum(map(len, files(tree['stick']))) > 64_000_000: fine = False; continue
            m = free(to, b); at(to)[m] = copy.deepcopy(node)
            if what == 'move': del at(d)[b]
        if what == 'trash':
            if n.startswith('/disks/') or node is None: fine = False; continue
            k = 1
            while k in trash: k += 1
            trash[k] = (n, node); del at(d)[b]
        if what == 'delete':
            if n.startswith('/trash/'): trash.pop(int(b), None); continue
            if node is None: fine = False; continue
            del at(d)[b]
        if what == 'back':
            k = int(b)
            if k not in trash: fine = False; continue
            old, node = trash.pop(k); d, b = split(old); f = at('/' + d.strip('/').split('/')[0])
            for x in d.strip('/').split('/')[1:]: f = f.setdefault(x, {})
            f[free(d, b)] = node
    return fine
def files(n): return [n] if not isinstance(n, dict) else [f for v in n.values() for f in files(v)]
def lines(p, n):
    o = []
    for k, v in n.items():
        if isinstance(v, dict): o += [f'{p}/{k}|folder'] + lines(f'{p}/{k}', v)
        else: o.append(f'{p}/{k}|' + f'{len(v)}|{(v[:12] + v[-12:]).decode()}')
    return o
def everything(): return sorted(lines('/notes', tree['notes']) + lines('/downloads', tree['downloads']) + lines(STICK, tree['stick']))
# Everything comes from the stick, where mtools put it
made = {'Letters/To Anna.txt': 30, 'Letters/Old/to Ben.txt': 1000, 'a.txt': 70000, 'no end': 50, '.hidden': 25, 'two.dots.txt': 4096, 'Straße 1.txt': 100, 'middle.bin': 5_000_000, 'large.bin': 36_000_000, 'Photos/Hill.jpg': 200_000, 'Photos/Sea.jpg': 131072, 'README.TXT': 512, 'readme too.md': 3000}
img = OUT + 'carry_stick.img'; subprocess.run(['rm', '-rf', T + '/carry'], check=True); os.makedirs(T + '/carry/Letters/Old/nothing in it'); tree['stick'] = {'Letters': {'Old': {'nothing in it': {}}}}
for p, n in made.items():
    b = content(n); d, x = split(p); f = tree['stick']
    for y in filter(None, d.split('/')): f = f.setdefault(y, {})
    f[x] = b; os.makedirs(f'{T}/carry/{d}', exist_ok=True); open(f'{T}/carry/{p}', 'wb').write(b)
subprocess.run(f'rm -f {img}; truncate -s 64M {img}; mkfs.vfat -F 32 -n HOLIDAY {img} > /dev/null; cd {T}/carry; mcopy -s -i {img} * .hidden ::/', shell=True, check=True, env={**os.environ, 'LC_ALL': 'C.UTF-8'})
S = STICK + '/'; orders = [('delete', '', ['/notes/Welcome.txt']), ('copy', '/downloads', [S + 'large.bin']), ('copy', STICK, ['/downloads/large.bin']), ('move', STICK, ['/downloads/large.bin']), ('move', '/notes', [S + 'large.bin']), ('trash', '', ['/notes/large.bin']), ('empty', '', []), ('delete', '', ['/downloads/large.bin']),
    ('copy', '/notes', [S + x for x in tree['stick'] if x != 'large.bin']), ('copy', '/downloads', [S + 'a.txt', S + 'Photos']), ('copy', '/notes', ['/notes/Letters', '/notes/no end', '/notes/.hidden', '/notes/two.dots.txt']), ('copy', '/notes/Letters', ['/notes/Letters']), ('move', '/notes/Letters/Old', ['/notes/Letters']),
    ('move', STICK, [S + 'Letters/Old/to Ben.txt']), ('move', S + 'Letters', [S + 'Letters']), ('trash', '', ['/notes/a.txt', S + 'a.txt', '/downloads/Photos/Sea.jpg']), ('trash', '', ['/downloads/Photos']), ('back', '', ['/trash/2']), ('copy', '/notes', ['/downloads/a.txt']), ('back', '', ['/trash/1', '/trash/9']), ('delete', '', ['/trash/3']), ('trash', '', ['/notes/not there'])]
wanted = []
def folders(p, n): return [p] + [x for k, v in n.items() if isinstance(v, dict) for x in folders(p + '/' + k, v)]
def does(o): fine = model(*o); wanted.append((o, fine, everything(), len(trash)))
for o in orders: does(o)
# and then whatever chance brings
while len(wanted) < len(orders) + many and everything():
    dirs = [d for p in ROOTS for d in folders(p, at(p))]; things = [d + '/' + x for d in dirs for x in at(d)]; w = r.choice('copy copy move move move trash trash back back delete empty'.split())
    if w == 'empty' and r.random() < .7 or w == 'back' and not trash: continue
    n = [f'/trash/{r.choice(list(trash))}'] if w == 'back' or w == 'delete' and trash and r.random() < .4 else r.sample(things, min(len(things), r.choice((1, 1, 2, 4)))) if w != 'empty' else []
    n = [x for x in n if not any(x.startswith(y + '/') for y in n)]; to = r.choice(dirs) if w in ('copy', 'move') else ''
    # long names have a test of their own, and the disks stay far from full
    if max(map(len, n + [''])) + len(to) > 60 or w == 'copy' and sum(len(f) for x in n for f in files(at(x))) + sum(map(len, files(tree))) > 45_000_000: continue
    does((w, to, n))
open(T + '/carry_try', 'w').write(''.join(f'{w}|{to}|{"".join(x + ";" for x in n)}\n' for (w, to, n), *_ in wanted))
l = open(R + '/system.txt').read().replace('program start programs/start.txt', 'program start tests/programs/carry_try.txt\nprogram start_ programs/start.txt') + 'file new/settings/carry_try tests/tmp/carry_try\n'; open(R + '/carry.list', 'w').write(l); i = OUT + 'carry.img'
(open(K, 'rb').read() == open(R + '/kernel.canary', 'rb').read()) or subprocess.run(['cp', K, R + '/kernel.canary'])
q = subprocess.run([H, 'run', 'build.txt', 'carry.list', '--read', '.', '--allow', 'programs', '--allow', 'log', '--memory', '1800000000', '--steps', '1000000000000', '--output', i], cwd=R, capture_output=True, text=True); os.remove(R + '/carry.list'); q.returncode and sys.exit(q.stdout[-300:] + q.stderr[-300:])
os.truncate(i, os.path.getsize(i) + (300 << 20)); v = VM(disk(i, keep=True), name='carry', memory=2000, more=USER + f' -device qemu-xhci,id=u -drive format=raw,file={img},if=none,id=s1 -device usb-storage,bus=u.0,drive=s1'); v.until('CARRY DONE', 500); L = v.log().replace('\r', ''); v.end()
got = ('S 0|' + L.split('S 0|', 1)[-1]).split('\nE\n'); good = 0
for k, (o, fine, want, t) in enumerate(wanted):
    m = re.search(r'^S (\d+)\|(\d+)\|(.*)$', got[k], re.M) if k < len(got) else None
    if not m: print('WRONG', k, o, 'no answer'); bad.append(k); break
    have = sorted(re.findall(r'^T (.*)$', got[k], re.M)); n = re.findall(r'^L (\d+)$', got[k], re.M); why = []; '-v' in sys.argv and m[3] and print(k, o[0], m[3])
    if m[1] != str(k) or m[2] != '0': why.append(f'stopped with {m[2]}')
    if (m[3] == '') != fine: why.append(f'says {m[3]!r}, and should {"say nothing" if fine else "say what went wrong"}')
    if have != want: why.append(f'too much {sorted(set(have) - set(want))[:4]} missing {sorted(set(want) - set(have))[:4]}')
    if int(n[0] if n else 0) != t: why.append(f'{n} lines in the list of the trash instead of {t}')
    if why: print('WRONG', k, o, *why, sep='\n      '); bad.append(k); break          # what comes after stands on this one
    good += 1
print(good, 'orders of', len(wanted), 'left everything as the model says')
f = subprocess.run(['fsck.vfat', '-n', img], capture_output=True, text=True); f.returncode and bad.append('fsck'); print(f.stdout.strip().split('\n')[-1], 'code', f.returncode)
if not bad:
    subprocess.run(f'rm -rf {T}/carried; mkdir {T}/carried; mcopy -s -n -i {img} "::*" {T}/carried/', shell=True, env={**os.environ, 'LC_ALL': 'C.UTF-8'}, stderr=subprocess.DEVNULL)
    def there(p): return {x: there(p + '/' + x) if os.path.isdir(p + '/' + x) else open(p + '/' + x, 'rb').read() for x in os.listdir(p)}
    same = there(T + '/carried') == tree['stick']; print('mtools reads every byte on the stick as it should be' if same else 'WRONG: mtools reads something else on the stick'); same or bad.append('mtools')
print(len(bad), 'wrong'); sys.exit(bool(bad))
