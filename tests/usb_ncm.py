#!/usr/bin/env python3
"""Check NCM using Humboldt with a simulated USB controller.

Run python3 tests/usb_ncm.py [HUMBOLDT]. The fixtures below construct independent
control transcripts and wire images using the USB-IF CDC NCM 1.1 specification
(https://www.usb.org/sites/default/files/NCM11.pdf, sections 3, 6 and 7).
No QEMU or USB hardware is exercised by this test.
"""
import os
from pathlib import Path
import random
import shutil
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
H = Path(sys.argv[1] if len(sys.argv) > 1 else os.environ.get(
    'HUMBOLDT', ROOT.parent / 'humboldt/humboldt')).resolve()
rng = random.Random(8910)


def params(formats=3, rx=16384, tx=16384, divisor=4, remainder=0, align=4):
    return struct.pack('<HHIHHHHIHHHH', 28, formats, rx, 4, 0, 4, 0,
                       tx, divisor, remainder, align, 0)


def config(caps=17, slave=5, proto=1):
    # Communication interface 2. Skip unrelated data interface 3.
    parts = [
        bytes([9, 4, 2, 0, 1, 2, 13, 0, 0]),
        bytes([5, 36, 0, 32, 1]),
        bytes([5, 36, 6, 2, slave]),
        bytes([13, 36, 15, 9, 0, 0, 0, 0, 234, 5, 0, 0, 0]),
        bytes([6, 36, 26, 0, 1, caps]),
        bytes([7, 5, 129, 3, 16, 0, 8]),
        bytes([9, 4, 3, 0, 2, 10, 0, 0, 0]),
        bytes([7, 5, 130, 2, 0, 2, 0, 7, 5, 2, 2, 0, 2, 0]),
        bytes([9, 4, 5, 0, 0, 10, 0, proto, 0]),
        bytes([9, 4, 5, 1, 2, 10, 0, proto, 0]),
        bytes([7, 5, 131, 2, 0, 2, 0, 7, 5, 3, 2, 0, 2, 0]),
    ]
    return struct.pack('<BBH5B', 9, 2, 9 + sum(map(len, parts)), 3, 1, 0, 128, 50) + b''.join(parts)


def packet(op, p=b'', size=512):
    return op + struct.pack('<HH', len(p), size) + p


# The fixture replaces the physical controller calls only. Setup packets and
# outgoing bulk transfers are recorded verbatim. Never give it a real device.
HARNESS = r'''
fn main(stream) {
    at = 0
    while at < len(stream) {
        n = get2(stream, at + 1)
        run_case(stream[at], stream[at + 5 : at + 5 + n], get2(stream, at + 3))
        at += 5 + n
    }
}
fn run_case(op, d, size) {
    u = list(28)
    v = list(22)
    v[V_B] = 0
    v[V_M] = bytes(20480)
    v[V_RINGS] = bytes(4 * RING)
    set8(v[V_RINGS], 2 * RING + R_SIZE, size)
    u[U_ME] = 0
    u[U_NETWHO] = 0
    u[U_NETHOW] = 3
    u[U_QUEUED] = 0
    u[U_QUEUE] = bytes(4096)
    if op == 'c' {
        u[U_QUEUE] = d
        w = net_way(u, v, 1)
        if kind(w) != 3 { put("?") return 0 }
        put(w[W_HOW], w[W_DATA], w[W_IN][2], w[W_OUT][2])
        if net_opened(u, v, w) { put("Y", u[U_MAC][0 : 6]) }
        else { if kind(u[U_NET]) != 0 { stop("activated after failure") } put("N") }
        return 0
    }
    u[U_NET] = v
    if op == 'r' {
        paste(v[V_M], 4 * PAGE, d)
        packet_came(u, v, 1 | 13 << 8 | (2048 - len(d)) << 16)
        put(u[U_QUEUE][0 : u[U_QUEUED]], 0, 0)
        return 0
    }
    u[U_LAYOUT] = ncm_layout(d[0 : 28])
    u[U_SEQ] = 65535
    if not net_send(u, d[28 : len(d)]) { put("N") }
    else if u[U_SEQ] != 0 { stop("sequence wrap") }
}
fn control(u, v, q) {
    d = u[U_QUEUE]
    if q & 65535 == 0x680 {
        paste(v[V_M], PAGE + 2048, d[29 : 29 + (q >> 48)])
        return 1
    }
    b = bytes(8)
    set8(b, 0, q)
    put(b)
    if b[1] == 0x86 { put(said(v, 4)) }
    if b[1] == 0x88 { put(said(v, 2)) }
    if b[1] == d[0] { return 0 }
    if b[1] == 0x80 { paste(v[V_M], PAGE + 2048, d[1 : 29]) }
    return 1
}
fn name_of(u, v, i) { if i == 9 { return "026432109abc" } return "" }
fn opened(u, v, a, k) { return 1 }
fn next_packet(u, v) { return 0 }
fn bulk(u, v, k, w) {
    if k != 2 or w & 0xffffffffff != 4 * PAGE + 2048 { stop("wrong pipe") }
    put("Y", v[V_M][4 * PAGE + 2048 : 4 * PAGE + 2048 + (w >> 40)])
    return 1
}
'''


def compile_driver(folder):
    for name in ('usb', 'devices', 'os'):
        shutil.copyfile(ROOT / 'lib' / (name + '.txt'), folder / (name + '.txt'))
    source = (ROOT / 'programs/usb.txt').read_text()
    for name in ('main', 'control', 'name_of', 'opened', 'next_packet', 'bulk'):
        source = source.replace('fn ' + name + '(', 'fn old_' + name + '(')
    (folder / 'driver.txt').write_text(source.replace('now()', '12345') + HARNESS)
    subprocess.run([H, 'make', 'driver.txt', '--output', 'driver.hb'], cwd=folder,
                   check=True, stdout=subprocess.DEVNULL)


def check(folder, label, cases):
    data = b''.join(x for x, _ in cases)
    expected = b''.join(y for _, y in cases)
    result = subprocess.run([H, 'run', 'driver.hb', '-', '--allow', 'functions', '--allow', 'time', '--allow', 'log'],
                            cwd=folder, input=data, capture_output=True)
    if result.returncode:
        sys.exit(result.stderr.decode(errors='replace'))
    if result.stdout != expected:
        if len(cases) > 1:
            for i, case in enumerate(cases):
                check(folder, f'{label} #{i}', [case])
        sys.exit(f'{label}: got {result.stdout[:96].hex()}, expected {expected[:96].hex()}')
    print(f'{label}: {len(cases)} passed')


def control_cases():
    get = bytes.fromhex('a1 80 0000 0200 1c00')
    fmt = bytes.fromhex('21 84 0000 0200 0000')
    crc = bytes.fromhex('21 8a 0000 0200 0000')
    frame = bytes.fromhex('21 88 0000 0200 0200 ea05')
    size = bytes.fromhex('21 86 0000 0200 0400 00080000')
    alt = bytes.fromhex('01 0b 0100 0500 0000')
    filt = bytes.fromhex('21 43 0e00 0200 0000')
    prefix = bytes([3, 5, 131, 3])
    yes = b'Y' + bytes.fromhex('026432109abc')
    cases = []
    for caps in (0, 1, 8, 9, 16, 17, 24, 25):
        for formats in (1, 3):
            requests = ([get] + [fmt] * (formats == 3) + [crc] * bool(caps & 16)
                        + [frame] * bool(caps & 8) + [size, alt] + [filt] * (caps & 1))
            body = params(formats) + config(caps)
            cases.append((packet(b'c', b'\0' + body), prefix + b''.join(requests) + yes))
            for i, request in enumerate(requests):
                fault = request[1:2]
                cases.append((packet(b'c', fault + body), prefix + b''.join(requests[:i + 1]) + b'N'))
    for p in (params(2), params(rx=1024), params(tx=1024), params(align=3),
              params(divisor=0), params(remainder=4), params(align=1024)):
        cases.append((packet(b'c', b'\0' + p + config()), prefix + get + b'N'))
    for c in (config(proto=0), config(slave=3), config(slave=2),
              config().replace(b'\x06\x24\x1a', b'\x06\x24\x1b'),
              config().replace(b'\x07\x05\x83', b'\x07\x05\x03')):
        cases.append((packet(b'c', b'\0' + params() + c), b'?'))
    return cases


def send_cases():
    cases = []
    for div, rem, align in [(4, 0, 4), (8, 2, 32), (64, 0, 64), (7, 5, 8)]:
        # Find the earliest permitted offsets by enumeration.
        t = next(x for x in range(12, 2048) if x % align == 0)
        f = next(x for x in range(t + 16, 2048) if (x + 14) % div == rem)
        for size in (64, 512, 1024):
            for length in (0, 13, 14, 60, 512 - f, 1024 - f, 1514, 1515):
                d = rng.randbytes(length)
                q = packet(b's', params(divisor=div, remainder=rem, align=align) + d, size)
                if not 14 <= length <= 1514:
                    cases.append((q, b'N'))
                    continue
                block = bytearray(f + length + int((f + length) % size == 0))
                struct.pack_into('<4s4H', block, 0, b'NCMH', 12, 65535, len(block), t)
                struct.pack_into('<4s6H', block, t, b'NCM0', 16, 0, f, length, 0, 0)
                block[f:f + length] = d
                cases.append((q, b'Y' + block))
    return cases


def receive_cases():
    # A table at the end with two independent Ethernet frames, then the
    # reverse layout and the 0 length short-transfer form.
    a, b = rng.randbytes(64), rng.randbytes(1400)
    header = struct.pack('<4s4H', b'NCMH', 12, 89, 1496, 1476)
    table = struct.pack('<4s8H', b'NCM0', 20, 0, 12, 64, 76, 1400, 0, 0)
    block = header + a + b + table
    good = struct.pack('<H', len(a)) + a + struct.pack('<H', len(b)) + b + b'\0\0'
    first = struct.pack('<4s4H', b'NCMH', 12, 9, 1496, 12)
    first += struct.pack('<4s8H', b'NCM0', 20, 0, 32, 64, 96, 1400, 0, 0) + a + b
    cases = [(packet(b'r', buf), good) for buf in (block, first, block[:8] + b'\0\0' + block[10:])]
    for offset, value in ((0, 0), (4, 8), (8, 1495), (10, 4), (10, 1477), (10, 65535),
                          (1476, 0), (1478, 0x314d), (1480, 16), (1480, 21), (1480, 24),
                          (1482, 1476), (1484, 9), (1486, 13), (1488, 75), (1488, 0),
                          (1490, 1401), (1490, 65535), (1492, 12), (1494, 1)):
        bad = bytearray(block)
        struct.pack_into('<H', bad, offset, value)
        cases.append((packet(b'r', bad), b'\0\0'))
    for n in (0, 1, 11, 12, 28, 1480, 1495):
        cases.append((packet(b'r', block[:n]), b'\0\0'))
    return cases


def bridge_cases():
    """Synthetic full-speed ESP32-S3-style NCM, including padded pointer tables.
    The firmware manages the radio. No wireless association is emulated here.
    See docs/connectivity.md for source revisions and the untested boundary.
    """
    cfg = bytes.fromhex("""
        08 0b 00 02 02 0d 00 00
        09 04 00 00 01 02 0d 00 04
        05 24 00 10 01
        05 24 06 00 01
        0d 24 0f 09 00 00 00 00 ea 05 00 00 00
        06 24 1a 00 01 21
        07 05 81 03 40 00 32
        09 04 01 00 00 0a 00 01 00
        09 04 01 01 02 0a 00 01 00
        07 05 82 02 40 00 00
        07 05 02 02 40 00 00
    """)
    cfg = struct.pack('<BBH5B', 9, 2, len(cfg) + 9, 2, 1, 0, 0xa0, 50) + cfg
    params = struct.pack('<HHIHHHHIHHHH', 28, 1, 3200, 4, 0, 4, 0, 3200, 4, 0, 4, 6)
    expected = bytes.fromhex("""
        03 01 82 02
        a1 80 0000 0000 1c00
        21 86 0000 0000 0400 00080000
        01 0b 0100 0100 0000
        21 43 0e00 0000 0000
        59 026432109abc
    """)
    cases = [(packet(b'c', b'\0' + params + cfg, 64), expected)]
    for sizes in [[64], [1514], [512, 100], [64] * 8, [1514] + [64] * 7]:
        block = bytearray(56)
        struct.pack_into('<4s2H', block, 12, b'NCM0', 44, 0)
        expected = b''
        for i, n in enumerate(sizes):
            frame = bytes([i + 1]) * n
            struct.pack_into('<HH', block, 20 + 4 * i, len(block), n)
            block += frame + bytes(-n % 4)
            expected += struct.pack('<H', n) + frame
        struct.pack_into('<4s4H', block, 0, b'NCMH', 12, 42, len(block), 12)
        cases.append((packet(b'r', block, 64), expected + bytes(2)))
    for n in [14, 34, 64, 1514]:
        frame = bytes([11]) * n
        size = 30 + n + int((30 + n) % 64 == 0)
        block = bytearray(size)
        struct.pack_into('<4s4H4s6H', block, 0, b'NCMH', 12, 65535, size, 12, b'NCM0', 16, 0, 30, n, 0, 0)
        block[30:30 + n] = frame
        cases.append((packet(b's', params + frame, 64), b'Y' + block))
    return cases


if __name__ == '__main__':
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        compile_driver(folder)
        check(folder, 'NCM detection and setup', control_cases())
        check(folder, 'NCM outgoing blocks', send_cases())
        check(folder, 'NCM incoming blocks', receive_cases())
        check(folder, 'Full-speed USB bridge model', bridge_cases())
