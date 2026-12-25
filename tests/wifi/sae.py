#!/usr/bin/env python3
"""The key agreement of WPA3 (lib/wifi_sae.txt) against the vectors of IEEE 802.11-2020, J.10, against a second one written here from the standard with plain
numbers of Python, and against itself with right and wrong passphrases.   usage: sae.py HUMBOLDT"""
import hashlib, hmac, os, random, struct, subprocess, sys, tempfile, time
H = os.path.abspath(sys.argv[1]); HERE = os.path.dirname(os.path.abspath(__file__)); D = tempfile.mkdtemp(); X = bytes.fromhex; n = 0
for f in os.listdir(HERE + '/../../lib'): os.symlink(os.path.abspath(HERE + '/../../lib/' + f), D + '/' + f)
open(D + '/sae_.txt', 'w').write(open(HERE + '/sae.txt').read()); os.chdir(D)
r = subprocess.run([H, 'make', 'sae_.txt', 'sae.hb'], capture_output=True, text=True); assert r.returncode == 0, r.stderr
def go(*a):
    for i, x in enumerate(a):
        if isinstance(x, bytes): open(f'i{i}', 'wb').write(x)
    r = subprocess.run([H, 'run', 'sae.hb', *[f'i{i}' if isinstance(x, bytes) else '=' + str(x) for i, x in enumerate(a)], '--steps', '100000000000', '--allow', 'functions', '--allow', 'random'], capture_output=True); assert not r.stderr, r.stderr; return r.stdout
def is_(a, b, w):
    global n; n += 1
    if a != b: sys.exit(f'WRONG {w}\n {a.hex()}\n {b.hex()}')
# ---- the standard's
A, B, S, PW = X('4d3f2fffe387'), X('a5d8aa958e3c'), b'byteme', b'mekmitasdigoat'
RAND = X('992465fd3daa3c60aa6565b7f62a2a7f2e12dd12f198faf4fbed89d7ff1ace94'); MASK = X('9507a90f777a044d6a0830b91ea3d5dd70bece44e1acffb86983b5e1bf9fb322')
OURS = X('13002e2c0f0db52440ad146d967114ce005ce1eab0aa2c2e5c2871b774f6c2575c65d5ad9e00829707aa36ba8b859738fc961d08243505f47c035376d7ac4bc8d7b95083bf43827d0fc31ed778dd3671fd21a46d1091d64b6f9a1e1272621325dbe1')
THEIRS = X('1300591b96f3397fb945100848e7b550543b6720d88337ee93fc49fd6df7e08b5223e71b9bb048d3873f20556953a96c91536fd8ee6ca9b4a68a148b056a909be03e83ae208f60f8ef5537858074db06687032399862999b511e0a1552a5fea317c2')
KCK = X('1e733f6d9bd532562873043388' + '31b09a39406d121017073a5c30db36f36cb81a'); PMK = X('4e4dfab1a2dd8ac1a91790f953faaa452ae5c6873ab75b63605ba663f8a7fe59')
r = go('whole', PW, A + B + b'\0' + S, RAND + MASK + THEIRS); is_(r[:98], OURS, 'what we say, J.10'); is_(r[98:130], KCK, 'KCK, J.10'); is_(r[130:162], PMK, 'PMK, J.10')
# the newer way, with an identifier, which only stands behind the passphrase
is_(go('point', PW + b'psk4internet', X('00095b66ec1e000b6bd90246') + b'\1' + S), X('c93049b9e64000f848201649e999f2b5c22dea69b5632c9df4d633b8aa1f6c1e73634e94b53d82e7383a8d258199d9dc1a5ee8269d060382ccbf33e614ff59a0'), 'hash to element, J.10')
# ---- a second one, from the text of the standard
P = 2**256 - 2**224 + 2**192 + 2**96 - 1; Bc = 0x5ac635d8aa3a93e7b3ebbd55769886bc651d06b0cc53b0f63bce3c3e27d2604b; N = 0xffffffff00000000ffffffffffffffffbce6faada7179e84f3b9cac2fc632551
mac = lambda k, m: hmac.digest(k, m, 'sha256'); inv = lambda a: pow(a, -1, P); curve = lambda x: (x**3 - 3 * x + Bc) % P; square = lambda v: pow(v, (P - 1) // 2, P) in (0, 1); I = lambda b: int.from_bytes(b, 'big'); O = lambda v: v.to_bytes(32, 'big')
def add(p, q):
    if p is None: return q
    if q is None: return p
    if p[0] == q[0]:
        if (p[1] + q[1]) % P == 0: return None
        l = (3 * p[0]**2 - 3) * inv(2 * p[1]) % P
    else: l = (q[1] - p[1]) * inv(q[0] - p[0]) % P
    x = (l * l - p[0] - q[0]) % P; return x, (l * (p[0] - x) - p[1]) % P
def mul(k, p):
    r = None
    while k: r = add(r, p) if k & 1 else r; p = add(p, p); k >>= 1
    return r
def kdf(k, w, a, bits): return b''.join(mac(k, struct.pack('<H', i + 1) + w + a + struct.pack('<H', bits)) for i in range((bits + 255) // 256))[:bits // 8]
def tried(pw, a, b):
    k = max(a, b) + min(a, b); i = 1
    while True:
        seed = mac(k, pw + bytes([i])); v = I(kdf(seed, b'SAE Hunting and Pecking', O(P), 256)); i += 1
        if v < P and square(curve(v)): y = pow(curve(v), (P + 1) // 4, P); return v, y if y & 1 == seed[-1] & 1 else P - y
def newer(pw, a, b, ssid):
    seed = mac(ssid, pw)
    def mapped(w):
        o = t = b''
        for i in (1, 2): t = mac(seed, t + w + bytes([i])); o += t
        u = I(o[:48]) % P; z = P - 10; m = (z * z * u**4 + z * u * u) % P; x = Bc * inv(z * (P - 3)) % P if m == 0 else -Bc * inv(P - 3) * (1 + inv(m)) % P
        if not square(curve(x)): x = z * u * u * x % P
        y = pow(curve(x), (P + 1) // 4, P); return x, y if y & 1 == u & 1 else P - y
    pt = add(mapped(b'SAE Hash to Element u1 P1'), mapped(b'SAE Hash to Element u2 P2')); return mul(I(mac(bytes(32), max(a, b) + min(a, b))) % (N - 1) + 1, pt)
R = random.Random(12)
for i in range(20):
    a, b = R.randbytes(6), R.randbytes(6); pw = bytes(R.randrange(32, 127) for _ in range(R.randrange(8, 64))); ssid = R.randbytes(R.randrange(1, 33))
    x, y = tried(pw, a, b); is_(go('point', pw, a + b + b'\0' + ssid), O(x) + O(y), 'point by trying'); x, y = newer(pw, a, b, ssid); is_(go('point', pw, a + b + b'\1' + ssid), O(x) + O(y), 'point by calculating')
    # the other side is played here: k = x(rand * (their number * point + their element))
    how = i & 1; pwe = newer(pw, a, b, ssid) if how else tried(pw, a, b); r1, m1, r2, m2 = [R.randrange(2, N) for _ in range(4)]; s1, s2 = (r1 + m1) % N, (r2 + m2) % N; e = lambda m: (lambda q: (q[0], P - q[1]))(mul(m, pwe)); e1, e2 = e(m1), e(m2)
    k = mul(r2, add(mul(s1, pwe), e1))[0]; kp = kdf(mac(bytes(32), O(k)), b'SAE KCK and PMK', O((s1 + s2) % N), 512); c1, c2 = [O(s) + O(q[0]) + O(q[1]) for s, q in ((s1, e1), (s2, e2))]
    r = go('whole', pw, a + b + bytes([how]) + ssid, O(r1) + O(m1) + b'\x13\0' + c2); is_(r, b'\x13\0' + c1 + kp + b'\1\0' + mac(kp[:32], b'\1\0' + c1 + c2), 'the whole way')
# what must not be taken: a point beside the curve, a number that is 0, 1 or too large, our own words
w = lambda s, x, y: b'\x13\0' + O(s) + O(x) + O(y); x, y = e2
for t, d in (('beside the curve', w(s2, x, (y + 1) % P)), ('0', w(0, x, y)), ('1', w(1, x, y)), ('too large', w(N, x, y)), ('x too large', w(s2, P, y)), ('ourselves', b'\x13\0' + c1), ('another group', b'\x14\0' + c2), ('too short', b'\x13\0' + c2[:-1])):
    is_(go('whole', pw, a + b + bytes([how]) + ssid, O(r1) + O(m1) + d)[98:], b'not heard', t)
for how in (b'\0', b'\1'):
    r = go('both', b'right horse', A + B + how + S, b'right horse'); is_(r[:32], r[32:], 'two of ours'); assert len(r) == 64
    is_(go('both', b'right horse', A + B + how + S, b'wrong horse'), b'not right', 'a wrong passphrase')
t = time.time(); go('point', PW, A + B + b'\0' + S); u = time.time(); go('point', PW, A + B + b'\1' + S); v = time.time()
print(f'{n} results, all the same. By trying {(u - t) * 1000:.0f} ms, by calculating {(v - u) * 1000:.0f} ms, with starting the program')
