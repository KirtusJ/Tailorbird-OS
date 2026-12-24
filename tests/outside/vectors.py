#!/usr/bin/env python3
"""The functions that connections rest on, against Wycheproof: vectors that were made to find known mistakes.
usage: vectors.py HUMBOLDT WYCHEPROOF [LIB] [NAMES]
HUMBOLDT is a command with the shared functions (hall/make.sh), WYCHEPROOF a clone of github.com/C2SP/wycheproof. LIB: another folder of libraries,
for planted faults. NAMES: only files whose name matches. Nothing here is taken from the system but the libraries that are judged.
Says for each file how many vectors there were, how many fit what TLS uses, and each answer that is not the one of Wycheproof."""
import collections, glob, json, os, re, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); H = os.path.abspath(sys.argv[1]); W = sys.argv[2] + '/testvectors_v1/'
LIB = os.path.abspath(sys.argv[3]) if len(sys.argv) > 3 and sys.argv[3] else HERE + '/../../lib'; ONLY = sys.argv[4] if len(sys.argv) > 4 else ''
def program(name, change=None):
    """Compiled together with copies of the libraries. change: a function that changes them, by name"""
    d = tempfile.mkdtemp()
    for f in glob.glob(LIB + '/*.txt'):
        t = open(f).read(); open(d + '/' + os.path.basename(f), 'w').write(change(os.path.basename(f), t) if change else t)
    shutil.copy(HERE + '/' + name, d); r = subprocess.run([H, 'make', name, 'x.hb'], cwd=d, capture_output=True, text=True)
    if r.returncode: sys.exit(r.stdout + r.stderr)
    return d + '/x.hb'
def answers(prog, lines):
    """One answer for each question. A question that stops the program is answered with 'stopped'"""
    out = []; left = lines
    r = subprocess.run([H, 'serve', prog, '--allow', 'functions', '--memory', '1000000000', '--steps', '1000000000000'], input='\n'.join(left) + '\n', capture_output=True, text=True)
    got = r.stdout.split('\n')[:-1]
    if len(got) == len(lines): return got
    for l in lines:                                  # somewhere it stopped: one by one, slowly but surely
        r = subprocess.run([H, 'serve', prog, '--allow', 'functions', '--memory', '1000000000', '--steps', '1000000000000'], input=l + '\n', capture_output=True, text=True)
        out.append(r.stdout.strip() or 'stopped: ' + r.stderr.strip().split('\n')[0][-110:])
    return out
x = lambda s: s or '-'
def key32(p): return p.lstrip('0').rjust(64, '0') if len(p.lstrip('0')) <= 64 else None
def cases(f, g, t):
    """(question, what is right) or None if TLS has no use for it"""
    if f.startswith('chacha20'): return (f"chacha {t['key']} {t['iv']} {x(t['aad'])} {x(t['ct'] + t['tag'])}", '=' + t['msg']) if g['ivSize'] == 96 and g['tagSize'] == 128 else None
    if f.startswith('aes_gcm'): return (f"gcm {t['key']} {t['iv']} {x(t['aad'])} {x(t['ct'] + t['tag'])}", '=' + t['msg']) if (g['keySize'], g['ivSize'], g['tagSize']) == (128, 96, 128) else None
    if f.startswith('hmac'): return f"hmac {x(t['key'])} {x(t['msg'])}", '=' + t['tag']
    if f.startswith('x25519'): return f"x25519 {t['private']} {t['public']}", '=' + t['shared']
    if f.startswith('ecdh'): k = key32(t['private']); return (f"p256 {k} {x(t['public'])}", t['shared']) if k else None
    how = next(h for p, h in KINDS if f.startswith(p)); return f"sign {g['publicKeyDer']} {how} {x(t['sig'])} {x(t['msg'])}", '=01'
KINDS = [('ecdsa_secp256r1_sha256', '0403'), ('ecdsa_secp384r1_sha256', '0403'), ('ecdsa_secp384r1_sha384', '0503'), ('ecdsa_secp256r1_sha512', '0603'), ('ecdsa_secp384r1_sha512', '0603')] + \
        [(f'rsa_signature_{b}_sha{h}_', k) for b in (2048, 3072, 4096, 8192) for h, k in ((256, '0401'), (384, '0501'), (512, '0601'))] + \
        [('rsa_pss_2048_sha256_mgf1_32_test', '0804'), ('rsa_pss_3072_sha256_mgf1_32_test', '0804'), ('rsa_pss_4096_sha256_mgf1_32_test', '0804'), ('rsa_pss_2048_sha384_mgf1_48_test', '0805'), ('rsa_pss_4096_sha384_mgf1_48_test', '0805')]
FILES = ['chacha20_poly1305_test', 'aes_gcm_test', 'hmac_sha256_test', 'x25519_test', 'ecdh_secp256r1_ecpoint_test'] + [p + ('' if p.endswith('test') else 'test' if p.endswith('_') else '_test') for p, _ in KINDS]
def poly_edges():
    """Sums of Poly1305 that end just below, at and above the prime 2^130 - 5, where the last step counts. Wycheproof has none that TLS can reach. The right
    answer is computed here from the definition in RFC 8439, 2.5, and five are the ones printed there in A.3 (numbers 7 to 11)."""
    p = 2**130 - 5; clamp = 0x0ffffffc0ffffffc0ffffffc0fffffff
    def tag(k, m):
        r, s, h = int.from_bytes(k[:16], 'little') & clamp, int.from_bytes(k[16:], 'little'), 0
        for i in range(0, len(m), 16): h = (h + int.from_bytes(m[i:i + 16], 'little') + 2**128) * r % p
        return ((h + s) % 2**128).to_bytes(16, 'little')
    f = b'\xff'; b16 = lambda n: n.to_bytes(16, 'little'); Q = []
    for r_, s_, m, want in ((2, 0, f * 16, b16(3)), (2, 2**128 - 1, b16(2), b16(3)), (1, 0, f * 16 + b'\xf0' + f * 15 + b16(0x11), b16(5)), (1, 0, f * 16 + b'\xfb' + b'\xfe' * 15 + b'\1' * 16, bytes(16)), (2, 0, b'\xfd' + f * 15, b'\xfa' + f * 15)): k = b16(r_) + b16(s_); assert tag(k, m) == want; Q.append((k, m))
    for d in range(-12, 13):                             # with r = 1 the sum is the sum of the pieces: three pieces that make p + d
        rest = p + d - 3 * 2**128; a = min(rest, 2**128 - 1); b = rest - a
        for s_ in (0, 1, 2**128 - 1, 2**64 - 1): Q.append((b16(1) + b16(s_), b16(a) + b16(min(b, 2**128 - 1)) + b16(b - min(b, 2**128 - 1))))
    return [(f'poly {k.hex()} {m.hex()}', '=' + tag(k, m).hex()) for k, m in Q]
if __name__ == '__main__':
    P = program('vectors.txt'); total = collections.Counter(); missing = []
    for f in FILES:
        if not re.search(ONLY, f): continue
        if not os.path.exists(W + f + '.json'): missing.append(f); continue
        j = json.load(open(W + f + '.json')); Q = []; n = 0
        for g in j['testGroups']:
            for t in g['tests']:
                n += 1; c = cases(f, g, t)
                if c: Q.append((c, t))
        A = answers(P, [c[0] for c, _ in Q]); bad = []; s = collections.Counter(n=n, fit=len(Q))
        for (c, t), a in zip(Q, A):
            right, res = c[1], t['result']
            if f.startswith('ecdh') and a.startswith('=04') and len(a) == 131: a = a[3:67]
            if f.startswith('hmac') and a.startswith('='): a = a[:len(right)]                       # shorter tags are the beginning of the long one
            took = a == right
            if res == 'invalid' and f.startswith(('ecdh', 'x25519')): took = a != 'nil'           # there is nothing to compare with: only a refusal is right
            if a.startswith('stopped'): kind = 'STOPPED'
            elif res == 'valid': kind = 'ok' if took else 'VALID REFUSED'
            elif res == 'invalid': kind = 'INVALID TAKEN' if took else 'ok'
            else: kind = 'acceptable taken' if took else 'acceptable refused' if a in ('nil', '=00') else 'ANOTHER ANSWER'      # both are right by Wycheproof
            s[kind] += 1
            if kind[0].isupper() and kind != 'ok': bad.append((kind, t['tcId'], ','.join(t.get('flags', [])), t.get('comment', ''), a[:90]))
        total.update(s); print(f"{f:44}", ' '.join(f'{k}={v}' for k, v in s.items()), flush=True)
        for b in bad[:int(os.environ.get('SHOW', 12))]: print('    ', *b, sep=' | ')
        if len(bad) > int(os.environ.get('SHOW', 12)): print('     and', len(bad) - int(os.environ.get('SHOW', 12)), 'more')
    if re.search(ONLY, 'poly1305 edges'):
        Q = poly_edges(); A = answers(P, [q for q, _ in Q]); n = sum(a != w for a, (_, w) in zip(A, Q)); total.update({'n': len(Q), 'fit': len(Q), 'ok': len(Q) - n, 'ANOTHER ANSWER': n}); print(f"{'poly1305 edges':44} n={len(Q)} ok={len(Q) - n}" + (f' ANOTHER ANSWER={n}' if n else ''))
    print('ALL', dict(total), 'missing files:', missing); sys.exit(bool(total['VALID REFUSED'] + total['INVALID TAKEN'] + total['STOPPED'] + total['ANOTHER ANSWER'] + len(missing)))
