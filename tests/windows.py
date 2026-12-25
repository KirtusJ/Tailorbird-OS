"""Every window of the system, looked at by a machine: is a text cut off, does it run into another one, does it leave the window, is there a button that does nothing?
    python3 tests/windows.py HUMBOLDT KERNEL.canary [--size 1280x800] [--scale 4] [--dark] [--press] [PROGRAM...]
It builds the system with three changes that only it knows: every text, every filled box and every place that can be clicked is written to the log as it is drawn, in points of
the program. So nothing is guessed from a picture. What is drawn is not changed. --press clicks each place once, in a window that was opened new, and says where nothing followed.
A picture of each window is kept, because a window without a fault can still be ugly. 'faulty' as a program name tests this test: a window with one fault of each kind."""
import argparse, atexit, os, re, shutil, subprocess, sys, tempfile, time
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R + '/tests')
p = argparse.ArgumentParser(); p.add_argument('humboldt'); p.add_argument('kernel'); p.add_argument('programs', nargs='*'); p.add_argument('--size', default='1280x800'); p.add_argument('--scale', type=int, default=0)
p.add_argument('--dark', action='store_true'); p.add_argument('--press', action='store_true'); p.add_argument('--image'); p.add_argument('--out', default='/tmp/windows'); A = p.parse_args()
os.makedirs(A.out, exist_ok=True); os.environ['OUT'] = A.out
import vm
ALL = 'tailorbird gallery files_ web text macaw pictures drawing calculator clock ice terminal monitor settings settings:keyboard settings:time settings:network settings:firewall settings:mcp settings:about guide'.split()

def build(to):
    T = tempfile.mkdtemp(prefix='windows-'); atexit.register(shutil.rmtree, T, True)
    for f in os.listdir(R):
        if f in ('.git', 'tailorbird.iso', 'acr', 'docs', 'tests') or f.endswith('.img'): continue
        (shutil.copytree if os.path.isdir(f'{R}/{f}') else shutil.copy)(f'{R}/{f}', f'{T}/{f}')
    shutil.copy(A.kernel, T + '/kernel.canary')
    def change(f, *pairs):
        s = open(f'{T}/{f}').read()
        for a, b in pairs:
            if a not in s: sys.exit(f'windows.py does not know {f} any more: {a[:60]}')
            s = s.replace(a, b)
        open(f'{T}/{f}', 'w').write(s)
    # a program may have 254 texts, and Tailorbird has nearly as many: so these changes use one between them, and letters are numbers
    change('lib/draw.txt', ('list(12)', 'list(15)'), ('fn fill(c, b, colour) { return', "fn fill(c, b, colour) { au_box(c, 'F', b, nil) return"),
      ('fn text(c, at, s, colour) {', '''data AU = "BEGIN END\\n@@"
fn au_put(c, t) {
    b = c[12]
    if c[13] + len(t) + 1 > len(b) { return 0 }
    paste(b, c[13], t)
    b[c[13] + len(t)] = ' '
    c[13] = c[13] + len(t) + 1
}
fn au_four(c, b) { au_put(c, decimal(bx(b) + 40000)) au_put(c, decimal(by(b) + 40000)) au_put(c, decimal(bw(b))) au_put(c, decimal(bh(b))) }
fn au_box(c, w, b, t) {
    if kind(c[12]) != 2 { return 0 }
    l = bytes(1)
    l[0] = w
    au_put(c, l)
    au_four(c, b)
    au_four(c, common(b, c[C_CLIP]))
    if kind(t) == 2 { au_put(c, t) }
    if c[13] > 0 { c[12][c[13] - 1] = 10 }
}
fn text(c, at, s, colour) {
    r = text_au(c, at, s, colour)
    h = get4(c[C_FONTS][c[C_FONT]], 0) * 4 / c[C_SCALE]
    if len(s) > 0 { au_box(c, 'T', box(bx(at), by(at) - h * 7 / 10, larger(r - bx(at), 1), h * 9 / 10), s) }
    return r
}
fn text_au(c, at, s, colour) {'''),
      ('fn plate(c, b, colours, r) {', "fn plate(c, b, colours, r) { au_box(c, 'F', b, nil)"), ('fn pill(c, b, colour, r) {', "fn pill(c, b, colour, r) { au_box(c, 'F', b, nil)"),
      ('    n -= width(c, "\\xe2\\x80\\xa6")', "    au_box(c, 'X', 0, s)\n    n -= width(c, \"\\xe2\\x80\\xa6\")"))
    change('lib/gui.txt', ('    g[G_COLOURS] = bytes(64)', '    g[G_COLOURS] = bytes(64)\n    g[G_C][12] = sheet(1 << 19)\n    g[G_C][13] = 0'),
      ('fn blank(g, colour) {', 'fn blank(g, colour) {\n    g[G_C][13] = 0'), ('fn show(g) { show_box', '''fn au_line(g, t) { h = decimal(g[G_WINDOW]) o = bytes(len(h) + len(t) + 4) paste(o, 0, AU[10 : 12]) paste(o, 2, h) o[len(h) + 2] = ' ' paste(o, len(h) + 3, t) o[len(o) - 1] = 10 log(o) }
fn au_out(g) {
    c = g[G_C]
    d = c[12]
    log(AU[9 : 10])
    n = c[13]
    au_put(c, AU[0 : 5]) au_put(c, decimal(g[G_WIDE])) au_put(c, decimal(g[G_HIGH])) au_put(c, decimal(c[C_SCALE]))
    if c[13] > n { au_line(g, d[n : c[13] - 1]) }
    c[13] = 0
    at = 0
    while at < n { e = find(d, 10, at) au_line(g, d[at : e]) at = e + 1 }
    au_line(g, AU[6 : 9])
}
fn show(g) { au_out(g) show_box'''),
      ('fn hot(g, b) {', "fn hot(g, b) {\n    au_box(g[G_C], 'H', b, nil)"),
      ('fn button_(g, b, s, w) {', "fn button_(g, b, s, w) {\n    au_box(g[G_C], 'B', b, s)"), ('fn link(g, b, s) {', "fn link(g, b, s) {\n    au_box(g[G_C], 'B', b, s)"),
      ('fn chosen(g, b, s, on) {', "fn chosen(g, b, s, on) {\n    au_box(g[G_C], 'B' + 16 * on, b, s)"), ('fn toggle(g, b, on) {', "fn toggle(g, b, on) {\n    au_box(g[G_C], 'B', b, AU[0 : 0])"), ('fn field(g, b, f, hint) {', "fn field(g, b, f, hint) {\n    au_box(g[G_C], 'E', b, hint)"))
    # Tailorbird draws its buttons itself, in its own colours
    change('programs/tailorbird.txt', ('fn press(s, b, t, w) {', "fn press(s, b, t, w) {\n    au_box(s[S_G][G_C], 'B', b, t)"))
    s = open(T + '/programs/screen.txt').read(); n = 0
    s, n = re.subn(r'set8\((s\[S_WIN\]|t), (i \* WIN|r) \+ W_BOX, ([^\n]+)\)\n', lambda m: m[0] + f'    log_place(i, get8({m[1]}, {m[2]} + W_BOX))\n', s)
    if n < 2: sys.exit('windows.py does not find where windows get their place')
    s += '\nfn log_place(i, b) { log(join("\\n@@", decimal(i), join(" PLACE ", decimal(bx(b) + 40000), " ", join(decimal(by(b) + 40000), "\\n")))) }\n'
    open(T + '/programs/screen.txt', 'w').write(s)
    L = open(T + '/system.txt').read() + 'file new/settings/models tests/console/models\nfile new/settings/partners tests/console/partners\n'
    shutil.copytree(R + '/tests/console', T + '/tests/console')
    sets = b'place\0Vancouver|Canada|British Columbia|MST7|\0zone\0-420\0' + (b'theme\0dark\0' if A.dark else b'') + (b'size\0%d\0' % A.scale if A.scale else b'')
    open(T + '/tests/console/sets', 'wb').write(sets); L += 'file new/settings/desk tests/console/sets\n'
    if 'faulty' in A.programs:
        L += 'program faulty tests/faulty.txt\n'; shutil.copy(R + '/tests/programs/faulty.txt', T + '/tests/faulty.txt'); open(T + '/assets/apps.txt', 'a').write('faulty|Faulty|A window with faults|||32\n'.replace('|||', '||'))
    open(T + '/system.txt', 'w').write(L)
    r = subprocess.run([os.path.abspath(A.humboldt), 'run', 'build.txt', 'system.txt', '--read', '.', '--allow', 'programs', '--allow', 'log', '--memory', '1800000000', '--steps', '1000000000000', '--output', to], cwd=T, capture_output=True, text=True)
    if r.returncode: sys.exit('it does not build: ' + (r.stdout + r.stderr)[-600:])

W, H = map(int, A.size.split('x')); image = A.image or A.out + '/audit.img'
if not A.image: build(image)
def start():
    global V
    more = (f' -device VGA,xres={W},yres={H},vgamem_mb=64' if W % 8 == 0 else f' -device virtio-vga,xres={W},yres={H}')
    V = vm.VM(vm.disk(image), name='audit', memory=3000, vga='none', more=more + vm.USER); V.x, V.y = W // 2, H // 2
    if not V.until('ready after', 150): sys.exit('the system did not start')
    time.sleep(2)
start()
class Frame:
    def __init__(s, win, wide, high, k): s.win, s.wide, s.high, s.k = win, wide, high, k; s.items = []
def frames(since):
    "the last whole frame of each window that was drawn after `since` letters of the log, and where windows lie"
    out, now, place = {}, {}, {}
    for l in V.log().split('\n'):
        m = re.match(r'@@(\d+) (\w+) ?(.*)', l.rstrip('\r'))
        if not m: continue
        w, k, r = int(m[1]), m[2], m[3]
        if k == 'PLACE': a = r.split(); place[w] = (int(a[0]) - 40000, int(a[1]) - 40000)
        elif k == 'BEGIN': a = [int(x) for x in r.split()]; now[w] = Frame(w, *a)
        elif k == 'END':
            if w in now: out[w] = now.pop(w); out[w].n = V.log().count('\n') if 0 else 0
        elif w in now:
            a = r.split(' ', 8)
            if len(a) < 8 or not all(x.lstrip('-').isdigit() for x in a[:8]): continue      # the last line may still be on its way
            n = [int(x) for x in a[:8]]; n[0] -= 40000; n[1] -= 40000; n[4] -= 40000; n[5] -= 40000
            now[w].items.append((k, n[:4], n[4:8], a[8] if len(a) > 8 else ''))
    return out, place
def cross(a, b): x, y = max(a[0], b[0]), max(a[1], b[1]); return x, y, min(a[0] + a[2], b[0] + b[2]) - x, min(a[1] + a[3], b[1] + b[3]) - y
NAMES = re.compile(r'^/|\.\w{2,4}$|^https?:|^[0-9a-f]{16}')       # names of files and addresses may be shortened
def faults(f, bare=False):
    out = []; I = f.items; T = [(i, *x[1:]) for i, x in enumerate(I) if x[0] == 'T' and x[3].strip()]
    for k, b, c, t in I:
        if k == 'X' and not NAMES.search(t.strip()): out.append(f'cut off to fit: "{t}"')
    for i, b, c, t in T:
        if c[2] <= 0 or c[3] <= 0: continue
        if b[0] + b[2] > c[0] + c[2] + 1 or b[0] < c[0] - 1:
            # in a line that can be typed into, text goes on behind the edge
            if not any(k == 'E' and cross(e, b)[2] > 0 and cross(e, b)[3] > 0 for k, e, _, _ in I): out.append(f'runs over the edge by {max(b[0] + b[2] - c[0] - c[2], c[0] - b[0])}: "{t}"')
        for j, b2, c2, t2 in T:
            if j <= i: continue
            x = cross(c, c2)
            if x[2] > 2 and x[3] > 3 and not any(k == 'F' and i < n < j and cross(q, x)[2] >= x[2] - 1 and cross(q, x)[3] >= x[3] - 1 for n, (k, _, q, _) in enumerate(I)): out.append(f'"{t[:60]}" and "{t2[:60]}" lie over each other')
    B = [x for x in I if x[0] in 'BE' and x[2][2] > 0 and x[2][3] > 0]
    for i, (k, b, c, t) in enumerate(B):
        if c[2] < b[2] - 1 and k == 'B': out.append(f'button "{t}" is cut by the edge of the window')
        for k2, b2, c2, t2 in B[i + 1:]:
            x = cross(c, c2)
            if x[2] > 1 and x[3] > 1: out.append(f'"{t}" and "{t2}" can be clicked at the same place')
        for j, tb, tc, tt in T:
            x = cross(c, tc)
            if tt != t and x[2] > 2 and x[3] > 3 and not cross(c, tc)[2] >= tc[2] - 1: out.append(f'"{tt[:60]}" runs into the button "{t}"')
    return list(dict.fromkeys(out))
def open_(name):
    n, _, arg = name.partition(':'); size = len(V.log())
    V.key('meta_l'); time.sleep(.6); V.type({'files_': 'Files', 'monitor': 'Task Manager', 'gallery': 'AI models', 'ice': 'Thin Ice', 'text': 'Mockingbird', 'web': 'Surfbird'}.get(n, n)); time.sleep(.3); V.key('ret')
    # a slow machine takes its time: until a window of the program has been drawn, and a moment more
    end = time.time() + 40
    while time.time() < end and not any(int(m) not in DESK for m in re.findall(r'@@(\d+) END', V.log()[size:])): time.sleep(.3)
    time.sleep(2 if n in ('macaw', 'tailorbird', 'web') else 1.2)
    if arg:
        F, P = frames(0); w = front(F)
        if w is not None:
            v = {'keyboard': 'Keyboard', 'time': 'Date and time', 'network': 'Network', 'firewall': 'Firewall', 'mcp': 'AI access (MCP)', 'about': 'About this computer', 'made': 'What Taylor made', 'models': 'AI models', 'log': 'Activity log', 'taylor': "Taylor's settings"}.get(arg, arg)
            # another window may have been left open and be drawn later than this one
            for w in [w] + [x for x in F if x not in DESK]:
                t = next((x for x in F[w].items if x[0] == 'T' and x[3] == v), None)
                if t: press(F[w], P, t[2]); time.sleep(1.2); break
def front(F):
    "the window of the program: the one that was drawn last and is none of the desk"
    order = [int(m) for m in re.findall(r'@@(\d+) END', V.log())]
    return next((w for w in reversed(order) if w in F and w not in DESK and F[w].high > 60), None)      # what is lower is a message of the desk
def press(f, P, b): x, y = P.get(f.win, (0, 0)); V.click(x + (b[0] + b[2] // 2) * f.k // 4, y + (b[1] + b[3] // 2) * f.k // 4)
F, P = frames(0); DESK = set(F)
bad = 0; seen = 0; pressed = 0; dead = []
def look(name):
    global bad, seen
    F, P = frames(0); w = front(F)
    if w is None: print(f'{name}: no window'); bad += 1; return None
    f = F[w]; seen += 1; V.picture().save(f'{A.out}/{name.replace(":", "-")}.png'); L = faults(f)
    if f.wide * f.k // 4 > W or f.high * f.k // 4 > H: L.append('the window is larger than the screen')
    for l in L: print(f'{name}: {l}')
    bad += bool(L); return f
def close():
    for _ in range(3):
        n = len(V.log()); V.key('alt-f4'); time.sleep(.5)
        break
# the list of programs first
V.key('meta_l'); time.sleep(1); F, P = frames(0); m = [w for w in F if w not in DESK]
if m:
    for l in faults(F[m[0]]): print('list of programs:', l); bad += 1
    V.picture().save(A.out + '/menu.png')
V.key('esc'); time.sleep(.4)
for name in A.programs or ALL:
    open_(name); f = look(name)
    if A.press and f:
        spots = [x for x in f.items if x[0] == 'B' and x[2][2] > 6 and x[2][3] > 6]
        for s in spots:
            F, P = frames(0); w = front(F); before = [i[0:1] + i[2:] for i in F[w].items] if w in F else []; n = V.log().count('\n'); wins = set(F)
            at = len(V.log()); press(f, P, s[2]); pressed += 1; end = time.time() + 6
            # until something is different. A message of the desk counts too, or another window that was drawn
            while True:
                time.sleep(.7); F2, _ = frames(0); w2 = front(F2); after = [i[0:1] + i[2:] for i in F2[w2].items] if w2 in F2 else []
                if any(int(m) != w and int(m) not in DESK for m in re.findall(r'@@(\d+) END', V.log()[at:])): after = None
                if after != before or time.time() > end or not V.on(): break
            if after == before and w2 == w and set(F2) == wins and V.on(): dead.append(f'{name}: "{s[3]}"')
            if not V.on(): sys.exit(f'{name}: "{s[3]}" switched the computer off')
            for _ in range(2 if w2 != w else 1): close()
            V.key('esc'); time.sleep(.2); close(); open_(name); F, P = frames(0); w = front(F); f = F.get(w, f)
    close(); V.key('esc'); time.sleep(.3)
for d in dead: print('nothing happens:', d)
stopped = [l for l in V.log().split('\n') if 'stopped' in l and '@@' not in l]
for l in stopped: print(l)
print(f'{seen} windows on {W}x{H}, {bad} with faults' + (f', {pressed} places pressed, {len(dead)} without effect' if A.press else '') + f', {len(stopped)} programs stopped')
V.p.kill(); sys.exit(bool(bad or dead or stopped))
