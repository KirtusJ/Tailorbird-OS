#!/usr/bin/env python3
"""A box that this file plays, honest first and then hostile, for the guest in lib/wifi_station.txt. What hostapd never does is tried here: keys sent twice (KRACK),
packets sent twice, frames in pieces, packets in packets, words that change between beacon and key frame, and a few hundred thousand broken frames. Time is
made here as well, so nothing waits.   usage: box.py HUMBOLDT [SEED]"""
import hashlib, os, random, struct, sys, time
from cryptography.hazmat.primitives import keywrap
from radio import *; from seals import *
H = os.path.abspath(sys.argv[1]); R = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 1); bad = []; ME = b'\x02\x11\x22\x33\x44\x55'; ALL = b'\xff' * 6; n_good = 0
def say(ok, w):
    global n_good; n_good += bool(ok); print('good ' if ok else 'WRONG', w, flush=True); ok or bad.append(w)
OUI = b'\x00\x0f\xac'
def rsn(way=2, pair=4, group=4, caps=0, more=b''): d = b'\1\0' + OUI + bytes([group]) + b'\1\0' + OUI + bytes([pair]) + b'\1\0' + OUI + bytes([way]) + struct.pack('<H', caps) + more; return bytes([48, len(d)]) + d
class Box:
    def __init__(s, name=b'Coal', pw=b'black diamond', way=2, mfp=0, id=b'\x02\xaa\0\0\0\1', channel=6, keyed=1):
        s.name, s.id, s.channel, s.way, s.keyed = name, id, channel, way, keyed; s.pmk = hashlib.pbkdf2_hmac('sha1', pw, name, 4096, 32); s.mfp = mfp
        s.rsn = rsn(way, caps=(0x80 if mfp else 0) | (0x40 if mfp == 2 else 0), more=b'\0\0' + OUI + b'\6' if mfp else b'') if keyed else b''; s.said = s.rsn; s.seq = 0; s.gtk = R.randbytes(16); s.gi = 1; s.igtk = R.randbytes(16); s.reset()
        s.answers = True; s.got = []; s.keyframes = []
    def reset(s): s.state = 0; s.anonce = R.randbytes(32); s.count = 0; s.pn = 0; s.gpn = 0; s.ipn = 0; s.tk = None; s.last = 0; s.numbers = []
    def head(s, t, to=ME, a3=None, more=0): s.seq = s.seq + 1 & 4095; return bytes([t, more]) + b'\0\0' + to + s.id + (a3 or s.id) + struct.pack('<H', s.seq << 4)
    def parts(s): return b'\0' + bytes([len(s.name)]) + s.name + b'\1\x08\x82\x84\x8b\x96\x0c\x12\x18\x24' + b'\3\1' + bytes([s.channel]) + s.rsn + b'\xdd\x18\x00\x50\xf2\x02\x01\x01' + bytes(18)
    def beacon(s, t=0x80, to=ALL): return s.head(t, to) + bytes(8) + b'\x64\0' + struct.pack('<H', 0x401 | (0x10 if s.keyed else 0)) + s.parts()
    def data(s, d, to=ME, src=None, seal_=True, pn=None, tid=0, more=0, amsdu=0, key=None):
        g = to[0] & 1; p = s.head(0x88, to, src or s.id, 2 | more) + bytes([tid | amsdu << 7, 0]) + d
        if not seal_: return p
        if g:
            if pn is None: s.gpn += 1; pn = s.gpn
            return seal(key or s.gtk, p, 26, pn, s.gi)
        if pn is None: s.pn += 1; pn = s.pn
        return seal(key or s.tk, p, 26, pn, 0)
    def ether(s, d, **k): return s.data(b'\xaa\xaa\3\0\0\0' + d, **k)
    def keyframe(s, info, data=b'', nonce=bytes(32), count=None, mic=True, rsc=0, kck=None):
        if count is None: s.count += 1; count = s.count
        v = {2: 2, 6: 3, 8: 0}[s.way]; b = b'\2\3' + struct.pack('>H', 95 + len(data)) + b'\2' + struct.pack('>HH', info | v, 16 if info & 8 else 0) + struct.pack('>Q', count) + nonce + bytes(16) + rsc.to_bytes(8, 'little') + bytes(8)
        q = b + bytes(16) + struct.pack('>H', len(data)) + data
        return b + (s.mic(q, kck or s.kck) if mic else bytes(16)) + q[97:]
    def mic(s, q, k): return hmac.digest(k, q, 'sha1')[:16] if s.way == 2 else mac(k, q)
    def one(s): return s.ether(b'\x88\x8e' + s.keyframe(0x88, nonce=s.anonce, mic=False), seal_=False)
    def kdes(s, said=None):
        d = (s.said if said is None else said) + b'\xdd\x16' + OUI + bytes([1, s.gi, 0]) + s.gtk
        if s.mfp: d += b'\xdd\x1c' + OUI + b'\x09\4\0' + s.ipn.to_bytes(6, 'little') + s.igtk
        d += b'\xdd' if len(d) % 8 or len(d) < 16 else b''; return d + bytes(-len(d) % 8)
    def three(s, **k): return s.keyframe(0x13c8, keywrap.aes_key_wrap(s.kek, k.pop('kdes', None) or s.kdes()), nonce=s.anonce, rsc=s.gpn, **k)
    def hears(s, p):
        'what the box answers to a frame of the guest'
        if p[4:10] not in (s.id, ALL): return []
        t = p[0]; o = []
        if t == 0x40: return [s.beacon(0x50, ME)]
        if not s.answers: return []
        if t == 0xb0 and p[24:26] == b'\0\0': s.reset(); return [s.head(0xb0) + b'\0\0\2\0\0\0']
        if t == 0: s.asked = p; s.state = 1; return [s.head(0x10) + b'\x01\x04\0\0\x01\xc0' + b'\1\x08\x82\x84\x8b\x96\x0c\x12\x18\x24'] + ([s.one()] if s.keyed else [])
        if t & 0x8c == 0x88 or t == 8:
            h = 26 if t & 0x80 else 24; b = p[h:]
            if p[1] & 0x40:
                r = opened(s.tk, p, h); assert r, 'the guest sealed something with a wrong key'; s.numbers.append(r[0]); b = r[1]
            s.got.append((bool(p[1] & 0x40), b, p[16:22]))
            if b[6:8] == b'\x88\x8e': return s.key_in(b[8:], p[1] & 0x40)
        if t == 0xd0: s.got.append(('action', bool(p[1] & 0x40), (opened(s.tk, p, 24) or (0, b''))[1] if p[1] & 0x40 else p[24:], b''))
        return o
    def key_in(s, k, sealed):
        info = struct.unpack('>H', k[5:7])[0]; s.keyframes.append((info, sealed))
        if info & 0x208 == 8:
            f = prf if s.way == 2 else kdf; x = k[17:49]; w = f(s.pmk, b'Pairwise key expansion', min(s.id, ME) + max(s.id, ME) + min(s.anonce, x) + max(s.anonce, x), 48); s.kck, s.kek, s.next = w[:16], w[16:32], w[32:48]
            q = k[:81] + bytes(16) + k[97:]; s.right = s.mic(q, s.kck) == k[81:97]; s.theirs = k[99:]
            return [s.ether(b'\x88\x8e' + s.three(), seal_=bool(sealed))] if s.right else []
        q = k[:81] + bytes(16) + k[97:]; assert s.mic(q, s.kck) == k[81:97], 'a key frame with a wrong seal'
        if info & 8:
            if s.tk != s.next: s.tk = s.next; s.pn = 0
            s.state = 2
        return []
class Air:
    def __init__(s, *boxes, talk=False, **k): s.t = 10**12; s.g = Guest(H, ME, say=talk, **k); s.boxes = list(boxes); s.sent = []; s.loops = 0; s.tuned = None; s.does(s.g.first)
    def does(s, r):
        for k, d in r:
            if k == LOOK:
                for b in s.boxes: s.g.heard(b.beacon(), b.channel, -50)
                s.g.looked()
            if k == TUNE: s.tuned = next((b for b in s.boxes if b.id == d[1:7]), None)
            if k == LEAVE: s.tuned = None
            if k == SEND:
                s.sent.append(d[1:])
                if s.tuned:
                    for f in s.tuned.hears(d[1:]): s.g.heard(f, s.tuned.channel)
    def step(s, ms=20): s.t += ms * MS; s.does(s.g.state(s.t))
    def run(s, f=lambda: False, seconds=5, beacons=True):
        e = s.t + seconds * S; k = 0
        while s.t < e:
            s.step(); k += 1
            if beacons and k % 5 == 0 and s.tuned: s.g.heard(s.tuned.beacon(), s.tuned.channel)
            if f(): return True
        return False
    def give(s, *f, opened=0):
        for x in f: s.g.heard(x, s.tuned.channel, opened=opened)
        s.step(); s.step()
    def is_in(s, seconds=5): return s.run(lambda: s.g.now['state'] == 'IN', seconds)
    def end(s, w): c = s.g.end(); say(c == 0 and not s.g.said, f'{w}: the guest goes on until the end{"" if c == 0 and not s.g.said else ": " + str(c) + " " + s.g.said}')
def joined(what, **k): b = Box(**k); a = Air(b); a.g.join(b.name, b'black diamond' if b.keyed else b''); say(a.is_in(), f'{what}: in, {a.g.now["state"]}'); return b, a
UDP = b'\x08\0' + b'E' + bytes(60)
def packets(a): r = [p[12:] for p in a.g.packets]; a.g.packets.clear(); return r
def odd(a): r, o = a.g.odd(a.t); a.does(r); return o
# ---- honest
for what, k in (('open', dict(keyed=0)), ('WPA2', {}), ('WPA2 with SHA-256', dict(way=6)), ('WPA2, frames that manage sealed', dict(mfp=2)), ('WPA2 on channel 149', dict(channel=149))):
    b, a = joined(what, **k); a.give(b.ether(UDP, seal_=bool(b.keyed))); say(packets(a) == [UDP], f'{what}: a packet arrives whole')
    a.g.event(9, b.id + ME + UDP); a.step(); a.step(); say(b.got[-1] == (bool(b.keyed), b'\xaa\xaa\3\0\0\0' + UDP, b.id), f'{what}: and one goes out'); a.g.event(9, ALL + ME + UDP); a.step(); a.step(); say(b.got[-1][2] == ALL, f'{what}: one to everybody goes to the box first')
    if b.keyed: say(b.theirs == b.asked[b.asked.index(b'\x30'  + bytes([b.theirs[1]]) + b'\1\0'):][:len(b.theirs)], f'{what}: what we say about keys is the same twice')
    a.end(what)
# ---- hostile
b, a = joined('keys twice'); k = len(a.g.keys)
for i in range(3): a.g.event(9, b.id + ME + UDP)
a.step(); before = list(b.numbers); f = b.three(); a.give(b.ether(b'\x88\x8e' + f, seal_=False), b.ether(b'\x88\x8e' + b.three(), seal_=True)); a.g.event(9, b.id + ME + UDP); a.step(); a.step()
say(len(a.g.keys) == k, 'KRACK: the third key frame again, open and sealed: no key is put in again'); say(b.numbers == sorted(set(b.numbers)) and len(b.numbers) > len(before), f'KRACK: numbers of packets go on and are never used twice: {b.numbers}'); a.end('KRACK')
b, a = joined('before it has shown its keys')
b.answers = True; f = b.ether(b'\x88\x8e' + b.three(), seal_=False); q = len(b.keyframes); k = len(a.g.keys); a.give(f); say(len(b.keyframes) == q + 1 and not b.keyframes[-1][1] and len(a.g.keys) == k, 'the third key frame came again because our answer was lost: answered again in the open, and no key is put in again'); a.end('lost answer')
b, a = joined('replay'); f = b.ether(UDP); a.give(f); x = packets(a); a.give(f, f); g = b.ether(UDP, to=ALL, src=b.id); a.give(g); y = packets(a); a.give(g, g); say(x == [UDP] and y == [UDP] and not packets(a), 'the same packet again, for us and for everybody: dropped')
f1, f2 = b.ether(UDP), b.ether(UDP + b'2'); a.give(f2, f1); say(packets(a) == [UDP + b'2'], 'an older number after a newer one: dropped'); a.give(b.ether(UDP, tid=5, pn=2)); say(packets(a) == [UDP], 'each kind of packet has numbers of its own')
f = bytearray(b.ether(UDP)); f[60] ^= 1; a.give(bytes(f)); say(not packets(a), 'a packet that was changed: dropped'); a.give(b.ether(UDP, seal_=False), b.ether(UDP, seal_=False, to=ALL, src=b.id)); say(not packets(a), 'packets in the open in a network with keys: dropped')
a.give(b.ether(UDP, more=4)); f = bytearray(b.ether(UDP)); f[22] |= 1; a.give(bytes(f)); say(not packets(a), 'frames in pieces: dropped'); a.give(b.ether(UDP, to=ALL, src=ME)); say(not packets(a), 'our own words, back from the box: dropped')
sub = lambda to, d, src=b.id: (lambda x: x + bytes(-len(x) % 4))(to + src + struct.pack('>H', len(d)) + d); D = b'\xaa\xaa\3\0\0\0' + UDP
a.give(b.data(sub(ME, D) + sub(ALL, D + b'x') + (ME + b.id + struct.pack('>H', len(D)) + D), amsdu=1)); say(packets(a) == [UDP, UDP + b'x', UDP], 'three packets in one: all three'); a.give(b.data(sub(b'\x02\x99\0\0\0\1', D) + sub(ME, b'\xaa\xaa\3\0\0\0\x88\x8e' + bytes(99)), amsdu=1)); say(not packets(a), 'packets in one that are for others, or bring keys: dropped')
a.give(b.data(b'\xaa\xaa\3\0\0\0\x08\0' + b'E\0\0\x20' + sub(ME, D), amsdu=1)); say(not packets(a), 'a packet that was turned into several on the way (FragAttacks): dropped'); a.give(b.data(sub(ME, D)[:-9] , amsdu=1)); say(not packets(a), 'several in one with a length that is not true: dropped')
say(a.g.now['state'] == 'IN' and not a.g.lines[2:], f'and still in: {a.g.lines[1:]}'); a.end('hostile packets')
b = Box(); b.said = rsn(caps=0x80, more=b'\0\0' + OUI + b'\6'); a = Air(b); a.g.join(b.name, b'black diamond'); a.run(lambda: a.g.now['why'] == 'LIED', 5); say(a.g.now['why'] == 'LIED' and a.g.now['state'] == 'ALONE' and not a.g.keys, f'its key frame says something else about keys than its beacon: {a.g.now["why"]}, no key was put in'); a.end('two answers')
for what, f in (('a wrong seal', lambda b: b.keyframe(0x13c8, keywrap.aes_key_wrap(b.kek, b.kdes()), nonce=b.anonce, kck=bytes(16))), ('wrapped with another key', lambda b: b.keyframe(0x13c8, keywrap.aes_key_wrap(bytes(16), b.kdes()), nonce=b.anonce)), ('another number than in the first one', lambda b: b.keyframe(0x13c8, keywrap.aes_key_wrap(b.kek, b.kdes()), nonce=bytes(32))), ('keys that are not wrapped', lambda b: b.keyframe(0x03c8, b.kdes(), nonce=b.anonce)), ('no key for everybody', lambda b: b.keyframe(0x13c8, keywrap.aes_key_wrap(b.kek, b.said + b'\xdd' + bytes(1)), nonce=b.anonce)), ('an old number', lambda b: b.keyframe(0x13c8, keywrap.aes_key_wrap(b.kek, b.kdes()), nonce=b.anonce, count=0)), ('a key of 32 bytes', lambda b: b.keyframe(0x13c8, keywrap.aes_key_wrap(b.kek, b.said + b'\xdd\x26' + OUI + b'\1\1\0' + bytes(34)), nonce=b.anonce))):
    b = Box(); b.three = lambda b=b, f=f: f(b); a = Air(b); a.g.join(b.name, b'black diamond'); a.is_in(4); say(not a.g.keys and a.g.now['state'] != 'IN' or what == 'an old number' and len(a.g.keys) == 2, f'the third key frame with {what}: {a.g.now["state"]}, {len(a.g.keys)} keys'); a.end(what)
b, a = joined('sealed goodbyes', mfp=1); k = len(a.g.lines); bye = lambda to=ME: b.head(0xc0, to) + b'\7\0'
a.give(bye(), bye(ALL), b.head(0xa0) + b'\3\0'); a.give(bip(bytes(16), bye(ALL), 1)); a.give(bip(b.igtk, bye(ALL), 0)); say(a.g.now['state'] == 'IN', 'goodbyes in the open, with a wrong key, with an old number: not believed'); q = [x for x in b.got if x[0] == 'action']; say(len(q) == 1 and q[0][1] and q[0][2][:2] == b'\x08\0', 'but it is asked, sealed, whether that is true')
f = b.head(0xd0) + b'\x08\1' + q[0][2][2:4]; b.pn += 1; a.give(seal(b.tk, f, 24, b.pn, 0)); a.run(seconds=3); say(a.g.now['state'] == 'IN', 'it says "I am here", sealed, and we stay'); a.give(bip(b.igtk, bye(ALL), 1)); say(a.g.now['state'] != 'IN', f'a goodbye to everybody with the right seal: believed, {a.g.now}'); say(a.is_in(20), 'and in again'); b.pn += 1; a.give(seal(b.tk, bye(), 24, b.pn, 0)); say(a.g.now['state'] != 'IN', 'one for us with the right seal: believed'); a.end('sealed goodbyes')
b, a = joined('group keys', mfp=1); n = len(a.g.keys)
def group(**k): b.gtk = k.get('gtk', R.randbytes(16)); return b.ether(b'\x88\x8e' + b.keyframe(0x1380, keywrap.aes_key_wrap(b.kek, b.kdes(b'')), rsc=k.get('rsc', 0)), seal_=k.get('seal', True))
b.gi = 2; b.gpn = 0; f = group(); a.give(f); say(len(a.g.keys) == n + 1 and a.g.keys[-1] == (2, 0, b.gtk), 'a new key for everybody'); a.give(b.ether(UDP, to=ALL)); say(packets(a) == [UDP], 'and it works'); a.give(f); b.pn += 1; a.give(group(gtk=b.gtk)); say(len(a.g.keys) == n + 1, 'the same key again: not put in again'); g = b.gpn; a.give(b.ether(UDP, to=ALL, pn=1)); say(not packets(a), 'so an old packet stays old'); a.give(group(seal=False)); say(len(a.g.keys) == n + 1, 'a key in the open: dropped'); a.end('group keys')
b = Box(keyed=0); b.keyed = 0; bcn = b.beacon; b.beacon = lambda *x: (lambda p: p[:34] + struct.pack('<H', 0x411) + p[36:])(bcn(*x)); a = Air(b); a.run(seconds=1); a.g.join(b.name, b'black diamond'); a.step(); say('WEP' in a.g.answers[21].decode(), f'WEP: {a.g.answers[21].decode()[:60]}...'); a.end('WEP')
b, a = joined('many packets at once'); b.pn += 1; a.give(seal(b.tk, b.head(0xd0) + b'\3\0\7\2\x10\0\0\0\0', 24, b.pn, 0) if b.mfp else b.head(0xd0) + b'\3\0\7\2\x10\0\0\0\0'); q = [x for x in b.got if x[0] == 'action']; say(len(q) == 1 and q[0][2][:5] == b'\3\1\7\x25\0', 'asked whether many packets may come at once: a polite no'); a.end('many at once')
for name in (b'', b'\0' * 5): b = Box(name=name); a = Air(b); a.run(seconds=1); a.g.event(8); a.step(); say(a.g.answers[23] == b'', 'a network that hides its name is not in the list'); a.end('hidden')
b = Box(mfp=1); a = Air(b, seals=1); own = a.does
def radio(r):
    'as Intel\'s card does it: seals what is marked, opens what comes, and leaves the 8 bytes with the number'
    o = []
    for k, d in r:
        if k == SEND and d[0]: a.pn = getattr(a, 'pn', 0) + 1; f = d[1:]; d = b'\0' + seal(a.g.keys[0][2], f, 26 if f[0] & 0x80 and f[0] & 0xc == 8 else 24, a.pn, 0)
        o.append((k, d))
    own(o)
open_it = opened
def heard(frame, channel, signal=-50, opened=0, was=a.g.heard):
    if frame[1] & 0x40 and frame[0] & 0xc == 8:
        g = frame[4] & 1; h = 26; r = open_it(next(k[2] for k in reversed(a.g.keys) if k[0] == (b.gi if g else 0)), frame, h); frame = frame[:h + 8] + r[1]; opened = 1
    elif frame[1] & 0x40: r = open_it(a.g.keys[0][2], frame, 24); frame = frame[:32] + r[1]; opened = 1
    was(frame, channel, signal, opened)
a.does = radio; a.g.heard = heard; a.g.join(b.name, b'black diamond'); say(a.is_in(), 'a radio that seals by itself: in'); a.give(b.ether(UDP)); say(packets(a) == [UDP], 'a packet in'); f = b.ether(UDP); a.g.heard(f, 6); a.g.heard(f, 6); a.step(); say(packets(a) == [UDP], 'the same again: dropped'); a.g.event(9, b.id + ME + UDP); a.step(); a.step(); say(b.got[-1] == (True, D, b.id), 'a packet out'); a.end('a radio that seals by itself')
# ---- broken frames
t0 = time.time(); total = 0
for state in ('alone', 'asked', 'in', 'in, safe'):
    b = Box(mfp=2 if 'safe' in state else 0); a = Air(b)
    if state != 'alone': a.g.join(b.name, b'black diamond'); b.answers = state != 'asked'; a.is_in(1)
    b.tk = b.tk or bytes(16); b.kck = getattr(b, 'kck', bytes(16)); b.kek = getattr(b, 'kek', bytes(16)); seeds = [b.beacon(), b.beacon(0x50, ME), b.head(0xb0) + b'\0\0\2\0\0\0', b.head(0xb0) + b'\3\0\1\0\0\0\x13\0' + bytes(96), b.head(0x10) + b'\1\4\0\0\1\xc0\1\1\x82', b.head(0xc0) + b'\1\0', b.head(0xd0) + b'\3\0\7\2\x10\0\0\0\0', b.head(0xd0) + b'\x08\0\1\2']
    for i in range(int(os.environ.get('ROUNDS', '150'))):
        for j in range(200):
            k = R.randrange(4)
            if k == 0: f = R.randbytes(R.randrange(0, 200))
            else:
                f = bytearray(R.choice(seeds + [b.data(sub(ME, D) * 3, amsdu=1), b.ether(UDP), b.ether(UDP, to=ALL), b.one(), b.ether(b'\x88\x8e' + b.three())]))
                for _ in range(R.choice((1, 1, 2, 5))):
                    if f: f[R.randrange(len(f)) if R.random() < .5 else R.randrange(min(len(f), 60))] = R.choice((0, 1, 2, 255, 128, R.randrange(256)))
                if R.random() < .3: f = f[:R.randrange(len(f) + 1)]
                if k == 3 and len(f) > 26 and f[0] & 0xc == 8: f = f[:26] + R.randbytes(R.randrange(40))
            a.g.heard(bytes(f), b.channel, opened=0); total += 1
        try: a.step(); b.answers = state != 'asked'
        except Exception as e: say(False, f'broken frames, {state}, round {i}: {e}'); break
        if state.startswith('in') and a.g.now['state'] != 'IN': a.is_in(8)
    a.end(f'broken frames while {state}')
print(f'{total} broken frames in {time.time() - t0:.0f} s. {n_good} good, {len(bad)} wrong'); sys.exit(bool(bad))
