#!/usr/bin/env python3
"""Keys and signatures as nobody would make them who means well: a modulus of 0, 1 or 2, even, tiny or huge, exponents of 0 and 1, empty numbers,
points beside the curve. The other side chooses them, before anybody knows who that is. Nothing may stop, take long, or count as signed.
usage: odd_keys.py HALL.humboldt"""
import os, random, subprocess, sys, tempfile, shutil, glob, time
HERE = os.path.dirname(os.path.abspath(__file__)); H = os.path.abspath(sys.argv[1]); r = random.Random(5); d = tempfile.mkdtemp()
for f in glob.glob(HERE + '/../../lib/*.txt') + [HERE + '/vectors.txt']: shutil.copy(f, d)
def der(k, b): n = len(b); return bytes([k]) + (bytes([n]) if n < 128 else bytes([0x81, n]) if n < 256 else bytes([0x82, n >> 8, n & 255])) + b
def num(v): b = v.to_bytes(max(1, (v.bit_length() + 7) // 8), 'big'); return der(2, (b'\0' if b[0] > 127 else b'') + b)
def rsa(n, e, raw=None): return der(0x30, der(0x30, bytes.fromhex('06092a864886f70d0101010500')) + der(3, b'\0' + (raw or der(0x30, num(n) + num(e)))))
def curve(p, oid): return der(0x30, der(0x30, bytes.fromhex('06072a8648ce3d0201' + oid)) + der(3, b'\0' + p))
big = r.getrandbits(2048) | 1 << 2047 | 1; wide = r.getrandbits(600) | 1 << 599; Q = []
for n in (0, 1, 2, 3, 4, 255, 256, 257, 1 << 64, (1 << 128) + 1, 1 << 511, big, big & ~1, 1 << 2047, (1 << 2048) - 1, r.getrandbits(4096) | 1 << 4095 | 1, r.getrandbits(8192) | 1 << 8191 | 1, r.getrandbits(16384) | 1 << 16383 | 1):
    for e in (0, 1, 2, 3, 65537, wide, r.getrandbits(4096) | 1):
        size = (n.bit_length() + 7) // 8
        for how in ('0804', '0805', '0401', '0601'):
            for s in {b'', b'\0', b'\1', b'\0' * size, b'\1' + b'\0' * max(0, size - 1), b'\0' * max(0, size - 1) + b'\1', bytes([r.randrange(256) for _ in range(min(size, 2100))])}: Q.append((rsa(n, e), how, s))
for raw in (b'\x30\x00' + b'\0' * 60, b'\x30\x02\x02\x00' + b'\0' * 60, der(0x30, b'\2\1\0' + b'\2\1\0') + b'\0' * 60, b'\xff' * 80): Q.append((rsa(0, 0, raw), '0804', b'\1' * 256))
P = 0xffffffff00000001000000000000000000000000ffffffffffffffffffffffff; N = 0xffffffff00000000ffffffffffffffffbce6faada7179e84f3b9cac2fc632551
for x, y in ((0, 0), (0, 1), (P, P), (P - 1, P - 1), (2 ** 256 - 1, 2 ** 256 - 1), (1, 1)):
    for a in (0, 1, N - 1, N, 2 * N, 1 << 320, (1 << 384) - 1):
        for b in (0, 1, N - 1, N, 1 << 319): Q.append((curve(b'\4' + x.to_bytes(32, 'big') + y.to_bytes(32, 'big'), '06082a8648ce3d030107'), '0403', der(0x30, num(a) + num(b))))
h = lambda b: b.hex() or '-'; wrong = 0; slow = 0
subprocess.run([H, 'make', 'vectors.txt'], cwd=d, check=True, stdout=subprocess.DEVNULL)
for i in range(0, len(Q), 1):
    k, how, s = Q[i]; open(d + '/line', 'w').write(f'sign {h(k)} {how} {h(s)} {h(b"message")}'); t = time.time()
    try: p = subprocess.run([H, 'run', 'vectors.hb', 'line', '--allow', 'functions', '--allow', 'random', '--allow', 'time', '--steps', '100000000000'], cwd=d, capture_output=True, text=True, timeout=20); t = time.time() - t; a = p.stdout.strip() or p.stderr.strip()[:150]
    except subprocess.TimeoutExpired: t = 20; a = 'takes too long'
    slow = max(slow, t)
    if a not in ('=00', 'nil') or t > 5: wrong += 1; wrong < 12 and print(f'{how}, key {k.hex()[:110]}.. ({len(k)} bytes), signature of {len(s)}: {a} after {t:.1f} s')
shutil.rmtree(d); print(f'{len(Q)} odd keys and signatures, {wrong} wrong, the longest {slow:.1f} s'); sys.exit(wrong > 0)
