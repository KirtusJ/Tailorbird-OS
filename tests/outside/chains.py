#!/usr/bin/env python3
"""Whom does the system believe? `trusted` in lib/tls.txt, with lib/trust.txt, against x509-limbo: chains of certificates, and for each the right answer.
usage: chains.py HUMBOLDT LIMBO [LIB] [NAMES]
LIMBO is a clone of github.com/C2SP/x509-limbo. The library is judged as it is, but for two places in which it asks the kernel: the clock and the roots.
Roots become a name and a key, as tests/library/roots.py makes them. That is all that the system keeps of a root, so chains whose fault lies in the root
are counted on their own, and so is what the claims of 24 December 2026 set apart (acr/claude-2/01_Claims.md)."""
import collections, datetime, json, os, re, struct, subprocess, sys, tempfile, warnings
warnings.filterwarnings('ignore')
from cryptography import x509
from cryptography.hazmat.primitives import serialization as S
from vectors import program, answers
L = json.load(open(sys.argv[2] + '/limbo.json'))['testcases']; ONLY = sys.argv[4] if len(sys.argv) > 4 else ''; NOW = int(os.environ.get('NOW', '1798146000')) * 1000    # 24 December 2026
def ours(name, t):
    """The clock and the roots come from the question, and not from the kernel. Nothing else is changed"""
    C = {'tls.txt': [('believed(l, n, t[T_NAME])', 'believed(l, n, t)')],
         'trust.txt': [('fn believed(l, n, name) {', 'fn believed(l, n, t) {\n    name = t[T_NAME]'), ('w[W_TIME] = time_now()', 'w[W_TIME] = time_now(t[24])'), ('fn time_now() {', 'fn time_now(clock_) {'), ('roots = host(5, 12, "roots", 0)', 'roots = t[25]'),
                       ('d = date_of(host(0) / 86400000)', 'd = date_of(clock_ / 86400000)'), ('s = host(0) / 1000 % 86400', 's = clock_ / 1000 % 86400')]}
    for a, b in C.get(name, []): assert t.count(a) == 1, a; t = t.replace(a, b)
    return t
def der(b, i):
    n = b[i + 1]; j = i + 2
    if n > 127: k = n & 127; n = int.from_bytes(b[j:j + k], 'big'); j += k
    return b[i], j, j + n
def raw(pem):
    import base64; return base64.b64decode(''.join(l for l in pem.split('\n') if l and l[0] != '-'))
def root(b):
    _, a, _ = der(b, 0); _, i, e = der(b, a); parts = []
    while i < e: t, _, j = der(b, i); parts.append((t, b[i:j])); i = j
    if parts[0][0] == 0xa0: parts.pop(0)
    n, k = parts[4][1], parts[5][1]; return struct.pack('<HH', len(n), len(k)) + n + k
u3 = lambda n: n.to_bytes(3, 'big')
def message(certs):
    l = b''.join(u3(len(c)) + c + b'\0\0' for c in certs); m = b'\0' + u3(len(l)) + l; return b'\x0b' + u3(len(m)) + m
APART = {'has-crl', 'max-chain-depth', 'has-mldsa', 'pedantic-rfc5280', 'pedantic-webpki-eku', 'pedantic-webpki-subscriber-key', 'pedantic-serial-number', 'pedantic-public-suffix-wildcard', 'pedantic-webpki', 'rfc5280-incompatible-with-webpki', 'denial-of-service'}
def why_apart(c):
    f = set(c['features'] or []) & APART
    if f: return sorted(f)[0]
    if c['id'].startswith('webpki::'): return 'a rule for browsers'
    if re.search(r'root|trust-anchor', c['id']) and 'bettertls' not in c['id']: return 'about the root'
    return ''
def more():
    """Chains that x509-limbo does not have, found by planting mistakes that it did not notice. Made here; OpenSSL has to agree with what is right (ossl_says)"""
    import ipaddress; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import liar as Z; S_ = S.Encoding.PEM; A = []
    ip = lambda n: (x509.SubjectAlternativeName([x509.IPAddress(ipaddress.ip_address(n))]), False); only = lambda n: (x509.NameConstraints([x509.IPAddress(ipaddress.ip_network(n))], None), True); no = lambda n: (x509.NameConstraints(None, [x509.IPAddress(ipaddress.ip_network(n))]), True)
    def add(name, ok, certs, peer='a.test', kind='DNS'): pem = [c.public_bytes(S_).decode() for c in certs]; A.append(dict(id='own::' + name, features=[], description=name, validation_kind='SERVER', trusted_certs=[Z.ROOT.public_bytes(S_).decode()], untrusted_intermediates=pem[1:], peer_certificate=pem[0], validation_time=Z.NOW.isoformat(), expected_result='SUCCESS' if ok else 'FAILURE', expected_peer_name=dict(kind=kind, value=peer)))
    a, b, c = Z.K(), Z.K(), Z.K(); san = [Z.SAN('a.test')]; top = Z.cert('Mid', a, 'Outside Root', Z.RK, [Z.CA()]); low = Z.cert('Low', b, 'Mid', a, [Z.CA()])
    add('good, one between', 1, [Z.cert('a.test', c, 'Mid', a, san), top]); add('good, two between', 1, [Z.cert('a.test', c, 'Low', b, san), low, top])
    add('signed by somebody else with the name of the one above', 0, [Z.cert('a.test', c, 'Mid', b, san), top]); add('the one in the middle is signed by somebody else', 0, [Z.cert('a.test', c, 'Low', b, san), Z.cert('Low', b, 'Mid', c, [Z.CA()]), top]); add('the one in the middle has the right name and a wrong seal', 0, [Z.cert('a.test', c, 'Mid', a, san), Z.cert('Mid', a, 'Outside Root', b, [Z.CA()])])
    bad = x509.load_der_x509_certificate(Z.cert('a.test', c, 'Mid', a, san).public_bytes(S.Encoding.DER).replace(b'a.test', b'b.test')); add('one letter was changed after it was signed', 0, [bad, top], 'b.test')
    ku = x509.KeyUsage(True, False, False, False, False, False, True, False, False); add('the key above is not for signing certificates', 0, [Z.cert('a.test', c, 'Mid', a, san), Z.cert('Mid', a, 'Outside Root', Z.RK, [Z.CA(), (ku, True)])])
    for n, ok in (('10.1.2.6', 1), ('10.1.2.7', 1), ('10.1.2.5', 0), ('10.1.2.8', 0)): add(f'only 10.1.2.6/31, and it is {n}', ok, [Z.cert('a.test', c, 'Mid', a, [ip(n)]), Z.cert('Mid', a, 'Outside Root', Z.RK, [Z.CA(), only('10.1.2.6/31')])], n, 'IP')
    for n, ok in (('10.1.2.6', 0), ('10.1.2.7', 1)): add(f'never 10.1.2.6, and it is {n}', ok, [Z.cert('a.test', c, 'Mid', a, [ip(n)]), Z.cert('Mid', a, 'Outside Root', Z.RK, [Z.CA(), no('10.1.2.6/32')])], n, 'IP')
    for t in A:
        d = tempfile.mkdtemp(); [open(f'{d}/{n}', 'w').write(''.join(v)) for n, v in (('r', t['trusted_certs']), ('u', t['untrusted_intermediates']), ('p', [t['peer_certificate']]))]; n = t['expected_peer_name']
        ok = not subprocess.run(['openssl', 'verify', '-CAfile', d + '/r', '-no-CApath', '-untrusted', d + '/u', '-purpose', 'sslserver', '-verify_ip' if n['kind'] == 'IP' else '-verify_hostname', n['value'], d + '/p'], capture_output=True).returncode; assert ok == (t['expected_result'] == 'SUCCESS'), ('OpenSSL does not agree', t['id'])
    return A
if __name__ == '__main__':
    L += more()
    P = program('chains.txt', ours); Q = []; left = collections.Counter()
    for c in L:
        if not re.search(ONLY, c['id']): continue
        n = c['expected_peer_name']
        if c['validation_kind'] != 'SERVER': left['for clients'] += 1; continue
        if not n: left['without a name'] += 1; continue
        when = int(datetime.datetime.fromisoformat(c['validation_time'].replace('Z', '+00:00')).timestamp() * 1000) if c['validation_time'] else NOW
        m = message([raw(c['peer_certificate'])] + [raw(p) for p in c['untrusted_intermediates']])
        Q.append((c, f"{n['value'].encode().hex()} {when} {m.hex()} {b''.join(root(raw(p)) for p in c['trusted_certs']).hex()}"))
    A = answers(P, [q for _, q in Q]); T = collections.defaultdict(collections.Counter); taken = []; refused = collections.Counter()
    for (c, _), a in zip(Q, A):
        apart = why_apart(c); g = c['id'].split('::')[0] + ('::' + c['id'].split('::')[1] if c['id'].startswith('bettertls') else '')
        want = c['expected_result'] == 'SUCCESS'; got = a == '='
        k = 'STOPPED' if a.startswith('stopped') else 'right' if want == got else 'WRONGLY TAKEN' if got else 'wrongly refused'
        T[(apart and 'apart: ' + apart) or g][k] += 1
        if k in ('WRONGLY TAKEN', 'STOPPED'): taken.append((apart, c['id'], c['description'].strip().split('\n')[0][:150], a if k == 'STOPPED' else ''))
        if k == 'wrongly refused': refused[(g if not apart else 'apart', a)] += 1
    print(len(L), 'chains,', len(Q), 'asked,', dict(left))
    for g, k in sorted(T.items()): print(f'{g:45}', ' '.join(f'{a}={b}' for a, b in k.items()))
    hard = [t for t in taken if not t[0]]; m = int(os.environ.get('SHOW', 60))
    print('\nWRONGLY TAKEN, not set apart:', len(hard)); [print('  ', *t[1:], sep=' | ') for t in [x for x in hard if 'bettertls' not in x[1]][:m] + [x for x in hard if 'bettertls' in x[1]][:min(m, 9999) if m > 1000 else 5]]
    print('\nWRONGLY TAKEN, set apart:', len(taken) - len(hard)); [print('  ', *t, sep=' | ') for t in taken if t[0]][:m]
    print('\nvalid ones refused, by reason:'); [print('  ', n, *k, sep=' | ') for k, n in refused.most_common()]
    sys.exit(bool(hard))
