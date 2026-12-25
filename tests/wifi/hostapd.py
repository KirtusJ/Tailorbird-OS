#!/usr/bin/env python3
"""The guest (lib/wifi_station.txt) in networks of hostapd on Linux' simulated radios: real access points, real kernels, only the air is missing. boxes.py makes
the machine they run in. usage: hostapd.py HUMBOLDT [NAME...]     HUMBOLDT is hall.humboldt. NAME: only these tests"""
import os, struct, sys, time
from boxes import Boxes, freq_of
from radio import *
H = os.path.abspath(sys.argv[1]); ONLY = sys.argv[2:]; bad = []; b = Boxes(); ME = b'\x02\x11\x22\x33\x44\x55'
def say(ok, w): print('good ' if ok else 'WRONG', w, flush=True); ok or bad.append(w)
now = lambda: time.monotonic_ns()
class World:
    'one guest in the air of these boxes'
    def __init__(s, talk=True, **k): s.g = Guest(H, ME, say=talk, **k); s.looks = 0; s.deaf = False; s.sent = []; s.heard_ = []; s.do(s.g.first)
    def do(s, r):
        for k, d in r:
            if k == LOOK:
                s.looks = time.time() + .45
                for c in (1, 6, 11, 36, 149):
                    for name in [b''] + [x for x in d.split(b'\0') if x]: b.put(c, b'\x40\0\0\0' + b'\xff' * 6 + ME + b'\xff' * 6 + b'\0\0' + b'\0' + bytes([len(name)]) + name + b'\x01\x08\x82\x84\x8b\x96\x0c\x12\x18\x24')
            if k == TUNE: b.there((ME, d[0]))
            if k == LEAVE: s.g.channel = 0
            if k == SEND: s.sent.append(d[1:]); s.g.channel and not s.deaf and b.put(s.g.channel, d[1:])
    def step(s):
        for c, f, t in b.take(.01):
            if s.deaf or f[10:16] == ME: continue
            # a real radio hears nothing of what goes to others
            if not f[4] & 1 and f[4:10] != ME: continue
            if s.looks or c == s.g.channel: s.heard_.append(f); s.g.heard(f, c, -45)
        if s.looks and time.time() > s.looks: s.looks = 0; s.g.looked()
        s.do(s.g.state(now()))
    def until(s, f, t=10):
        e = time.time() + t; a = time.time()
        while time.time() < e:
            s.step()
            if f(): return time.time() - a
        return None
    def is_in(s, t=10): return s.until(lambda: s.g.now['state'] == 'IN', t)
    def packet(s, d): s.g.event(9, d)
    def ping(s, i=0, n=3, size=56, to=1):
        'n questions to the box itself, over ARP and ICMP. How many are answered'
        mine = bytes([10, 9, 8 + i, 77]); his = bytes([10, 9, 8 + i, to]); s.g.packets.clear(); s.packet(b'\xff' * 6 + ME + b'\x08\x06' + bytes.fromhex('0001080006040001') + ME + mine + bytes(6) + his); mac = None
        def arp():
            nonlocal mac
            for p in s.g.packets:
                if p[12:14] == b'\x08\x06' and p[20:22] == b'\0\2' and p[28:32] == his: mac = p[22:28]
            return mac
        if s.until(arp, 3) is None: return 0
        def total(x):
            x += b'\0' * (len(x) & 1); v = sum(struct.unpack(f'>{len(x) // 2}H', x))
            while v >> 16: v = (v & 65535) + (v >> 16)
            return v ^ 65535
        got = 0
        for k in range(n):
            d = os.urandom(size); c = struct.pack('>BBHHH', 8, 0, 0, 7, k) + d; c = c[:2] + struct.pack('>H', total(c)) + c[4:]; h = struct.pack('>BBHHHBBH', 0x45, 0, 20 + len(c), k, 0, 64, 1, 0) + mine + his; h = h[:10] + struct.pack('>H', total(h)) + h[12:]
            s.g.packets.clear(); s.packet(mac + ME + b'\x08\0' + h + c); got += s.until(lambda: any(p[12:14] == b'\x08\0' and p[23] == 1 and p[34] == 0 and p[42:42 + size] == d for p in s.g.packets), 2) is not None
        return got
    def end(s): c = s.g.end(); say(c == 0 and not s.g.said, 'the guest did not stop by itself' + ('' if c == 0 else f': {c} {s.g.said}'))
BASE = 'ssid={n}\nhw_mode={m}\nchannel={c}\ncountry_code=US\nwmm_enabled=1\nieee80211n={ht}\n'
def conf(n, c=6, ht=1, more=''): return BASE.format(n=n, m='g' if c < 15 else 'a', c=c, ht=ht) + more
WPA2 = 'wpa=2\nwpa_key_mgmt=WPA-PSK\nrsn_pairwise=CCMP\nwpa_passphrase=black diamond\n'
WPA3 = 'wpa=2\nwpa_key_mgmt=SAE\nrsn_pairwise=CCMP\nieee80211w=2\nsae_password=black diamond\n'
tests = []
def test(f): tests.append(f); return f
def simple(what, more, kind, pw=b'black diamond', name='Coal', **k):
    b.box(0, conf(name, more=more, **k)); w = World(); w.g.join(name.encode(), pw); t = w.is_in(); say(t is not None and w.g.now['kind'] == kind, f'{what}: in after {t and round(t, 2)} s, {w.g.now}'); n = w.ping(); say(n == 3, f'{what}: {n} of 3 pings'); n = w.ping(size=1400, n=2); say(n == 2, f'{what}: {n} of 2 large pings'); return w
@test
def open_(): w = simple('an open network', '', 0, b''); w.end()
@test
def wpa2(): w = simple('WPA2', WPA2, 1); say(w.g.kept == {b'Coal': (1, b'black diamond')}, 'it is written down, once it worked'); w.end()
@test
def wpa2_5ghz(): w = simple('WPA2 on channel 36', WPA2, 1, c=36); w.end()
@test
def wpa2_old(): w = simple('WPA2 without newer rates and without qualities', WPA2 + 'wmm_enabled=0\n', 1, ht=0); w.end()
@test
def wpa2_sha256(): w = simple('WPA2 with SHA-256', WPA2.replace('WPA-PSK', 'WPA-PSK-SHA256') + 'ieee80211w=2\n', 1); w.end()
@test
def wpa2_safe(): w = simple('WPA2 with sealed frames that manage', WPA2 + 'ieee80211w=1\n', 1); w.end()
@test
def wpa3(): w = simple('WPA3', WPA3 + 'sae_pwe=0\n', 2); w.end()
@test
def wpa3_newer(): w = simple('WPA3, hash to element only', WPA3 + 'sae_pwe=1\n', 2); w.end()
@test
def wpa3_both(): w = simple('WPA3 or WPA2', WPA3.replace('=SAE', '=SAE WPA-PSK').replace('80211w=2', '80211w=1') + 'wpa_passphrase=black diamond\nsae_require_mfp=1\nsae_pwe=2\n', 3); w.end()
@test
def wpa3_busy(): w = simple('WPA3 by a box that wants its words back first', WPA3 + 'sae_pwe=2\nsae_anti_clogging_threshold=0\n', 2); w.end()
@test
def odd_name(): w = simple('a name that is no text', WPA2, 1, name='Höhle 7'); w.end()
if __name__ == '__main__':
    for f in tests:
        if ONLY and f.__name__ not in ONLY: continue
        print('----', f.__name__, flush=True)
        try: f()
        except Exception as e: say(False, f'{f.__name__}: {type(e).__name__}: {e}'); os.environ.get('LOG') and print(b.log(0)[-6000:])
    b.end(); print(f'{len(bad)} wrong'); sys.exit(bool(bad))
