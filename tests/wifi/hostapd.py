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
        for _ in range(8):
            if s.until(arp, .5) is not None: break
            s.packet(b'\xff' * 6 + ME + b'\x08\x06' + bytes.fromhex('0001080006040001') + ME + mine + bytes(6) + his)
        if not mac: return 0
        def total(x):
            x += b'\0' * (len(x) & 1); v = sum(struct.unpack(f'>{len(x) // 2}H', x))
            while v >> 16: v = (v & 65535) + (v >> 16)
            return v ^ 65535
        got = 0
        for k in range(n):
            d = os.urandom(size); c = struct.pack('>BBHHH', 8, 0, 0, 7, k) + d; c = c[:2] + struct.pack('>H', total(c)) + c[4:]; h = struct.pack('>BBHHHBBH', 0x45, 0, 20 + len(c), k, 0, 64, 1, 0) + mine + his; h = h[:10] + struct.pack('>H', total(h)) + h[12:]
            s.g.packets.clear(); s.packet(mac + ME + b'\x08\0' + h + c); got += s.until(lambda: any(p[12:14] == b'\x08\0' and p[23] == 1 and p[34] == 0 and p[42:42 + size] == d for p in s.g.packets), 2) is not None
        return got
    def end(s): c = s.g.end(); say(c == 0 and not s.g.said, 'the guest never stopped by itself' + ('' if c == 0 else f': {c} {s.g.said}'))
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
def refused(what, more, words, pw=b'black diamond'):
    b.box(0, conf('Coal', more=more, ht=0)); w = World(talk=False); w.until(lambda: w.g.now['listed'], 3); w.g.join(b'Coal', pw); w.step(); r = w.g.answers.get(21, b'').decode(); say(words in r and w.g.now['state'] != 'IN', f'{what} is refused: "{r}"')
    w.g.event(8); w.step(); l = w.g.answers[23]; say(l[3] & 4 != 0 and l[6:6 + l[0]] == b'Coal', f'{what}: it stands in the list, marked as one that cannot be used'); sent = [f for f in w.sent if f[0] != 0x40]; say(not sent, f'{what}: nothing was sent to it'); w.end()
    w = World(talk=False); w.g.join(b'Coal', pw); w.until(lambda: w.g.now['why'] == 'UNSAFE', 4); say(w.g.now['why'] == 'UNSAFE' and w.g.now['kind'] >= 16, f'{what}: the same if it was asked for before it was seen: {w.g.now["why"]}'); w.end()
@test
def refusals():
    # This kernel and this hostapd have no WEP any more, so WEP is tried in box.py only
    refused('TKIP', 'wpa=2\nwpa_key_mgmt=WPA-PSK\nrsn_pairwise=TKIP\nwpa_passphrase=black diamond\n', 'TKIP'); refused('the first WPA', 'wpa=1\nwpa_key_mgmt=WPA-PSK\nwpa_pairwise=TKIP\nwpa_passphrase=black diamond\n', 'first version of WPA')
    refused('WPA2 and the first WPA together, which seals what goes to everybody with TKIP', 'wpa=3\nwpa_key_mgmt=WPA-PSK\nwpa_pairwise=TKIP\nrsn_pairwise=CCMP\nwpa_passphrase=black diamond\n', 'TKIP')
    refused('a network of a company', 'wpa=2\nwpa_key_mgmt=WPA-EAP\nrsn_pairwise=CCMP\nieee8021x=1\neap_server=1\neap_user_file=/dev/null\nauth_server_addr=127.0.0.1\nauth_server_shared_secret=x\n', 'user name'); refused('enhanced open', 'wpa=2\nwpa_key_mgmt=OWE\nrsn_pairwise=CCMP\nieee80211w=2\n', 'Enhanced Open', b'')
@test
def wrong_password():
    for what, more, most in (('WPA2', WPA2, 25), ('WPA3', WPA3 + 'sae_pwe=2\n', 8)):
        b.box(0, conf('Coal', more=more)); w = World(); w.g.join(b'Coal', b'white diamond'); t = w.until(lambda: w.g.now['why'] == 'KEY' and w.g.now['state'] == 'ALONE', most); say(t is not None, f'{what} with a wrong password: said after {t and round(t, 1)} s, {w.g.now}')
        w.until(lambda: False, 3); say(w.g.now['why'] == 'KEY' and not w.g.kept, f'{what}: it is still said 3 s later, and the password was not kept'); w.g.join(b'Coal', b'black diamond'); say(w.is_in() is not None and w.ping() == 3, f'{what}: and then the right one works'); w.end()
@test
def hidden():
    b.box(0, conf('Coal', more=WPA2 + 'ignore_broadcast_ssid=1\n')); w = World(); w.g.event(4, b'\1Coal\0black diamond'); say(w.is_in() is not None, f'a network that hides its name: {w.g.now}'); say(w.ping() == 3, 'pings'); w.end()
@test
def known():
    b.box(0, conf('Coal', more=WPA2)); w = World(); w.g.event(10, b'\2Coal\0black diamond'); say(w.is_in() is not None, 'a known network is joined without being asked for'); w.end()
    w = World(); w.g.event(10, b'\2Other\0black diamond'); w.until(lambda: w.g.now['why'] == 'NONE_KNOWN', 4); say(w.g.now['why'] == 'NONE_KNOWN', f'nothing known is there: {w.g.now}'); w.end()
@test
def weaker():
    b.box(0, conf('Coal')); w = World(); w.g.event(10, b'\2Coal\0black diamond'); w.until(lambda: w.g.now['why'] == 'WEAKER', 4); say(w.g.now['why'] == 'WEAKER' and all(f[0] == 0x40 for f in w.sent), f'an open network with the name of one that had a password is left alone: {w.g.now}')
    b.box(0, conf('Coal', more=WPA2)); say(w.is_in(25) is not None, 'and when the right one is back, it is joined'); w.end()
@test
def new_keys():
    for what, more in (('WPA2', WPA2), ('WPA3', WPA3 + 'sae_pwe=2\n')):
        w = simple(f'{what}, new keys for everybody every 2 s and for us every 3 s', more + 'wpa_group_rekey=2\nwpa_ptk_rekey=3\n', 1 if what == 'WPA2' else 2); n = ok = 0; e = time.time() + 14
        while time.time() < e: n += 2; ok += w.ping(n=2)
        g = [k for k in w.g.keys if k[0] in (1, 2, 3)]; p = [k for k in w.g.keys if k[0] == 0]; say(len(g) >= 5 and len(p) >= 4 and len(set(p)) == len(p) and len({k[2] for k in g}) == len(g), f'{what}: {len(p)} keys of our own and {len(g)} for everybody, each put in once'); say(ok >= n - 2 and w.g.now['state'] == 'IN', f'{what}: {ok} of {n} pings meanwhile, and never out: {w.g.lines[-1]}')
        w.g.packets.clear(); b.sh('arping -c 3 -w 3 -I wlan0 10.9.8.77 >/dev/null 2>&1 &'); say(w.until(lambda: any(p[:6] == b'\xff' * 6 and p[12:14] == b'\x08\x06' for p in w.g.packets), 5) is not None, f'{what}: what goes to everybody is heard with the newest key'); w.end()
@test
def comes_and_goes():
    w = simple('WPA2', WPA2, 1); w.g.lines.clear()
    b.cli(0, 'deauthenticate 02:11:22:33:44:55'); t = w.until(lambda: w.g.now['state'] != 'IN', 3); say(t is not None, f'thrown out: {w.g.now}'); t = w.is_in(12); say(t is not None and w.ping() == 3, f'in again after {t and round(t, 1)} s')
    b.stop(0); t = w.until(lambda: w.g.now['state'] != 'IN', 3); say(t is not None, f'the box is switched off and says so: {w.g.now}'); w.until(lambda: False, 6); b.box(0, conf('Coal', more=WPA2)); t = w.is_in(40); say(t is not None and w.ping() == 3, f'the box is back, and we are in after {t and round(t, 1)} s')
    b.sh('kill -STOP $(cat /tmp/h0.pid); ip link set wlan0 down'); w.g.lines.clear(); t = w.until(lambda: w.g.now['state'] != 'IN', 12); say(t is not None and 3 < t < 8 and w.g.now['why'] == 'LOST', f'the box vanishes without a word: noticed after {t and round(t, 1)} s, {w.g.now}'); b.sh('kill -9 $(cat /tmp/h0.pid)'); w.end()
@test
def two_boxes():
    b.box(0, conf('Coal', more=WPA2)); b.box(1, conf('Coal', c=36, more=WPA2)); w = World(); w.g.join(b'Coal', b'black diamond'); say(w.is_in() is not None and w.g.now['channel'] == 36, f'of two boxes that are equally strong, the one on channel 36: {w.g.now}'); say(w.ping(i=1) == 3, 'pings'); b.sh('ip link set wlan1 down')
    t = w.until(lambda: w.g.now['state'] == 'IN' and w.g.now['channel'] == 6, 15); say(t is not None and w.ping() == 3, f'it vanishes, and we are in the other one after {t and round(t, 1)} s'); b.stop(1, 'KILL'); w.end()
@test
def forged():
    'somebody in the air who is not the box says that we have to go'
    D = lambda why: b'\xc0\0\0\0' + ME + b'\x02' + bytes(5) + b'\x02' + bytes(5) + b'\x10\x77' + struct.pack('<H', why)
    w = simple('WPA2 with sealed frames that manage', WPA2 + 'ieee80211w=2\n', 1)
    for why in (1, 3, 6, 7): w.g.heard(D(why), 6); w.g.heard(D(why).replace(ME, b'\xff' * 6), 6); w.until(lambda: False, 1.3)
    say(w.g.now['state'] == 'IN' and w.ping() == 3 and len(w.g.keys) == 3, f'forged goodbyes change nothing: {w.g.now["state"]}, keys {len(w.g.keys)}'); w.end()
@test
def box_restarts_with_safe():
    'the box forgets us without a word (power cut), and says it does not know us. That is not sealed, so we ask, get no answer, and come again'
    w = simple('WPA3', WPA3 + 'sae_pwe=2\n', 2); b.sh('kill -9 $(cat /tmp/h0.pid)'); b.box(0, conf('Coal', more=WPA3 + 'sae_pwe=2\n')); e = time.time() + 20; n = 0
    while time.time() < e and n < 3: n = w.ping()
    say(n == 3, f'in again and {n} of 3 pings: {w.g.now}, {w.g.lines[-3:]}'); w.end()
@test
def many():
    'what a person does in an evening, in short: two thousand packets, large and small'
    w = simple('WPA2', WPA2, 1); t = time.time(); n = w.ping(n=300, size=1300); say(n >= 299, f'{n} of 300 large pings, {(time.time() - t) / 300 * 1000:.1f} ms each'); r, o = w.g.odd(now()); say(not any(o[i] for i in (3, 5, 6, 7, 8, 10, 11, 12, 14, 15)), f'nothing was dropped for a reason that should not be there: {o}'); w.end()
@test
def full_house():
    b.box(0, conf('Coal', more=WPA2 + 'macaddr_acl=1\n')); w = World(); w.g.join(b'Coal', b'black diamond'); t = w.until(lambda: w.g.now['state'] == 'ALONE' and w.g.now['why'] in ('REFUSED', 'SILENT'), 40); say(t is not None, f'a box that wants nobody: {w.g.now} after {t and round(t, 1)} s, {w.g.lines[-2:]}'); w.end()
if __name__ == '__main__':
    for f in tests:
        if ONLY and f.__name__ not in ONLY: continue
        print('----', f.__name__, flush=True)
        try: f()
        except Exception as e: say(False, f'{f.__name__}: {type(e).__name__}: {e}'); os.environ.get('LOG') and print(b.log(0)[-6000:])
    b.end(); print(f'{len(bad)} wrong'); sys.exit(bool(bad))
