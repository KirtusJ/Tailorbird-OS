#!/usr/bin/env python3
"""Each function of lamp/rows.txt by itself, against numpy with 64 bits, with numbers of chance. A whole model forgives small mistakes: five of six that
were planted went unnoticed in lamp_model.py. Here none may.   lamp_parts.py CANARY"""
import ctypes, os, subprocess, sys, tempfile, numpy as np
L = os.environ.get('LAMP', os.path.dirname(os.path.abspath(__file__)) + '/../lamp') + '/'; D = tempfile.mkdtemp(); subprocess.run([sys.argv[1], 'make', L + 'loops.txt', L + 'rows.txt', '-o', D + '/m.canary'], check=True); subprocess.run([sys.argv[1], 'object', D + '/m.canary', '-o', D + '/m.o'], check=True); subprocess.run(['gcc', '-shared', '-o', D + '/m.so', D + '/m.o'], check=True); lib = ctypes.CDLL(D + '/m.so')
r = np.random.default_rng(3); f = lambda n, s=1.: (r.normal(size=n) * s).astype(np.float32); d = lambda a: a.astype(np.float64); bad = 0
def call(n, *a):
    x = []
    for b in a: x += [b.ctypes.data_as(ctypes.c_void_p), ctypes.c_uint64(b.size)] if isinstance(b, np.ndarray) else [ctypes.c_uint64(b)]
    return getattr(lib, n)(*x)
def same(n, a, b, tol=3e-7, ok=1):
    global bad; e = np.abs(d(a) - b).max() / max(1e-9, np.abs(b).max()); w = not e <= tol or ok != 1; bad += w; print('WRONG' if w else 'good ', n, f'{e:.1e}')
for _ in range(3):
    n = int(r.integers(1, 40)) * 128; a, b = f(n), f(n); x = a.copy(); same('add', x, d(a) + d(b), ok=call('lamp_add', x, b)); x = a.copy(); same('times', x, d(a) * d(b), ok=call('lamp_times', x, b))
    a = f(1024, 5); g = f(256); x = a.copy(); q = d(a).reshape(4, 256); same('norm', x, (q / np.sqrt((q ** 2).mean(1, keepdims=True) + 1e-6) * d(g)).ravel(), ok=call('lamp_norm', x, g))
    a = f(1024, 10 ** r.uniform(-4, 1)); x = a.copy(); q = d(a).reshape(8, 128); same('unit', x, (q / np.sqrt((q ** 2).sum(1, keepdims=True) + 1e-6)).ravel(), ok=call('lamp_unit', x))
    a = np.concatenate([f(500, 5), np.linspace(-80, 80, 501).astype(np.float32)]); x = a.copy(); same('silu', x, d(a) / (1 + np.exp(-d(a))), ok=call('lamp_silu', x)); x = a.copy(); ok = call('lamp_sigmoid', x); w = 1 / (1 + np.exp(-d(a))); same('sigmoid', x / w.astype(np.float32), np.ones(len(w)), 1e-6, ok)
    c = 96; s, k, a = f(3 * c), f(4 * c), f(c); S = np.concatenate([d(s).reshape(c, 3), d(a)[:, None]], 1); w = (S * d(k).reshape(c, 4)).sum(1); ok = call('lamp_short', s, k, a); same('short', a, w, ok=ok); same('short, what stays', s, S[:, 1:].ravel())
    m, p = f(16384), f(386); p[384] = r.uniform(.2, 1); p[385] = r.uniform(0, 1); M = d(m).reshape(128, 128) * float(p[384]); k, q, v = d(p[:128]), d(p[128:256]), d(p[256:384]); M += np.outer((v - M @ k) * float(p[385]), k); w = M @ q / np.sqrt(128); ok = call('lamp_head', m, p); same('head', p[256:384], w, 2e-6, ok); same('head, what stays', m, M.ravel(), 2e-6)
    t = int(r.integers(1, 60)); p = f(512 + t); k, v = f(256 * t), f(256 * t); z = d(k).reshape(t, 256) @ d(p[:256]) / 16; z = np.exp(z - z.max()); z /= z.sum(); w = z @ d(v).reshape(t, 256); ok = call('lamp_look', p, k, v); same('look', p[256:512], w, 1e-6, ok)
    at = int(r.integers(0, 40000)); c = np.zeros(64, np.float32); ok = call('lamp_angles', c, at); w = at * 1e7 ** (-np.arange(32) / 32); same(f'angles at {at}', c, np.concatenate([np.cos(w), np.sin(w)]), ok=ok); a = f(512); x = a.copy(); w = d(a).reshape(2, 256); u = w.copy(); C, S = d(c[:32]), d(c[32:]); u[:, :32] = w[:, :32] * C - w[:, 32:64] * S; u[:, 32:64] = w[:, :32] * S + w[:, 32:64] * C; same('turn', x, u.ravel(), ok=call('lamp_turn', x, c))
    x, t, a = f(32, 10), f(32, 3), -np.abs(f(32, 3)); w = np.exp(np.logaddexp(0, d(x) + d(t)) * d(a)); ok = call('lamp_stays', x, t, a); same('stays', x, w, 2e-6, ok)
z = np.zeros
for n, *a in (('lamp_add', z(4, 'f'), z(3, 'f')), ('lamp_norm', z(5, 'f'), z(4, 'f')), ('lamp_norm', z(5, 'f'), z(0, 'f')), ('lamp_unit', z(127, 'f')), ('lamp_short', z(5, 'f'), z(8, 'f'), z(2, 'f')), ('lamp_short', z(6, 'f'), z(7, 'f'), z(2, 'f')), ('lamp_head', z(16383, 'f'), z(386, 'f')), ('lamp_head', z(16384, 'f'), z(385, 'f')), ('lamp_look', z(513, 'f'), z(256, 'f'), z(512, 'f')), ('lamp_look', z(512, 'f'), z(256, 'f'), z(256, 'f')), ('lamp_turn', z(255, 'f'), z(64, 'f')), ('lamp_turn', z(256, 'f'), z(63, 'f')), ('lamp_angles', z(63, 'f'), 1), ('lamp_stays', z(3, 'f'), z(2, 'f'), z(3, 'f'))):
    if call(n, *a) != 0: bad += 1; print('WRONG lengths that do not fit were taken:', n)
print(f'{bad} wrong'); sys.exit(bool(bad))
