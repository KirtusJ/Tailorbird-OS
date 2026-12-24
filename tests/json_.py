#!/usr/bin/env python3
"""lib/json.txt against Python's own json: whether a text is JSON, what lies on a path, and quoting. json_.py [RUNS] [SEED]"""
import json, os, random, shutil, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); H = os.environ.get('HUMBOLDT', ROOT + '/../humboldt/humboldt')
N = int(sys.argv[1]) if len(sys.argv) > 1 else 3000; random.seed(int(sys.argv[2]) if len(sys.argv) > 2 else 1)
d = tempfile.mkdtemp(); shutil.copy(ROOT + '/lib/json.txt', d); shutil.copy(ROOT + '/tests/programs/json.txt', d + '/t.txt')
subprocess.run([H, 'make', d + '/t.txt', '--output', d + '/t.hb'], check=True, stdout=subprocess.DEVNULL)
def run(a, b):
    open(d + '/a', 'wb').write(a); r = subprocess.run([H, 'run', d + '/t.hb', d + '/a', '=' + b], capture_output=True)
    if r.returncode: print('it stopped', a, b, r.stderr); sys.exit(1)
    return r.stdout
S = ['', 'a', 'content', 'äöü€', '😀 x', '"\\/', '\n\t\x01', 'delta', '{', '],', '0']
def value(k):
    c = random.randrange(8 if k else 5)
    if c == 0: return random.choice(S)
    if c == 1: return random.choice([0, 7, -12, 1.5, 1e9, -0.25, 123456789012])
    if c == 2: return random.choice([True, False, None])
    if c in (3, 4): return random.choice(S) + random.choice(S)
    if c in (5, 6): return {random.choice(['a', 'b', 'content', 'delta', '0', 'x y']): value(k - 1) for _ in range(random.randrange(4))}
    return [value(k - 1) for _ in range(random.randrange(4))]
def paths(v, p=()):
    yield p, v
    for k, w in (v.items() if isinstance(v, dict) else enumerate(v) if isinstance(v, list) else ()): yield from paths(w, p + (str(k),))
def strict(t):
    try: json.loads(t, parse_constant=lambda c: 1 / 0); return True
    except Exception: return False
wrong = said = 0
for i in range(N):
    v = value(4); t = json.dumps(v, ensure_ascii=random.random() < .5, indent=random.choice([None, 1]))
    if i % 3 == 0:
        # damaged somewhere: only the reader and Python have to agree, except about how numbers and the marks behind \ may look
        b = bytearray(t.encode()); [b.__setitem__(random.randrange(len(b)), random.choice(b'{}[],:"x1 ')) for _ in range(random.randrange(1, 3)) if b]; b = bytes(b)
        try: s = b.decode()
        except UnicodeDecodeError: continue
        r = run(b, '?') == b'1'
        if strict(s) and not r: wrong += 1; print('good, and refused:', s[:200])
        if r and not strict(s): said += 1
        continue
    p, w = random.choice(list(paths(v)))
    if any('.' in x for x in p): continue
    r = run(t.encode(), '.'.join(p)); got = json.loads(r[1:].split(b'\0')[0]) if r[:1] == b'v' else 'none at all'
    if got != w or isinstance(w, str) and r.split(b'\0', 1)[1] != w.encode(): wrong += 1; print('wrong', t[:200], p, r[:100])
    if i % 5 == 0:
        q = (random.choice(S) + random.choice(S)).encode()
        if json.loads(run(q, 'q')) != q.decode(): wrong += 1; print('quoted wrong', q)
print(f'{N} texts, {wrong} wrong; {said} damaged ones taken that Python refuses'); sys.exit(wrong > 0)
