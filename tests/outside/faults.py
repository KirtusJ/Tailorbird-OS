#!/usr/bin/env python3
"""Do vectors.py and chains.py notice mistakes? Puts one at a time into copies of the libraries. usage: faults.py HUMBOLDT WYCHEPROOF LIMBO
Each mistake has to change what the judge says about the libraries as they are."""
import glob, os, re, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); LIB = HERE + '/../../lib/'; H, W, L = sys.argv[1:4]
V = [('a point need not be on its curve', 'crypto.txt', 'if not on_curve(f, x, y, times(f, big_in(c[64 : 96], 10), f[3])) { return nil }', '', 'ecdh'),
     ('the seal of ChaCha20 is not looked at', 'crypto.txt', 'if not same_bytes(poly_seal(k, nonce, a, d[0 : n]), d[n : n + 16]) { return nil }', '', 'chacha'),
     ('the last step of Poly1305 is left out', 'crypto.txt', '    if c > 0 { h = g }\n', '', 'poly'),
     ('the secret number of X25519 keeps its lowest bits', 'crypto.txt', 'e[0] = e[0] & 248', 'e[0] = e[0]', 'x25519'),
     ('r and s may be larger than the order', 'crypto.txt', 'or not big_less(r, o[0]) or not big_less(s, o[0]) { return 0 }', '{ return 0 }', 'ecdsa_secp256r1_sha256'),
     ('r + n is never tried', 'crypto.txt', 'return times(f, times(f, v, f[3]), z) == p[0]', 'return 0', 'ecdsa_secp256r1_sha256'),
     ('two points that are the same are added like others', 'crypto.txt', 'if big_zero(r) { return double_point(f, p) }', '', 'ecdsa'),
     ('the old padding: only the end counts', 'crypto.txt', 'return x == v', 'return x[at : len(x)] == v[at : len(v)]', 'rsa_signature_2048_sha256'),
     ('the new padding: its zeros are not looked at', 'crypto.txt', 'if count(a[0 : at], 0) != at or a[at] != 1 { return 0 }', '', 'rsa_pss_2048_sha256'),
     ('a carry of X25519 gets lost', 'crypto.txt', 'set8(f, 8, get8(f, 8) + c)', 'set8(f, 8, get8(f, 8))', 'x25519')]
C = [('whoever has a certificate can sign others', 'trust.txt', 'if not y[X_CA] or', 'if', ''),
     ('names are not compared', 'trust.txt', 'if not named(x, name)', 'if 0', ''),
     ('nothing is too old', 'trust.txt', 'if w[W_TIME] > x[X_TO]', 'if 0', ''),
     ('signatures of shown certificates are not looked at', 'trust.txt', 'if not looked_at(w, y[X_KEY], x, k) { continue }', '', ''),
     ('*.name stands for any number of parts', 'trust.txt', 'if alike(d[1 : len(d)], n[i : len(n)]) { return 1 }', 'if len(n) >= len(d) { if alike(d[1 : len(d)], n[len(n) - len(d) + 1 : len(n)]) { return 1 } }', ''),
     ('limits of a CA are not looked at', 'trust.txt', 'if not inside(x[X_LIMITS], y) {', 'if 0 {', ''),
     ('what is forbidden is not', 'trust.txt', 'if reaches(t, n[1], 1) { return 0 }', '', ''),
     ('*.name does not count as each of its names', 'trust.txt', "if out and len(d) > 1 {", "if 0 {", ''),
     ('the last bit of an address does not count', 'trust.txt', 'if (d[i] ^ c[i]) & c[n + i] != 0', 'if (d[i] ^ c[i]) & c[n + i] & 254 != 0', ''),
     ('one step more than allowed', 'trust.txt', 'between > x[X_DEEP]', 'between > x[X_DEEP] + 1', ''),
     ('critical and unknown is ignored', 'trust.txt', 'if r == 0 or r == 2 and must', 'if r == 0', ''),
     ('the first way has to be right', 'trust.txt', 'if leads(w, d + 1) { return 1 }', 'return leads(w, d + 1)', ''),
     ('a CA may be for persons only', 'trust.txt', 'if y[X_FOR] == 1 {', 'if 0 {', ''),
     ('any use of a certificate is good', 'trust.txt', 'if x[X_FOR] & 3 == 1 or x[X_KEYUSE] & 128 == 0 {', 'if 0 {', ''),
     ('a CA need not have a key for signing', 'trust.txt', ' or y[X_KEYUSE] & 4 == 0', '', '')]
def said(judge, d, data, only):
    r = subprocess.run([sys.executable, f'{HERE}/{judge}', H, data, d, only], capture_output=True, text=True, env={**os.environ, 'SHOW': '99999'}); return r.stdout + r.stderr
seen = 0; first = {}
ONLY = sys.argv[4] if len(sys.argv) > 4 else ''
for judge, data, faults in (('vectors.py', W, V), ('chains.py', L, C)):
    faults = [f for f in faults if ONLY in f[0]]
    for name, f, a, b, only in faults:
        if (judge, only) not in first: first[judge, only] = said(judge, LIB, data, only)
        d = tempfile.mkdtemp(); [shutil.copy(x, d) for x in glob.glob(LIB + '*.txt')]; t = open(d + '/' + f).read()
        if t.count(a) != 1: print(f'{"CANNOT BE PLANTED":18}', name, t.count(a)); continue
        open(d + '/' + f, 'w').write(t.replace(a, b)); s = said(judge, d, data, only); ok = s != first[judge, only]; seen += ok
        n = len(set(s.split('\n')) ^ set(first[judge, only].split('\n'))); print(f'{"noticed" if ok else "NOT NOTICED":18}', name, f'({n} lines differ)', flush=True); shutil.rmtree(d)
n = len([f for f in V + C if ONLY in f[0]]); print(seen, 'of', n, 'noticed'); sys.exit(seen != n)
