#!/usr/bin/env python3
"""Inspect the service's Ethernet frames and lease clock using a synthetic DHCP server.

python3 tests/net_dhcp.py [HUMBOLDT]. No sockets. See RFC 2131 table 4,
section 4.4.5, RFC 2132 sections 9.11–12 and RFC 768.
"""
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
H = Path(sys.argv[1] if len(sys.argv) > 1 else os.environ.get(
    'HUMBOLDT', ROOT.parent / 'humboldt/humboldt')).resolve()
MAC = bytes.fromhex('525400123456')
GATE = bytes.fromhex('020000000001')
SERVER, BACKUP, IP, ALL = 0xc0a80101, 0xc0a80102, 0xc0a80188, 0xffffffff
TX = 0x12345678
SECOND = 10**9
SUMMARY = struct.Struct('<6Qq')

# Keep the production initialization. A tick at 100 seconds follows a request
# sent at 95. The adapter's output is returned verbatim, then a state record.
FIXTURE = r'''
    s[N_UP] = SECOND
    s[N_MAC] = "\x52\x54\0\x12\x34\x56"
    s[N_LINE] = bytes(27) s[N_LINE][0] = 1 paste(s[N_LINE], 13, s[N_MAC])
    s[N_LOOKED] = now()
    s[N_DHCP] = parameters[0]
    s[N_DHCPID] = 0x12345678
    s[N_DHCPTIME] = get4(parameters, 1) * SECOND
    if s[N_DHCP] > 0 {
        s[N_SERVER] = 0xc0a80101
        s[N_REQUESTED] = 95 * SECOND
        s[N_LEASE] = 0xc0a80188
    }
    if s[N_DHCP] >= 2 {
        s[N_IP] = s[N_LEASE] s[N_MASK] = 0xffffff00
        s[N_REBIND] = get4(parameters, 5) * SECOND
        s[N_END] = get4(parameters, 9) * SECOND
        set8(s[N_ARP], 0, s[N_SERVER])
        paste(s[N_ARP], 8, "\x02\0\0\0\0\x01")
    }
    if parameters[13] {
        # Hold a real renewal and an unrelated datagram behind missing ARP.
        set8(s[N_ARP], 0, 0)
        dhcp_out(s, 3)
        udp_out(s, "stay", s[N_SERVER], 12000 | 53 << 16)
    }
    if len(frame) > 0 { packet(s, frame) } else { timers(s, now()) }
    if parameters[13] { packet(s, read("late-arp")) }
    out = bytes(56)
    set8(out, 0, s[N_DHCP]) set8(out, 8, s[N_SERVER]) set8(out, 16, s[N_IP])
    set8(out, 24, s[N_DHCPTIME]) set8(out, 32, s[N_REBIND]) set8(out, 40, s[N_END])
    set8(out, 48, s[N_DHCPID])
    put(out)
    return 0
}
'''


def compile_service(folder):
    for path in (ROOT / 'lib').glob('*.txt'):
        shutil.copy(path, folder)
    lib = folder / 'os.txt'
    text = lib.read_text().replace('return host(0, 1)', 'return 100 * SECOND')
    text = text.replace('return host(5, 1 | to << 8, a, b, c)',
                        'if to != CARD | 2 << 8 { stop("unexpected request") } put(a) return 1')
    lib.write_text(text)
    src = (ROOT / 'programs/net.txt').read_text()
    start = src.rindex('\n', 0, src.index('serve(NET)')) + 1
    src = src[:start] + FIXTURE + src[src.index('\n}', start) + 2:]
    src = src.replace('fn main()', 'fn main(parameters, frame)', 1)
    src = src.replace('host(5, 13)', '""').replace('host(5, 26, CARD)', '1')
    src = src.replace('random(4)', r'"\x78\x56\x34\x12"')
    (folder / 'cases.txt').write_text(src)
    subprocess.run([H, 'make', 'cases.txt', '--output', 'cases.hb'], cwd=folder,
                   stdout=subprocess.DEVNULL, check=True)


def checksum(data):
    data += bytes(len(data) % 2)
    result = sum(v for v, in struct.iter_unpack('>H', data))
    while result > 65535:
        result = (result >> 16) + (result & 65535)
    return result ^ 65535


def server_frame(kind=5, server=SERVER, to=ALL, lease=120, t1=None, t2=None,
                 xid=TX, checked=True):
    payload = bytearray(240)
    struct.pack_into('>BBBBI', payload, 0, 2, 1, 6, 0, xid)
    struct.pack_into('>I', payload, 16, IP if kind != 6 else 0)
    payload[28:34] = MAC
    payload[236:] = b'\x63\x82\x53\x63'
    payload += bytes([53, 1, kind])
    for key, value in [(54, server), (51, lease), (1, 0xffffff00), (58, t1), (59, t2)]:
        if value is not None:
            payload += struct.pack('>BBI', key, 4, value)
    payload += b'\xff'
    n = 8 + len(payload)
    udp = struct.pack('>4H', 67, 68, n, 0) + payload
    if checked:
        check = checksum(struct.pack('>IIHH', server, to, 17, n) + udp)
        udp = udp[:6] + struct.pack('>H', check or 0xffff) + udp[8:]
    header = struct.pack('>BBHHHBBHII', 0x45, 0, n + 20, 1, 0, 64, 17, 0, server, to)
    return (b'\xff' * 6 if to == ALL else MAC) + GATE + b'\x08\0' + header[:10] + struct.pack(
        '>H', checksum(header)) + header[12:] + udp


def inspect_frame(frame, kind, to, source, selecting=False, xid=TX):
    assert len(frame) == 342
    assert frame[:14] == (b'\xff' * 6 if to == ALL else GATE) + MAC + b'\x08\0'
    assert frame[23] == 17 and checksum(frame[14:34]) == 0
    assert struct.unpack('>II', frame[26:34]) == (source, to)
    assert struct.unpack('>HHH', frame[34:40]) == (68, 67, 308)
    assert checksum(struct.pack('>IIHH', source, to, 17, 308) + frame[34:]) == 0
    data = frame[42:]
    assert data[:8] == struct.pack('>BBBBI', 1, 1, 6, 0, xid)
    assert data[10:16] == struct.pack('>HI', 0 if source else 0x8000, source)
    assert data[28:34] == MAC and data[236:240] == b'\x63\x82\x53\x63'
    at, options = 240, {}
    while data[at] != 255:
        key, n = data[at:at + 2]
        assert key not in options
        options[key] = data[at + 2:at + 2 + n]
        at += 2 + n
    assert options[53] == bytes([kind]) and {1, 3, 6, 51, 58, 59, 114} <= set(options[55])
    if selecting:
        assert options[50] == struct.pack('>I', IP) and options[54] == struct.pack('>I', SERVER)
    else:
        assert 50 not in options and 54 not in options


def run(folder):
    (folder / 'late-arp').write_bytes(MAC + GATE + bytes.fromhex('08060001080006040002') +
                                     GATE + struct.pack('>I', SERVER) + MAC + struct.pack('>I', IP))

    def step(phase, frame=b'', due=100, rebind=150, end=220, queued=False):
        (folder / 'parameters').write_bytes(struct.pack('<BIIIB', phase, due, rebind, end, queued))
        p = subprocess.run([H, 'run', 'cases.hb', 'parameters', '-', '--read', '.', '--allow', 'log',
                            '--allow', 'functions', '--allow', 'random', '--allow', 'time'],
                           cwd=folder, input=frame, capture_output=True, timeout=10)
        if p.returncode:
            raise RuntimeError(p.stderr.decode())
        return p.stdout[:-SUMMARY.size], SUMMARY.unpack(p.stdout[-SUMMARY.size:])

    discover, _ = step(0)
    inspect_frame(discover, 1, ALL, 0)
    choose, state = step(0, server_frame(kind=2))
    inspect_frame(choose, 3, ALL, 0, selecting=True)
    assert state[:3] == (1, SERVER, 0)
    assert step(2, due=101)[0] == b''
    renew, state = step(2)
    inspect_frame(renew, 3, SERVER, IP)
    assert state[3] == 150 * SECOND
    assert step(2, rebind=400, end=500)[1][3] == 250 * SECOND
    rebind, state = step(2, rebind=100)
    inspect_frame(rebind, 3, ALL, IP)
    assert state[0] == 3 and state[3] == 160 * SECOND
    restart, state = step(3, rebind=90, end=100)
    inspect_frame(restart, 1, ALL, 0)
    assert state[:3] == (0, 0, 0)
    print('good discover, select, T1 unicast, retry deadlines, T2 broadcast and expiry restart')

    for t1, t2, renew, rebind in [(None, None, 60, 105), (20, 95, 20, 95),
                                  (10, None, 10, 105), (None, 90, 60, 90),
                                  (95, 90, 60, 105), (10, 120, 60, 105),
                                  (0xffffffff, 0xffffffff, 60, 105)]:
        frame, state = step(1, server_frame(t1=t1, t2=t2))
        assert not frame and state == (2, SERVER, IP, (95 + renew) * SECOND,
                                       (95 + rebind) * SECOND, 215 * SECOND, -1), state
    print('good 7 default, custom, partial and invalid timer pairs anchored to request time')

    accepted = [server_frame(), server_frame(to=IP), server_frame(checked=False)]
    for ack in accepted:
        assert step(2, ack)[1][-1] == -1
    assert step(3, server_frame(server=BACKUP))[1][:3] == (2, BACKUP, IP)
    assert step(3, server_frame(kind=6, server=BACKUP))[1][:3] == (0, 0, 0)
    damaged = bytearray(server_frame())
    damaged[40] ^= 1
    for bad in [damaged, server_frame(xid=1), server_frame(lease=5),
                server_frame(server=BACKUP), server_frame(kind=6, server=BACKUP),
                server_frame(lease=None)]:
        assert step(2, bad)[1] == (2, SERVER, IP, 100 * SECOND, 150 * SECOND, 220 * SECOND, TX)
    assert step(1, damaged)[1][0] == 1
    assert step(2, server_frame(), end=100)[1][:3] == (0, 0, 0)
    print('good unicast and broadcast checksums, server replacement only at T2, stale ACK rejection')
    for frame in [server_frame(), b'']:
        traffic, _ = step(2, frame, rebind=100, queued=True)
        assert traffic[12:14] == traffic[54:56] == b'\x08\x06'
        middle = traffic[84:-46]
        if frame:
            assert not middle
        else:
            inspect_frame(middle, 3, ALL, IP)
        assert traffic[-46:-40] == GATE and traffic.endswith(b'stay')
    print('good late ARP releases the unrelated packet only after grant or rebind')


if __name__ == '__main__':
    if not __debug__:
        sys.exit('Run without -O to enable assertions')
    with TemporaryDirectory() as temp:
        compile_service(Path(temp))
        run(Path(temp))
