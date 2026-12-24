"""Servers for bad_servers.py. A TLS 1.3 server written from RFC 9846 for this test alone, which breaks one rule on each port, and a man in the middle who has
no key, in front of a server that is OpenSSL's. Certificates are made here. usage: liar.py FOLDER. Prints the ports, then serves."""
import datetime, hashlib, hmac, ipaddress, os, socket, ssl, struct, sys, threading, time
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization as S
from cryptography.hazmat.primitives.asymmetric import ec, padding, rsa, x25519
from cryptography.hazmat.primitives.ciphers.aead import AESGCM, ChaCha20Poly1305
from cryptography.x509.oid import ExtendedKeyUsageOID as E, NameOID
D = datetime.timedelta; NOW = datetime.datetime.now(datetime.timezone.utc)
# ---- Certificates
nm = lambda n: x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, n)])
def cert(sub, key, iss, ikey, ext=(), a=-5, b=60):
    c = x509.CertificateBuilder().subject_name(nm(sub)).issuer_name(nm(iss)).public_key(key.public_key()).serial_number(x509.random_serial_number()).not_valid_before(NOW + D(days=a)).not_valid_after(NOW + D(days=b))
    ski = x509.SubjectKeyIdentifier.from_public_key; c = c.add_extension(ski(key.public_key()), False).add_extension(x509.AuthorityKeyIdentifier.from_issuer_subject_key_identifier(ski(ikey.public_key())), False)
    if any(isinstance(e, x509.BasicConstraints) for e, _ in ext) and not any(isinstance(e, x509.KeyUsage) for e, _ in ext): c = c.add_extension(x509.KeyUsage(False, False, False, False, False, True, True, False, False), True)
    for e, crit in ext: c = c.add_extension(e, crit)
    return c.sign(ikey, hashes.SHA256())
CA = lambda n=None: (x509.BasicConstraints(True, n), True); SAN = lambda *n: (x509.SubjectAlternativeName([x509.DNSName(i) for i in n]), False)
K = lambda: ec.generate_private_key(ec.SECP256R1()); RK = K(); ROOT = cert('Outside Root', RK, 'Outside Root', RK, [CA()])
EKU = lambda *u: (x509.ExtendedKeyUsage(list(u)), False); NC = lambda p, x: (x509.NameConstraints([x509.DNSName(i) for i in p] or None, [x509.DNSName(i) for i in x] or None), True)
UNKNOWN = (x509.UnrecognizedExtension(x509.ObjectIdentifier('1.3.6.1.4.1.99999.7'), b'\x05\x00'), True)
def chain(leaf=(SAN('a.test'),), *mids, key=None):
    """mids: extensions of each certificate in between, from the root on"""
    ik, iname, out = RK, 'Outside Root', []
    for i, m in enumerate(mids): k = K(); n = f'Between {i} {os.urandom(3).hex()}'; out.insert(0, cert(n, k, iname, ik, m)); ik, iname = k, n
    k = key or K(); return k, [cert('a.test', k, iname, ik, leaf)] + out
GOOD = chain()
# ---- TLS 1.3 with SHA-256
H = lambda b: hashlib.sha256(b).digest(); HM = lambda k, b: hmac.digest(k, b, 'sha256')
def EXP(s, label, c, n): l = b'tls13 ' + label.encode(); return HM(s, struct.pack('>HB', n, len(l)) + l + bytes([len(c)]) + c + b'\1')[:n]
u8 = lambda b: bytes([len(b)]) + b; u16 = lambda b: struct.pack('>H', len(b)) + b; u24 = lambda b: len(b).to_bytes(3, 'big') + b
msg = lambda t, b: bytes([t]) + u24(b); X = lambda t, b: struct.pack('>H', t) + u16(b); RETRY = bytes.fromhex('cf21ad74e59a6111be1d8c021e65b891c2a211167abb8c5e079e09e2c8a8339c')
class Peer:
    def __init__(s, c): s.c = c; s.b = b''; s.out = s.inn = None; s.log = b''
    def keys(s, secret, suite): return [(AESGCM if suite == 0x1301 else ChaCha20Poly1305)(EXP(secret, 'key', b'', 16 if suite == 0x1301 else 32)), EXP(secret, 'iv', b'', 12), 0, secret]
    def seal(s, k, inner): n = (int.from_bytes(k[1], 'big') ^ k[2]).to_bytes(12, 'big'); k[2] += 1; h = b'\x17\3\3' + struct.pack('>H', len(inner) + 16); return h + k[0].encrypt(n, inner, h)
    def plain(s, t, b): s.c.sendall(bytes([t]) + b'\3\3' + u16(b))
    def send(s, t, b): s.c.sendall(s.seal(s.out, b + bytes([t]))) if s.out else s.plain(t, b)
    def record(s):
        while len(s.b) < 5 or len(s.b) < 5 + int.from_bytes(s.b[3:5], 'big'):
            d = s.c.recv(65536)
            if not d: raise EOFError
            s.b += d
        n = 5 + int.from_bytes(s.b[3:5], 'big'); r, s.b = s.b[:n], s.b[n:]
        if r[0] == 23 and s.inn: k = s.inn; q = k[0].decrypt((int.from_bytes(k[1], 'big') ^ k[2]).to_bytes(12, 'big'), r[5:], r[:5]).rstrip(b'\0'); k[2] += 1; return q[-1], q[:-1]
        return r[0], r[5:]
    def get(s, t):
        while 1:
            k, d = s.record()
            if k == 21: raise ConnectionError('alert ' + d.hex())
            if k == t: return d
BODY = b'every word of this answer was sent. ' * 40
def answer(n): return b'HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nContent-Length: %d\r\n\r\n' % len(BODY) + BODY
def talk(c, how, who):
    """how: names of the rules that are broken"""
    s = Peer(c); ch = s.get(22); s.log += ch; sid = ch[39:39 + ch[38]]; i = 39 + ch[38]; i += 2 + int.from_bytes(ch[i:i + 2], 'big'); i += 1 + ch[i]; end = i + 2 + int.from_bytes(ch[i:i + 2], 'big'); i += 2; ext = {}
    while i < end: t, n = struct.unpack('>HH', ch[i:i + 4]); ext[t] = ch[i + 4:i + 4 + n]; i += 4 + n
    suite = 0x1303; key, certs = who; hello = lambda rnd, su, e, sid=sid: msg(2, b'\3\3' + rnd + u8(sid) + struct.pack('>HB', su, 1 if 'packed' in how else 0) + u16(e)); ver = X(43, b'\3\4')
    if 'retry' in how:                                          # again, with P-256
        s.log = msg(254, H(s.log)); times = 2 if 'twice' in how else 1
        for _ in range(times):
            r = hello(RETRY, 0x1301 if 'other suite' in how else 0x1303, ver + X(51, b'\0\x17') + (X(44, u16(bytes(30000))) if 'large cookie' in how else X(44, u16(b'please')) if 'cookie' in how else b'')); [s.plain(22, r[i:i + 16000]) for i in range(0, len(r), 16000)]; s.log += r; ch = s.get(22); s.log += ch
        j = ch.index(b'\0\x17\0\x41\4') + 4; mine = ec.generate_private_key(ec.SECP256R1()); shared = mine.exchange(ec.ECDH(), ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), ch[j:j + 65])); share = b'\0\x17' + u16(mine.public_key().public_bytes(S.Encoding.X962, S.PublicFormat.UncompressedPoint))
    else:
        q = ext[51][2:]; theirs = None
        while q: g, l = struct.unpack('>HH', q[:4]); theirs = q[4:4 + l] if g == 29 else theirs; q = q[4 + l:]
        mine = x25519.X25519PrivateKey.generate(); share = b'\0\x1d' + u16(mine.public_key().public_bytes(S.Encoding.Raw, S.PublicFormat.Raw)); shared = mine.exchange(x25519.X25519PublicKey.from_public_bytes(theirs))
        if 'zero share' in how: share = b'\0\x1d\0\x20' + bytes(32); shared = bytes(32)
    e = ver + X(51, share)
    if 'unasked in hello' in how: e += X(0xfe0d, b'\1\2\3')
    if 'twice in hello' in how: e += ver
    if 'old version' in how: e = X(51, share)
    sh = hello(os.urandom(32), 0x1304 if 'suite not offered' in how else suite, e, sid=os.urandom(32) if 'other session' in how else sid); s.log += sh
    ee = msg(8, u16((X(0x2a, b'') if 'unasked in extensions' in how else b'') + (X(51, share) if 'forbidden in extensions' in how else b'') + (X(16, u16(u8(b'h2'))) if 'other protocol' in how else b'')))
    if 'over the border' in how: s.plain(22, sh + ee)           # one record, half of it before the keys and half behind
    else: s.plain(22, sh)
    z = bytes(32); early = HM(z, z); hs = HM(EXP(early, 'derived', H(b''), 32), shared); h = H(s.log); cs, ss = EXP(hs, 'c hs traffic', h, 32), EXP(hs, 's hs traffic', h, 32); s.inn = s.keys(cs, suite); s.out = s.keys(ss, suite); ms = HM(EXP(hs, 'derived', H(b''), 32), z)
    s.plain(20, b'\1')
    def say(m, t=22): s.log += m; s.send(t, m)
    if 'over the border' in how: s.log += ee
    elif 'extensions in the open' in how: s.log += ee; s.plain(22, ee)
    elif 'long record' in how: s.log += ee; s.c.sendall(s.seal(s.out, ee + bytes([22]) + bytes(16500 - len(ee))))      # ours says how long it may be, with its zeros
    elif 'no extensions' not in how: say(ee)
    if 'flood' in how:
        for _ in range(9): m = msg(8, u16(X(16, bytes(60000)))); s.log += m; [s.send(22, m[i:i + 16000]) for i in range(0, len(m), 16000)]
    if 'extensions again' in how: say(ee)
    if 'nothing in a record' in how: s.send(22, b'')
    if 'only zeros' in how: s.c.sendall(s.seal(s.out, bytes(20)))
    if 'other change' in how: s.plain(20, b'\2')
    crt = lambda cc: msg(11, b'\0' + u24(b''.join(u24(x.public_bytes(S.Encoding.DER)) + u16(X(0x1234, b'') if 'unasked in certificate' in how else b'') for x in cc)))
    if 'no certificate' in how: say(msg(11, b'\0' + u24(b'')))
    say(crt(certs))
    if 'certificate again' in how: say(crt(certs))
    tbs = b' ' * 64 + b'TLS 1.3, server CertificateVerify\0' + H(s.log)
    if isinstance(key, rsa.RSAPrivateKey): old = 'old padding' in how; alg, sig = (0x0401, key.sign(tbs, padding.PKCS1v15(), hashes.SHA256())) if old else (0x0804, key.sign(tbs, padding.PSS(padding.MGF1(hashes.SHA256()), 32), hashes.SHA256()))
    else: alg, sig = (0x0403, key.sign(tbs, ec.ECDSA(hashes.SHA256())))
    if 'no proof' not in how: say(msg(15, struct.pack('>H', alg) + u16(sig)))
    if 'extensions late' in how: say(ee)
    f = HM(EXP(ss, 'finished', b'', 32), H(s.log)); f = f[:-1] + bytes([f[-1] ^ 1]) if 'wrong end' in how else f; say(msg(20, f)); h = H(s.log); ca, sa = EXP(ms, 'c ap traffic', h, 32), EXP(ms, 's ap traffic', h, 32)
    d = s.get(22); assert d[4:] == HM(EXP(cs, 'finished', b'', 32), h), 'their end is wrong'
    s.inn = s.keys(ca, suite); s.out = s.keys(sa, suite); q = b''
    while b'\r\n\r\n' not in q: q += s.get(23)
    a = answer(0)
    if 'change late' in how: s.plain(20, b'\1')
    if 'odd kind' in how: s.send(99, b'what is this')
    if 'data in the open' in how: s.plain(22, b'\4' + u24(b'nonsense in the open'))
    if 'new keys, odd' in how: s.send(22, b'\x18\0\0\1\7'); s.out = s.keys(EXP(sa, 'traffic upd', b'', 32), suite)
    if 'new keys' in how: s.send(22, b'\x18\0\0\1\0'); s.out = s.keys(EXP(sa, 'traffic upd', b'', 32), suite)
    if 'ticket' in how: s.send(22, msg(4, bytes(8) + u8(b'n') + u16(b'ticket') + u16(b'')))
    if 'who are you, late' in how: s.send(22, msg(13, u8(b'ctx') + u16(X(13, u16(b'\4\3')))))
    if 'slow' in how: a = b'HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nConnection: close\r\n\r\n'; s.send(23, a); [(time.sleep(3), s.send(23, BODY[i * 120:i * 120 + 120])) for i in range(12)]; a = b''
    if a: s.send(23, a)
    s.send(21, b'\1\0')
# ---- The man in the middle: an honest server behind him, which sends 12 pieces. After piece 4 he does something, and then nothing comes any more
PIECE = lambda i: b'piece %02d of 12. ' % i + b'x' * 84 + b'\n'
def honest(ctx, port, chunked):
    s = socket.create_server(('127.0.0.1', port), backlog=20)
    def one(c):
        try:
            c = ctx.wrap_socket(c, server_side=True); q = b''
            while b'\r\n\r\n' not in q: q += c.recv(4096)
            c.sendall(b'HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\n' + (b'Transfer-Encoding: chunked\r\n\r\n' if chunked else b'Connection: close\r\n\r\n')); time.sleep(.02)
            for i in range(1, 13): p = PIECE(i); c.sendall(b'%x\r\n' % len(p) + p + b'\r\n' if chunked else p); time.sleep(.01)
            if chunked: c.sendall(b'0\r\n\r\n')
            c.unwrap()
        except Exception: pass
    while 1: c, _ = s.accept(); threading.Thread(target=one, args=(c,), daemon=True).start()
def middle(c, port, act):
    u = socket.create_connection(('127.0.0.1', port)); u.settimeout(20)
    def up():
        try:
            while 1:
                d = c.recv(65536)
                if not d: break
                u.sendall(d)
        except OSError: pass
    threading.Thread(target=up, daemon=True).start(); b = b''; seen = 0
    while 1:
        while len(b) < 5 or len(b) < 5 + int.from_bytes(b[3:5], 'big'):
            d = u.recv(65536)
            if not d: return
            b += d
        n = 5 + int.from_bytes(b[3:5], 'big'); r, b = b[:n], b[n:]
        # a piece is recognized by its length alone: he cannot read it
        if r[0] == 23 and 100 <= n - 5 - 17 <= 112:
            seen += 1
            if seen == 5 and act != 'nothing':
                if act == 'says goodbye in the open': c.sendall(b'\x15\3\3\0\2\1\0')
                if act == 'changes a bit': c.sendall(r[:40] + bytes([r[40] ^ 1]) + r[41:])
                time.sleep(.3); return                          # and then he cuts the line
        c.sendall(r)
def cases():
    """number of the port, what is wrong, what has to happen: 1 the answer is taken, 0 it is not, and where that is written"""
    R = rsa.generate_private_key(65537, 2048); L = [(1, 'nothing', '', set(), GOOD), (1, 'nothing, with another curve', '', {'retry'}, GOOD), (1, 'nothing, with a ticket and new keys', '', {'ticket', 'new keys'}, GOOD), (1, 'nothing, with an RSA key', '', set(), chain(key=R))]
    L += [(1, 'nothing: a CA that may only sign for .test', '', set(), chain((SAN('a.test'),), [CA(0), NC(['test'], [])])), (1, 'nothing: a certificate for servers', '', set(), chain((SAN('a.test'), EKU(E.SERVER_AUTH)), [CA(1)], [CA(0)]))]
    L += [(1, 'nothing, but slow: 12 pieces in 36 seconds', '', {'slow'}, GOOD), (1, 'nothing, but wants something repeated', '4.3.2', {'retry', 'cookie'}, GOOD)]
    A = '5280 4.2.1.10'
    L += [(0, 'a CA that may only sign for corp.example', A, set(), chain((SAN('a.test'),), [CA(0), NC(['corp.example'], [])])), (0, 'a CA that may not sign for .test', A, set(), chain((SAN('a.test'),), [CA(0), NC([], ['test'])]))]
    L += [(0, 'a CA that may sign no other CA, and did', '5280 4.2.1.9', set(), chain((SAN('a.test'),), [CA(0)], [CA(0)])), (0, 'a certificate for persons, not for servers', '5280 4.2.1.12', set(), chain((SAN('a.test'), EKU(E.CLIENT_AUTH, E.EMAIL_PROTECTION)))), (0, 'something critical that nobody knows', '5280 4.2', set(), chain((SAN('a.test'), UNKNOWN)))]
    ku = x509.KeyUsage(True, False, False, False, False, False, False, False, False); L += [(0, 'a CA whose key is not for signing certificates', '5280 4.2.1.3', set(), chain((SAN('a.test'),), [CA(0), (ku, True)]))]
    for want, what, sec, how in ((0, 'another number of the session', '4.2.3', 'other session'), (0, 'packed', '4.2.3', 'packed'), (0, 'a cipher that was not offered', '4.2.3', 'suite not offered'), (0, 'no version 1.3', '4.3.1', 'old version'), (0, 'an extension in the hello that nobody asked for', '4.3', 'unasked in hello'), (0, 'the same extension twice', '4.3', 'twice in hello'),
        (0, 'another cipher after beginning again', '4.2.4', 'retry other suite'), (0, 'begins again twice', '4.2.4', 'retry twice'), (0, 'wants 30,000 bytes repeated', '', 'retry large cookie'), (0, 'half a megabyte of extensions', '4.4.1', 'flood'), (0, 'a secret of zeros', '7.4.2', 'zero share'), (0, 'a message over the border of the keys', '5.1', 'over the border'), (0, 'extensions in the open, behind the keys', '5', 'extensions in the open'), (0, 'no extensions', '4.4.1', 'no extensions'), (0, 'extensions twice', '4.4.1', 'extensions again'), (0, 'extensions behind the proof', '4.4.1', 'extensions late'),
        (0, 'an extension nobody asked for', '4.3', 'unasked in extensions'), (0, 'an extension that may not stand there', '4.4.1', 'forbidden in extensions'), (0, 'a protocol that was not offered', '7301 3.2', 'other protocol'), (0, 'an empty certificate message first', '4.5.1', 'no certificate'), (0, 'the certificate twice', '4.5.2', 'certificate again'), (0, 'an extension at the certificate that nobody asked for', '4.5.1', 'unasked in certificate'), (0, 'no proof', '4.5.2', 'no proof'), (0, 'a wrong end', '4.5.3', 'wrong end'),
        (0, 'a record with nothing in it', '5.4', 'nothing in a record'), (0, 'a record of zeros only', '5.4', 'only zeros'), (0, 'a change of ciphers that says 2', '5', 'other change'), (0, 'a record that is too long inside', '5.2', 'long record'), (0, 'a change of ciphers after the end', '5', 'change late'), (0, 'a record of a kind that does not exist', '5', 'odd kind'), (0, 'a message in the open among the data', '5', 'data in the open'), (0, 'new keys, asked for with a 7', '4.7.3', 'new keys, odd'), (0, 'asks later who is there', '4.7.2', 'who are you, late')):
        L.append((want, what, sec, {how} if not how.startswith('retry ') else {'retry', how[6:]}, GOOD))
    L.append((0, 'the proof with the old padding', '4.3.3', {'old padding'}, chain(key=R)))
    for ch in (0, 1):
        t = ', in chunks' if ch else ', to the end of the connection'
        L += [(1, 'he does nothing' + t, '', 'nothing', ch), (0, 'he says goodbye in the open' + t, '5, 6.1', 'says goodbye in the open', ch), (0, 'he changes a bit' + t, '5.2', 'changes a bit', ch), (0, 'he cuts the line' + t, '9112 8' if ch else '9112 9.8', 'cuts', ch)]
    return L
if __name__ == '__main__':
    os.makedirs(sys.argv[1], exist_ok=True); os.chdir(sys.argv[1]); open('root.crt', 'wb').write(ROOT.public_bytes(S.Encoding.PEM)); L = cases(); k, c = GOOD
    open('good.pem', 'wb').write(k.private_bytes(S.Encoding.PEM, S.PrivateFormat.PKCS8, S.NoEncryption()) + b''.join(i.public_bytes(S.Encoding.PEM) for i in c)); ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); ctx.load_cert_chain('good.pem'); ctx.minimum_version = ssl.TLSVersion.TLSv1_3
    for ch in (0, 1): threading.Thread(target=honest, args=(ctx, 9198 + ch, ch), daemon=True).start()
    def serve(n, case):
        s = socket.create_server(('127.0.0.1', 9100 + n), backlog=20)
        def one(c):
            try: middle(c, 9198 + case[4], case[3]) if isinstance(case[3], str) else talk(c, case[3], case[4])
            except Exception as e: print(n, case[1], repr(e)[:200], file=sys.stderr, flush=True)
            time.sleep(.2)
            try: c.shutdown(socket.SHUT_RDWR)
            except OSError: pass
            c.close()
        while 1: c, _ = s.accept(); threading.Thread(target=one, args=(c,), daemon=True).start()
    for n, case in enumerate(L): threading.Thread(target=serve, args=(n, case), daemon=True).start()
    import json; open('cases', 'w').write(json.dumps([[a, b, d] for a, b, d, *_ in L])); print('ready', len(L), len(BODY), len(PIECE(1)) * 12, flush=True); threading.Event().wait()
