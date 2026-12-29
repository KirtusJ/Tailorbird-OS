#!/usr/bin/env python3
"""A network that this file plays, and takes apart piece by piece: the cable, whoever gives addresses, the router, whoever knows names, and what is
behind them. After each step the system has to say how it stands, within so many seconds, and to say the right reason.

net_state.py IMAGE [CARD] [WORDS], with IMAGE from console.sh. CARD: virtio-net-pci, e1000 or e1000e"""
import os, re, socket, struct, sys, threading, time
from vm import VM, OUT, disk
image = sys.argv[1]; card = sys.argv[2] if len(sys.argv) > 2 else 'virtio-net-pci'; bad = []
A, B = OUT + 'wire.a', OUT + 'wire.b'
def total(b):
    b += b'\0' * (len(b) & 1); v = sum(struct.unpack(f'>{len(b) // 2}H', b))
    while v >> 16: v = (v & 0xffff) + (v >> 16)
    return v ^ 0xffff
class Net:
    """One wire. gives: who gives addresses; router, names, outside: who answers. lies: an address for every name. sign: option 114"""
    def __init__(s):
        s.gives = s.router = s.names = s.outside = True; s.lies = None; s.sign = None; s.way = True; s.lease = 3600; s.base = '10.9.8.'; s.asked = []; s.mac = b'\x02\x00\x00\x00\x00\x01'; s.given = 0
        for f in (A, B):
            if os.path.exists(f): os.remove(f)
        s.s = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM); s.s.bind(B); threading.Thread(target=s.run, daemon=True).start()
    def ip(s, n): return socket.inet_aton(s.base + str(n))
    def send(s, p):
        try: s.s.sendto(p, A)
        except OSError: pass
    def udp(s, to_mac, src, dst, sp, dp, d):
        u = struct.pack('>4H', sp, dp, 8 + len(d), 0) + d; h = struct.pack('>BBHHHBBH', 0x45, 0, 20 + len(u), 1, 0, 64, 17, 0) + src + dst; h = h[:10] + struct.pack('>H', total(h)) + h[12:]
        s.send(to_mac + s.mac + b'\x08\x00' + h + u)
    def run(s):
        while True:
            p = s.s.recv(4096); me = p[6:12]
            if p[12:14] == b'\x08\x06' and s.router and p[21] == 1 and p[38:42] == s.ip(1): s.send(me + s.mac + bytes.fromhex('0806000108000604') + b'\0\x02' + s.mac + s.ip(1) + me + p[28:32])
            if p[12:14] != b'\x08\x00' or p[23] != 17: continue
            sp, dp = struct.unpack('>HH', p[34:38]); d = p[42:]
            if dp == 67 and s.gives: s.dhcp(me, d)
            if dp == 53 and s.router and s.names: s.dns(me, p[26:30], sp, d)
    def dhcp(s, me, d):
        o = d[240:]; k = o[o.index(b'\x35\x01') + 2]; q = o.find(b'\x37'); s.wants = o[q + 2:q + 2 + o[q + 1]] if q >= 0 else b''
        r = b'\x35\x01' + (b'\x02' if k == 1 else b'\x05') + b'\x36\x04' + s.ip(1) + b'\x33\x04' + struct.pack('>I', s.lease) + b'\x01\x04\xff\xff\xff\x00' + (b'\x03\x04' + s.ip(1) if s.way else b'') + b'\x06\x04' + s.ip(1)
        if s.sign: r += bytes([114, len(s.sign)]) + s.sign
        s.given += k != 1; s.udp(b'\xff' * 6, s.ip(1), b'\xff' * 4, 67, 68, b'\x02\x01\x06\0' + d[4:12] + bytes(4) + s.ip(77) + bytes(8) + d[28:44] + bytes(192) + b'\x63\x82\x53\x63' + r + b'\xff')
    def dns(s, me, who, port, d):
        s.asked.append(d[12:]); code, an = (3, b'') if s.outside else (2, b'')
        if s.lies: code = 0; an = b'\xc0\x0c\0\x01\0\x01\0\0\0\x3c\0\x04' + socket.inet_aton(s.lies)
        s.udp(me, s.ip(1), who, 53, port, d[:2] + bytes([0x81, 0x80 | code]) + d[4:6] + struct.pack('>H', bool(an)) + bytes(4) + d[12:] + an)
n = Net(); v = VM(disk(image), more=f' -netdev dgram,id=n0,local.type=unix,local.path={A},remote.type=unix,remote.path={B} -device {card},netdev=n0', name='netstate')
def last(): l = re.findall(r'^network: (.*?)\r?$', v.log(), re.M); return l[-1] if l else ''
def want(what, text, most, least=0):
    a = time.time()
    while time.time() - a < most and not re.match(text, last()): time.sleep(.02)
    t = time.time() - a; ok = re.match(text, last()) and t >= least
    if not ok: bad.append(what)
    print('good ' if ok else 'WRONG', f'{what}: "{last()}" after {t:.1f} s' + ('' if ok else f', and not "{text}" within {least} to {most}'), flush=True); return ok
def steady(what, text, for_):
    'and it stays like that: no flicker'
    k = len(re.findall('^network: ', v.log(), re.M)); time.sleep(for_); m = len(re.findall('^network: ', v.log(), re.M)) - k; ok = m == 0 and re.match(text, last()); print('good ' if ok else 'WRONG', f'{what}: {m} changes in {for_} s', flush=True); ok or bad.append(what)
if not v.until('console ready', 90): sys.exit('it did not start')
OK = r'Connected\. $'
want('at the start', OK, 12); steady('nothing happens', OK, 20)
v.do('set_link n0 off'); want('the cable is pulled', r'Not connected\. The cable is out', 1.5); steady('it stays out', 'Not connected', 3)
v.do('set_link n0 on'); want('it is put back', OK, 4)
n.router = False; want('the router falls silent', r'Not connected\. The router does not answer', 16); steady('it stays silent', 'Not connected', 6); n.router = True; want('it is back', OK, 6)
n.outside = False; want('nobody outside any more', r'No internet\. The router answers, but it reaches nobody', 75); steady('it stays like that', 'No internet', 10); n.outside = True; want('they are back', OK, 6)
n.names = False; want('who knows names is silent', r'No internet\. The router answers\. Who should know', 75); n.names = True; want('he is back', OK, 7)
v.do('set_link n0 off'); want('out again', 'Not connected', 1.5); n.gives = False; v.do('set_link n0 on'); want('nobody gives an address', r'Not connected\. The cable is in, but nobody', 13, 8); n.gives = True; want('now somebody does', OK, 6)
v.do('set_link n0 off'); want('out again', 'Not connected', 1.5); n.base = '192.168.44.'; v.do('set_link n0 on'); want('another network behind the same cable', OK, 4)
if not re.search(r'network address 192\.168\.44\.77', v.log()): bad.append('the old address stayed'); print('WRONG the old address stayed')
v.do('set_link n0 off'); want('out again', 'Not connected', 1.5); n.lies = '192.168.44.1'; v.do('set_link n0 on'); want('every name leads to the network itself', r'No internet\. This network seems to want you to sign in', 6); steady('it stays like that', 'No internet', 5); n.lies = None; want('signed in', OK, 6)
v.do('set_link n0 off'); want('out again', 'Not connected', 1.5); n.sign = b'https://sign.example/in'; v.do('set_link n0 on'); want('advertising an API does not mean we are captive', OK, 6); n.sign = None
if 'sign.example' in v.log(): bad.append('device-specific portal URI in log')
v.do('set_link n0 off'); want('out again', 'Not connected', 1.5); n.way = False; v.do('set_link n0 on'); want('a network without a router', r'No internet\. This network has no router', 6); n.way = True
v.do('set_link n0 off'); want('out again', 'Not connected', 1.5); n.lease = 60; v.do('set_link n0 on'); want('an address for a minute only', OK, 4); n.gives = False; want('nobody makes it longer', r'Not connected\. The cable is in, but nobody', 78, 50); n.gives = True; n.lease = 3600; want('and then somebody does', OK, 6)
k = len(n.asked); time.sleep(30); print(f'{len(n.asked) - k} questions for names in 30 quiet seconds'); len(n.asked) - k > 1 and bad.append('too many questions')
if len(set(n.asked)) != len(n.asked): bad.append('the same name twice: it could come from a memory')
s = [l for l in v.log().splitlines() if 'stopped:' in l]; v.end(); print('parts that stopped:', s, '\n' + f'{len(bad)} wrong', *bad, sep='\n  '); sys.exit(bool(bad or s))
