#!/usr/bin/env python3
"""The keys and seals of Wi-Fi (lib/wifi_keys.txt) against OpenSSL (package cryptography), hashlib and the vectors of IEEE 802.11.
usage: keys.py HUMBOLDT     (hall.humboldt, which has the shared functions)"""
import hashlib, hmac, os, random, struct, subprocess, sys, tempfile, time
from cryptography.hazmat.primitives import cmac, keywrap
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.ciphers.aead import AESCCM
H = os.path.abspath(sys.argv[1]); HERE = os.path.dirname(os.path.abspath(__file__)); D = tempfile.mkdtemp()
for f in os.listdir(HERE + '/../../lib'): os.symlink(os.path.abspath(HERE + '/../../lib/' + f), D + '/' + f)
open(D + '/keys_.txt', 'w').write(open(HERE + '/keys.txt').read()); os.chdir(D)
r = subprocess.run([H, 'make', 'keys_.txt', 'keys.hb'], capture_output=True, text=True); assert r.returncode == 0, r.stderr
def go(*a):
    for i, x in enumerate(a):
        if isinstance(x, bytes): open(f'i{i}', 'wb').write(x)
    r = subprocess.run([H, 'run', 'keys.hb', *[f'i{i}' if isinstance(x, bytes) else '=' + str(x) for i, x in enumerate(a)], '--steps', '100000000000', '--allow', 'functions'], capture_output=True); assert not r.stderr, r.stderr; return r.stdout
R = random.Random(8); n = 0; X = bytes.fromhex
def is_(a, b, w):
    global n; n += 1
    if a != b: sys.exit(f'WRONG {w}\n {a.hex()}\n {b.hex()}')
for l in list(range(0, 130, 3)) + [55, 56, 63, 64, 65, 119, 120, 1000]: d = R.randbytes(l); is_(go('sha1', d), hashlib.sha1(d).digest(), l)
for l in (0, 1, 20, 63, 64, 65, 100): k, d = R.randbytes(l), R.randbytes(R.randrange(300)); is_(go('hmac1', k, d), hmac.digest(k, d, 'sha1'), 'hmac')
# IEEE 802.11-2020, J.4.2
for p, s, w in ((b'password', b'IEEE', 'f42c6fc52df0ebef9ebb4b90b38a5f902e83fe1b135a70e23aed762e9710a12e'), (b'ThisIsAPassword', b'ThisIsASSID', '0dc0d6eb90555ed6419756b9a15ec3e3209b63df707dd508d14581f8982721af'), (b'a' * 32, b'Z' * 32, 'becb93866bb8c3832cb777c2f559807c8c59afcb6eae734885001300a981cc62')):
    is_(go('psk', p, s), X(w), 'psk'); is_(X(w), hashlib.pbkdf2_hmac('sha1', p, s, 4096, 32), 'the vector itself')
for i in range(8): p = bytes(R.randrange(32, 127) for _ in range(R.choice([8, 9, 20, 62, 63]))); s = R.randbytes(R.randrange(1, 33)); is_(go('psk', p, s), hashlib.pbkdf2_hmac('sha1', p, s, 4096, 32), 'psk')
def prf(k, w, a, n): return b''.join(hmac.digest(k, w + b'\0' + a + bytes([i]), 'sha1') for i in range((n + 19) // 20))[:n]
def kdf(k, w, a, n): return b''.join(hmac.digest(k, struct.pack('<H', i + 1) + w + a + struct.pack('<H', n * 8), 'sha256') for i in range((n + 31) // 32))[:n]
for l in (16, 20, 32, 48, 64): k, a = R.randbytes(32), R.randbytes(76); is_(go('prf', k, a, l), prf(k, b'Pairwise key expansion', a, l), 'prf'); is_(go('kdf', k, a, l), kdf(k, b'Pairwise key expansion', a, l), 'kdf')
def mac(k, d): c = cmac.CMAC(algorithms.AES(k)); c.update(d); return c.finalize()
for l in (0, 1, 15, 16, 17, 32, 33, 99, 200): k, d = R.randbytes(16), R.randbytes(l); is_(go('cmac', k, d), mac(k, d), 'cmac')
for i in range(12): k, d = R.randbytes(16), R.randbytes(16); e = Cipher(algorithms.AES(k), modes.ECB()).encryptor(); is_(go('back', k, e.update(d)), d, 'AES backwards')
for l in (16, 24, 40, 56, 96, 128): k, d = R.randbytes(16), R.randbytes(l); c = keywrap.aes_key_wrap(k, d); is_(go('unwrap', k, c), d, 'unwrap'); q = bytearray(c); q[R.randrange(len(q))] ^= 4; is_(go('unwrap', k, bytes(q)), b'broken', 'unwrap broken')
# ---- CCMP, written here from 12.5.3 of the standard and not from the library
def beside(p):
    v = struct.unpack('<H', p[:2])[0]; data = v >> 2 & 3 == 2; w = v & ~0x3800 | 0x4000; four = v & 0x300 == 0x300; qos = data and v & 0x80
    if data: w &= ~0x70
    if qos: w &= ~0x8000
    a = struct.pack('<H', w) + p[4:22] + struct.pack('<H', struct.unpack('<H', p[22:24])[0] & 15); at = 24
    if four: a += p[24:30]; at = 30
    if qos: a += bytes([p[at] & 15, 0])
    return a, (bytes([p[at] & 15]) if qos else b'\x10' if v >> 2 & 3 == 0 else b'\0') + p[10:16]
def seal(k, p, h, pn, which):
    p = p[:1] + bytes([p[1] | 0x40]) + p[2:]; a, no = beside(p); e = pn.to_bytes(6, 'little')
    return p[:h] + e[:2] + bytes([0, 0x20 | which << 6]) + e[2:] + AESCCM(k, 8).encrypt(no + pn.to_bytes(6, 'big'), p[h:], a)
V = (X('c97c1f67ce371185514a8a19f2bdd52f'), X('0848c32c0fd2e128a57c5030f1844408abaea5b8fcba8033') + X('f8ba1a55d02f85ae967bb62fb6cda8eb7e78a050'), 24, 0xb5039776e70c, 0)
W = X('0848c32c0fd2e128a57c5030f1844408abaea5b8fcba80330ce700207697 03b5'.replace(' ', '')) + X('f3d0a2fe9a3dbf2342a643e43246e80c3c04d0197845ce0b16f97623')
is_(seal(*V), W, 'the vector itself, J.6.4')
def ours(k, p, h, pn, which): return go('seal', k, bytes([h, which]) + pn.to_bytes(6, 'little') + p)
is_(ours(*V), W, 'CCMP, J.6.4')
for i in range(60):
    k = R.randbytes(16); kind = R.choice(('data', 'qos', 'four', 'fourqos', 'management')); fc = {'data': 0x0008, 'qos': 0x0088, 'four': 0x0308, 'fourqos': 0x0388, 'management': R.choice((0x00c0, 0x00a0, 0x00d0))}[kind] | R.choice((0, 0x800, 0x1000, 0x2000, 0x100 if 'four' not in kind and kind != 'management' else 0))
    h = 24 + (6 if 'four' in kind else 0) + (2 if 'qos' in kind else 0); p = struct.pack('<H', fc) + R.randbytes(h - 2) + R.randbytes(R.choice([1, 2, 15, 16, 17, 31, 32, 33, 64, 100, 1500, 2300])); pn = R.choice([1, 255, 256, 65535, 65536, R.getrandbits(48)]); w = R.randrange(4)
    c = seal(k, p, h, pn, w); is_(ours(k, p, h, pn, w), c, 'CCMP ' + kind); is_(go('open', k, bytes([h]) + bytes(7) + c), c[:h + 8] + p[h:], 'CCMP opened')
    q = bytearray(c); at = R.randrange(4, len(q)); at = h + 9 if at == h + 2 or 22 <= at < 24 or h - 2 <= at < h and 'qos' in kind or at == h + 3 else at; q[at] ^= 1 << R.randrange(8); is_(go('open', k, bytes([h]) + bytes(7) + bytes(q)), b'broken', f'CCMP {kind} changed at {at}')
for i in range(10):
    k = R.randbytes(16); p = struct.pack('<H', R.choice((0xc0, 0xa0)) | 0x800 * R.randrange(2)) + R.randbytes(24); m = b'\x4c\x10\x04\0' + R.randbytes(6); q = struct.pack('<H', struct.unpack('<H', p[:2])[0] & ~0x3800) + p[4:22] + p[24:] + m + bytes(8); f = p + m + mac(k, q)[:8]
    is_(go('bip', k, f), b'1', 'BIP'); g = bytearray(f); g[R.randrange(4, 22)] ^= 1; is_(go('bip', k, bytes(g)), b'0', 'BIP broken')
def speed(*a): t = time.time(); go(*a); return time.time() - t
z = speed('sha1', b''); t = (speed('psks', b'password', b'IEEE') - z) / 50; p = struct.pack('<H', 0x88) + bytes(24) + R.randbytes(1500); c = seal(bytes(16), p, 26, 5, 0); u = (speed('opens', bytes(16), bytes([26]) + bytes(7) + c) - z) / 1000
print(f'{n} results, all the same. A key from a passphrase takes {t * 1000:.0f} ms, opening a packet of 1500 bytes without the card {u * 1e6:.0f} µs')
