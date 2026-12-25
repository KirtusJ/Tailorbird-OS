"""html.py HUMBOLDT TOKENIZER-FOLDER TREE-FOLDER [-v]: Surfbird's reader of HTML (lib/markup.txt) against the published tests:
html5lib-tests/tokenizer (https://github.com/html5lib/html5lib-tests) and wpt/html/syntax/parsing/resources (https://github.com/web-platform-tests/wpt),
where the tests for trees live today. Counts what is the same, and names every test that is not. Errors in pages are not compared: they are not reported here."""
import glob, json, os, re, shutil, struct, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..'); H, TOK, TREE = map(os.path.abspath, sys.argv[1:4]); V = '-v' in sys.argv
W = tempfile.mkdtemp()
for f in glob.glob(ROOT + '/lib/*.txt'): shutil.copy(f, W)
shutil.copy(HERE + '/html.txt', W + '/html_test.txt'); shutil.copytree(ROOT + '/assets/surf', W + '/assets/surf')
def run(tests):
    b = b''.join(struct.pack('<BBHI', how, look, len(c), len(p)) + c + p for how, look, c, p in tests); open(W + '/in', 'wb').write(b)
    r = subprocess.run([H, 'run', 'html_test.txt', 'in', '--read', '.', '--memory', '2000000000', '--steps', '1000000000000'], cwd=W, capture_output=True)
    if r.returncode: sys.exit(r.stderr.decode('utf-8', 'replace')[:2000])
    o, at = [], 0
    while at < len(r.stdout): n = struct.unpack_from('<I', r.stdout, at)[0]; o.append(r.stdout[at + 4:at + 4 + n]); at += 4 + n
    assert len(o) == len(tests), (len(o), len(tests)); return o
u8 = lambda s: s.encode('utf-8', 'surrogatepass')
# ---- things read one after the other
def lone(s): return any(0xd800 <= ord(c) < 0xe000 for c in s)
LOOK = {'Data state': 0, 'RCDATA state': 1, 'RAWTEXT state': 2, 'Script data state': 3, 'PLAINTEXT state': 4, 'CDATA section state': 5}
tests, want, left = [], [], 0
def norm(l):
    o = []
    for t in l:
        if t[0] == 'Character' and o and o[-1][0] == 'Character': o[-1] = ['Character', o[-1][1] + t[1]]
        elif t[0] == 'Character' and not t[1]: pass
        else: o.append(t)
    return o
for f in sorted(glob.glob(TOK + '/*.test')):
    for t in json.load(open(f)).get('tests', []):
        s, out = t['input'], t['output']
        if t.get('doubleEscaped'): un = lambda x: re.sub(r'\\u([0-9A-Fa-f]{4})', lambda m: chr(int(m[1], 16)), x); s = un(s); out = json.loads(json.dumps(out)); out = [[un(x) if isinstance(x, str) else {un(k): un(v) for k, v in x.items()} if isinstance(x, dict) else x for x in y] if isinstance(y, list) else y for y in out]
        if lone(s): left += len(t.get('initialStates', [0])); continue
        s = s.replace('\r\n', '\n').replace('\r', '\n')
        for st in t.get('initialStates', ['Data state']): tests.append((2, LOOK[st], u8(t.get('lastStartTag', '')), u8(s))); want.append((os.path.basename(f), t['description'], st, norm(out)))
def parse(b):
    o, i = [], 0
    def piece():
        nonlocal i
        n = struct.unpack_from('<I', b, i)[0]; i += 4 + n; return b[i - n:i].decode('utf-8', 'replace')
    while i < len(b):
        k = b[i] - 48; i += 1
        if k in (1, 2):
            n = piece(); s = b[i] - 48; c = b[i + 1]; i += 2; a = {}
            for _ in range(c): q = piece(); a[q] = piece()
            o.append(['StartTag', n, a] + [True] * s if k == 1 else ['EndTag', n])
        elif k == 3: o.append(['Character', piece()])
        elif k == 4: o.append(['Comment', piece()])
        elif k == 6: n = piece(); o.append(['PI', n])
        elif k == 5:
            n = piece(); x = []
            for _ in range(2): there = b[i] - 48; i += 1; q = piece(); x.append(q if there else None)
            odd = b[i] - 48; i += 1; o.append(['DOCTYPE', n or None, *x, not odd])
    return norm(o)
got = run(tests); good = bad = pi = 0
for w, g, t in zip(want, got, tests):
    g = parse(g)
    # NUL is a character of its own there, and dropped or replaced later
    if g == [x for x in w[3]]: good += 1
    elif any(x[0] == 'PI' for x in g) or (b'<?' in t[3] and any(x[0] == 'Comment' and x[1].startswith('?') for x in w[3])): pi += 1
    else:
        bad += 1
        if V: print('things', w[0], '|', w[1], '|', w[2], '|', t[3], '\n   want', w[3], '\n   got ', g)
print(f'things: {good} of {good + bad} the same, {bad} not. {pi} more have <? in them, which the standard reads as an instruction since 2025 and these tests as a comment. {left} have half characters in them, which UTF-8 cannot carry')
# ---- trees
tests, want = [], []
for f in sorted(glob.glob(TREE + '/*.dat')):
    for part in re.split(rb'(?:^|(?<=\n))(?=#data\n)', open(f, 'rb').read()):
        if not part.startswith(b'#data\n'): continue
        part = part.split(b'\n#description\n')[0].rstrip(b'\n') + b'\n'
        s = re.split(rb'\n?(?:^|(?<=\n))#(errors|new-errors|document-fragment|script-off|script-on|document|data)\n', b'\n' + part); d = {}
        s = {k: v for k, v in zip(s[1::2], s[2::2])}
        page = s[b'data']; c = s.get(b'document-fragment', b'').strip(); tree = s[b'document'].rstrip(b'\n') + b'\n'
        for on in ([0] if b'script-off' in s else [1] if b'script-on' in s else [0, 1]): tests.append((1 + 16 * on, 0, c, page.replace(b'\r\n', b'\n').replace(b'\r', b'\n'))); want.append((os.path.basename(f), on, tree if tree.strip() else b''))
# The published trees have the attributes of a tag in the order of their names, ours in the order of the page
def sorted_(b):
    o = []; held = []
    for l in re.split(rb'\n(?=\| )', b.rstrip(b'\n')):
        if re.match(rb'\|\s+[^\s"<][^"]*="', l) and o: held.append(l)
        else: o += sorted(held); held = []; o.append(l)
    return o + sorted(held)
got = run(tests); good = bad = 0; files = {}
for w, g, t in zip(want, got, tests):
    if sorted_(g) == sorted_(w[2]): good += 1
    else:
        bad += 1; files[w[0]] = files.get(w[0], 0) + 1
        if V: print('tree', w[0], 'scripts', w[1], 'in', t[2], t[3], '\n' + w[2].decode('utf-8', 'replace') + '-- got\n' + g.decode('utf-8', 'replace'))
print(f'trees: {good} of {good + bad} the same, {bad} not', files); shutil.rmtree(W); sys.exit(bad > 0)
