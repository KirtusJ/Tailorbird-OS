#!/usr/bin/env python3
"""Names and doors of the network, with a network that this file plays and that lies: about addresses (DHCP), about names (DNS), and with somebody who
comes to a door just before it is closed. Each line of tests/programs/doors.txt has to end as it stands in WANT.
net_doors.py IMAGE [once], with IMAGE from image_with.sh HUMBOLDT KERNEL.canary tests/programs/doors.txt OUT.img. once: addresses are given only once, and nobody lies about them"""
import os, re, socket, struct, sys, threading, time
from vm import VM, OUT, disk
A, B = OUT + 'doors.a', OUT + 'doors.b'; MAC = b'\x02\0\0\0\0\x01'; aton = socket.inet_aton; ME = aton('10.9.8.77'); ROUTER = aton('10.9.8.1')
PUBLIC = aton('93.184.216.34'); NAMES = {'good.example': PUBLIC, 'other.example': PUBLIC, 'nas.local': PUBLIC, 'near.local': aton('10.9.8.5'), 'trick.example': ROUTER, 'wrongq.example': PUBLIC, 'nx.example': PUBLIC}
def total(b):
    b += b'\0' * (len(b) & 1); v = sum(struct.unpack(f'>{len(b) // 2}H', b))
    while v >> 16: v = (v & 0xffff) + (v >> 16)
    return v ^ 0xffff
def ip(src, dst, kind, d): h = struct.pack('>BBHHHBBH', 0x45, 0, 20 + len(d), 1, 0, 64, kind, 0) + src + dst; return h[:10] + struct.pack('>H', total(h)) + h[12:] + d
class Net:
    def __init__(s):
        for f in (A, B):
            if os.path.exists(f): os.remove(f)
        s.syn = []; s.conns = {}; s.s = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM); s.s.bind(B); s.him = None; threading.Thread(target=s.run, daemon=True).start()
    def send(s, k, d):
        try: s.s.sendto((s.him or b'\xff' * 6) + MAC + k + d, A)
        except OSError: pass
    def udp(s, src, dst, sp, dp, d): s.send(b'\x08\0', ip(src, dst, 17, struct.pack('>4H', sp, dp, 8 + len(d), 0) + d))
    def tcp(s, src, dst, sp, dp, seq, ack, f, d=b''):
        t = struct.pack('>HHIIBBHHH', sp, dp, seq & 0xffffffff, ack & 0xffffffff, 0x50, f, 60000, 0, 0) + d; t = t[:16] + struct.pack('>H', total(src + dst + struct.pack('>BBH', 0, 6, len(t)) + t)) + t[18:]; s.send(b'\x08\0', ip(src, dst, 6, t))
    def run(s):
        while True:
            p = s.s.recv(4096); s.him = p[6:12]
            if p[12:14] == b'\x08\x06' and p[21] == 1 and p[38:42] != ME: s.send(b'\x08\x06', bytes.fromhex('0001080006040002') + MAC + p[38:42] + p[6:12] + p[28:32])
            if p[12:14] != b'\x08\0': continue
            if p[23] == 17:
                sp, dp = struct.unpack('>HH', p[34:38]); d = p[42:34 + struct.unpack('>H', p[38:40])[0]]
                if dp == 67: s.dhcp(d)
                if dp == 53: s.dns(p[26:30], sp, d)
            if p[23] == 6: s.tcp_in(p[26:30], p[30:34], p[34:14 + struct.unpack('>H', p[16:18])[0]])
    def dhcp(s, d):
        k = d[d.index(b'\x35\x01', 240) + 2]; s.xid = d[4:8]; s.chaddr = d[28:44]
        def say(kind, who, mine, cookie=b'\x63\x82\x53\x63'): s.udp(who, b'\xff' * 4, 67, 68, b'\x02\x01\x06\0' + d[4:12] + bytes(4) + mine + bytes(8) + d[28:44] + bytes(192) + cookie + bytes([0x35, 1, kind, 0x36, 4]) + who + b'\x33\x04\0\0\x0e\x10\x01\x04\xff\xff\xff\0\x03\x04' + who + b'\x06\x04' + who + b'\xff')
        if k == 1: say(2, ROUTER, ME)
        else:
            # one without the four bytes that say what it is, the right one, and then two of somebody who was never asked: another address, and "yours is gone"
            if 'once' in sys.argv: say(5, ROUTER, ME); return
            say(5, ROUTER, aton('10.9.8.99'), b'nope'); say(5, ROUTER, ME)
            threading.Timer(1, lambda: say(5, aton('10.9.8.66'), aton('10.9.8.99'))).start(); threading.Timer(1.5, lambda: say(6, aton('10.9.8.66'), bytes(4))).start()
    def dns(s, who, port, d):
        q = d[12:]; n = []; i = 0
        while q[i]: n.append(q[i + 1:i + 1 + q[i]].decode()); i += 1 + q[i]
        n = '.'.join(n); a = NAMES.get(n); code = 3 if a is None or n == 'nx.example' else 0
        if n == 'wrongq.example': q = b'\x04evil\x07example\0\0\x01\0\x01'
        s.udp(ROUTER, who, 53, port, d[:2] + bytes([0x81, 0x80 | code]) + b'\0\x01' + struct.pack('>H', a is not None) + bytes(4) + q + (b'\xc0\x0c\0\x01\0\x01\0\0\0\x1e\0\x04' + a if a else b''))
    def tcp_in(s, src, dst, t):
        sp, dp, seq, ack = struct.unpack('>HHII', t[:12]); f = t[13]; d = t[(t[12] >> 4) * 4:]
        if f & 2 and not f & 16: s.syn.append((socket.inet_ntoa(dst), dp)); s.tcp(dst, src, dp, sp, 1000, seq + 1, 18); return
        if f & 2: s.tcp(dst, src, dp, sp, ack, seq + 1, 24, s.conns[dp]); return                 # it opened its door to one of ours, who says something at once
        if f & 1 or d: s.tcp(dst, src, dp, sp, ack, seq + len(d) + (f & 1), 16 | f & 1)
    def come(s, port, mine, says): s.conns[mine] = says; s.tcp(PUBLIC, ME, mine, port, 5000, 0, 2)
WANT = ['yes', 'no', 'no', 'yes', 'no', 'no', 'no', 'no', 'no', 'no', 'yes', 'yes', 'no', 'no', 'yes', 'no', 'yes', 'no', 'yes', 'yes', 'no']
n = Net(); v = VM(disk(sys.argv[1]), more=f' -netdev dgram,id=n0,local.type=unix,local.path={A},remote.type=unix,remote.path={B} -device virtio-net-pci,netdev=n0', name='doors'); bad = 0
def say(ok, t):
    global bad
    bad += not ok; print('good ' if ok else 'WRONG', t, flush=True)
if not v.until('doors address', 120): sys.exit('it did not start')
a = re.search(r'doors address (\S+)', v.log())[1]; say(a == '10.9.8.77', f'its address is {a}, as the one said that it asked')
if v.until('doors open 7001', 200): time.sleep(1); n.come(7001, 40001, b'I came to 7001')
if v.until('doors open 7002', 60): time.sleep(1); n.come(7002, 40002, b'I came to 7002')
v.until('doors DONE', 60); log = v.log()
for i, w in enumerate(WANT): m = re.search(rf'^doors {i} (.*): (.*?)\r?$', log, re.M); say(m and m[2] == w, f'{m[1] if m else i}: {m[2] if m else "no answer"}')
m = re.search(r'doors listener, the same place 1: (.*?)\r?$', log, re.M); say(m and m[1] == 'nobody', f'the door after it was closed: {m[1] if m else "no answer"}')
m = re.search(r'doors visitor: (.*?)\r?$', log, re.M); say(m and m[1] == 'I came to 7002', f'the right door: {m[1] if m else "no answer"}')
s = [l for l in log.splitlines() if ' stopped: ' in l]; say(not s, f'parts that stopped: {s}'); v.end(); print(f'{bad} wrong'); sys.exit(bool(bad))
