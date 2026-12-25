#!/usr/bin/env python3
"""The multiplication of rows of a model (lamp/loops.s, lamp/rows.txt) against fractions of 64 bits in numpy, with real rows of a model file and
with rows of chance. The formats are read here a second time, from their description.  lamp_rows.py CANARY MODEL.gguf"""
import ctypes, os, subprocess, sys, tempfile, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); import gguf_
D = tempfile.mkdtemp(); L = H + '/../lamp/'; subprocess.run([sys.argv[1], 'make', L + 'loops.txt', L + 'rows.txt', '-o', D + '/m.canary'], check=True); subprocess.run([sys.argv[1], 'object', D + '/m.canary', '-o', D + '/m.o'], check=True); subprocess.run(['gcc', '-shared', '-o', D + '/m.so', D + '/m.o'], check=True); lib = ctypes.CDLL(D + '/m.so')
p = lambda a: a.ctypes.data_as(ctypes.c_void_p); n64 = ctypes.c_uint64; f16 = lambda b: np.frombuffer(b.tobytes(), '<f2').astype(np.float64)
def nibbles(q, size=32): return np.stack([q & 15, q >> 4], 1).reshape(-1, size)
def scales(s):
    lo = np.concatenate([s[0:4] & 63, (s[8:12] & 15) | (s[0:4] >> 6) << 4]); m = np.concatenate([s[4:8] & 63, (s[8:12] >> 4) | (s[4:8] >> 6) << 4]); return lo.astype(float), m.astype(float)
def plain(t, row):
    out = []
    if t == 8:
        for b in row.reshape(-1, 34): out.append(f16(b[:2])[0] * b[2:].view(np.int8))
    for b in row.reshape(-1, {12: 144, 13: 176, 14: 210, 8: 272}[t]) if t != 8 else ():
        if t in (12, 13):
            d, dm = f16(b[:4]); s, m = scales(b[4:16]); q = b[16 if t == 12 else 48:].reshape(4, 32); v = np.stack([q & 15, q >> 4], 1).reshape(8, 32).astype(int)
            if t == 13: v += np.stack([(b[16:48] >> i) & 1 for i in range(8)]).astype(int) << 4
            out.append((d * s[:, None] * v - dm * m[:, None]).ravel())
        else:
            l, h, s, d = b[:128].reshape(2, 2, 32), b[128:192].reshape(2, 32), b[192:208].view(np.int8).astype(float), f16(b[208:210])[0]; v = []
            for g in range(2):
                for i in range(4): x = l[g, i & 1]; v.append(((x >> 4 if i > 1 else x & 15) | ((h[g] >> 2 * i) & 3) << 4).astype(int) - 32)
            out.append((d * np.repeat(s, 16) * np.concatenate(v)))
    return np.concatenate(out)
kv, T, base = gguf_.rd(sys.argv[2]); F = np.memmap(sys.argv[2], np.uint8, 'r'); r = np.random.default_rng(5); bad = 0; seen = {}
def quant(x):
    x = x.astype(np.float32); o = np.zeros(len(x) // 256 * 292, np.uint8); assert lib.lamp_blocks(p(x), n64(len(x)), p(o), n64(len(o))) == 1; b = o.reshape(-1, 292); s = b[:, :4].copy().view('<f4')[:, 0].astype(float); v = b[:, 4:260].view(np.int8).astype(float); w = np.abs(x.reshape(-1, 256)).max(1) / 127
    assert np.allclose(s, w, rtol=1e-6) and (np.abs(s[:, None] * v - x.reshape(-1, 256)) <= .5001 * s[:, None] + 1e-12).all(), 'blocks'; assert (b[:, 260:].copy().view('<i2') == v.reshape(-1, 16, 16).sum(2)).all(), 'sums'; return o, (s[:, None] * v).ravel()
for n, dims, t, off in T:
    if t not in (8, 12, 13, 14) or seen.get(t, 0) >= 6 or len(dims) < 2: continue
    seen[t] = seen.get(t, 0) + 1; size = dims[0] // 256 * {12: 144, 13: 176, 14: 210, 8: 272}[t]; c = 5; a = int(r.integers(0, dims[1] - c + 1)); W = np.array(F[base + off + a * size:base + off + (a + c) * size])
    for kind in ('real', 'chance'):
        if kind == 'chance': W = r.integers(0, 256, len(W), np.uint8); W.reshape(-1, {12: 144, 13: 176, 14: 210, 8: 34}[t])[:, {12: 1, 13: 1, 14: 209, 8: 1}[t]] &= 0x3b; W.reshape(-1, {12: 144, 13: 176, 14: 210, 8: 34}[t])[:, 3 if t in (12, 13) else 5] &= 0x3b
        x, xs = quant(r.normal(size=dims[0]) * 10 ** r.uniform(-3, 3)); y = np.zeros(c, np.float32); ok = lib.lamp_rows(p(W), n64(len(W)), p(x), n64(len(x)), p(y), n64(c)); w = np.stack([plain(t, q) for q in W.reshape(c, -1)]); z = w @ xs; e = np.abs(y - z).max() / (np.abs(w) @ np.abs(xs)).max(); wrong = ok != 1 or e > 3e-7; bad += wrong
        print('WRONG' if wrong else 'good ', n, {8: 'Q8_0', 12: 'Q4_K', 13: 'Q5_K', 14: 'Q6_K'}[t], kind, f'{e:.1e}')
quant(np.zeros(256)); y = np.zeros(4, np.float32)
for a, b, c in ((143, 292, 1), (144, 291, 1), (144, 292, 2), (0, 292, 1), (144, 0, 1), (145, 292, 1)): bad += lib.lamp_rows(p(np.zeros(400, np.uint8)), n64(a), p(np.zeros(400, np.uint8)), n64(b), p(y), n64(c)) != 0
print(f'{bad} wrong'); sys.exit(bool(bad))
