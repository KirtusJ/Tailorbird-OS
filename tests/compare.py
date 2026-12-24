#!/usr/bin/env python3
"""What changed between two texts (engine/compare.txt) against Python: the longest common row of lines, and whether what is marked is one.
compare.py CANARY [HOW MANY] [SEED]"""
import ctypes, os, random, subprocess, sys, tempfile, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); C = sys.argv[1]; HOW = int(sys.argv[2]) if len(sys.argv) > 2 else 5000; r = random.Random(int(sys.argv[3]) if len(sys.argv) > 3 else 1); d = tempfile.mkdtemp()
subprocess.run([C, 'make', os.environ.get('COMPARE', ROOT + '/engine/compare.txt'), '-o', d + '/c.canary'], check=True, stdout=subprocess.DEVNULL); subprocess.run([C, 'object', d + '/c.canary', '-o', d + '/c.o'], check=True); subprocess.run(['gcc', '-shared', '-o', d + '/c.so', d + '/c.o'], check=True)
lib = ctypes.CDLL(d + '/c.so'); lib.compare.restype = ctypes.c_int64; lib.compare.argtypes = [ctypes.c_char_p, ctypes.c_uint64, ctypes.c_char_p, ctypes.c_uint64, ctypes.c_void_p, ctypes.c_uint64]
def lines(t): l = t.split(b'\n'); return l[:-1] if l[-1] == b'' else l
def longest(a, b):
    p = [0] * (len(b) + 1)
    for x in a:
        q = [0]
        for j, y in enumerate(b): q.append(p[j] + 1 if x == y else max(p[j + 1], q[j]))
        p = q
    return p[-1]
def real(a, b, k):
    w = (ctypes.c_uint64 * (k + 4))(); w[0] = r.randrange(1 << 60) + 5; w[k:k + 4] = [7] * 4; n = lib.compare(a, len(a), b, len(b), w, k); assert list(w[k:k + 4]) == [7] * 4; return n, w
rough = none = 0
for _ in range(HOW):
    pool = [bytes(r.choice(b'ab c\xff') for _ in range(r.randrange(4))) for _ in range(r.randrange(1, 12))]; a = [r.choice(pool) for _ in range(r.randrange(30))]; b = list(a)
    for _ in range(r.randrange(6)):
        i = r.randrange(len(b) + 1); x = r.random()
        if x < .4: b[i:i] = [r.choice(pool)] * r.randrange(1, 4)
        elif x < .8: del b[i:i + r.randrange(4)]
        else: b = [r.choice(pool) for _ in range(r.randrange(30))]
    a, b = (b'\n'.join(x) + r.choice([b'', b'\n']) * bool(x) for x in (a, b)); la, lb = lines(a), lines(b); k = r.choice([4000, 4000, 4000, 8, 7, 0, 60, 300]); n, w = real(a, b, k)
    if n == -1: none += 1; assert k <= 8 + len(la) + len(lb), (a, b, k); continue
    na, nb, new, gone, pa, pb, coarse = w[:7]; assert (na, nb, new + gone) == (len(la), len(lb), n), (a, b)
    sa = [x for x, y in zip(la, w[pa:pa + na]) if y >> 62]; sb = [x for x, y in zip(lb, w[pb:pb + nb]) if y >> 62]
    assert sa == sb and len(sa) == na - gone == nb - new, (a, b, sa, sb); rough += coarse; assert not coarse or k < 4000
    if not coarse: assert len(sa) == longest(la, lb), (a, b, len(sa), longest(la, lb))
a = b'\n'.join(b'line %d of a program' % i for i in range(700)); b = a.replace(b'line 100 ', b'changed ').replace(b'line 600 ', b'also changed\nand more '); t = time.time(); n, w = real(a, b, 1 << 20); t = time.time() - t; assert n == 5, n
print(f'{HOW} pairs as Python says, {none} without room, {rough} only roughly for lack of room. 700 lines take {t * 1000:.1f} ms')
