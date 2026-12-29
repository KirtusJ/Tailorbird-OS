#!/usr/bin/env python3
"""Run the actual card selector and USB request gate against simulated hardware.
python3 tests/net_card.py [HUMBOLDT]. No VM, radio, or host interfaces required.
"""
from itertools import product
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1]
H = Path(sys.argv[1] if len(sys.argv) > 1 else os.environ.get(
    'HUMBOLDT', ROOT.parent / 'humboldt/humboldt')).resolve()
WIRE = bytes.fromhex('525400123456')
PHONE = bytes.fromhex('025400654321')
ATTACH = PHONE + struct.pack('<Q', 17)
OTHER = struct.pack('<HHI', 0x8086, 0x06f0, 0x0280)
VIRTIO = struct.pack('<HHI', 0x1af4, 0x1041, 0x0200)
INTEL = struct.pack('<HHI', 0x8086, 0x100e, 0x0200)
UNKNOWN = struct.pack('<HHI', 0xabcd, 1, 0x0200)


def replace_fn(text, name, body):
    """Substitute only the hardware and IPC boundaries in the temporary copy."""
    pat = rf'^(fn {name}\([^)]*\) \{{).*?\}}(?=\n(?:fn |#|const |data |\n|\Z)|\Z)'
    new, count = re.subn(pat, lambda m: m[1] + ' ' + body + ' }', text, flags=re.M | re.S)
    if count != 1:
        raise RuntimeError('Missing or duplicated ' + name)
    return new


def build(folder):
    for src in (ROOT / 'lib').glob('*.txt'):
        shutil.copy(src, folder)
    os_lib = folder / 'os.txt'
    s = replace_fn(os_lib.read_text(), 'wait', 'return read("request")')
    s = replace_fn(s, 'reply', '''
        if kind(v) == 2 { put(v) } else if kind(v) == 1 { put(decimal(v)) } else { put("-") }
        return 0''')
    s = replace_fn(s, 'ask', '''
        if to == CARD | 3 << 8 { put("F") return read("frames") }
        if to == 7 | 7 << 8 { return len(read("usb-info")) }
        if to == 7 | 4 << 8 {
            if a == 0 { put("X") } else { put("?") }
            return read("usb-info")
        }
        if to == 7 | 6 << 8 { put("D", decimal(b), ".") return "" }
        stop("unexpected device call")''')
    os_lib.write_text(s)
    devices = folder / 'devices.txt'
    s = replace_fn(devices.read_text(), 'pci_next', 'if d * 8 < len(read("pci")) { return d } return -1')
    s = replace_fn(s, 'pci_after', 'return pci_next(d + 1)')
    s = replace_fn(s, 'pci', 'return get4(read("pci"), d * 8)')
    s = replace_fn(s, 'pci_class', 'return get4(read("pci"), d * 8 + 4) << 8')
    devices.write_text(s)
    s = (ROOT / 'programs/card.txt').read_text()
    s = s.replace('host(5, 13)', r'"card\0netline\0net\0\0"')
    s = replace_fn(s, 'virtio', '''
        s[S_KIND] = 1 s[S_MAC] = read("mac") s[S_RX] = bytes(16384)
        if read("carrier")[0] != 2 { s[S_LINE] = bytes(7) s[S_LINE][6] = read("carrier")[0] }''')
    s = replace_fn(s, 'intel', '''
        s[S_KIND] = 2 s[S_MAC] = read("mac") s[S_RX] = bytes(4096)
        s[S_REGS] = bytes(12) set4(s[S_REGS], 8, 128 | read("carrier")[0] << 1)''')
    s = s.replace('    serve(CARD)\n    loop { turn(s) }', '''
    test = read("carrier")[1]
    if test == 3 or test == 4 {
        # A completed descriptor on the old virtio path, or a stream of
        # empty completions. Bound the drain even when no bytes came back.
        s[S_BUF] = bytes(2048) s[S_NOTE] = one(bytes(2)) s[S_BASE] = 4096
        set2(s[S_RX], 8194, 1)
        set4(s[S_RX], 8200, 26)
        if test == 4 { set2(s[S_RX], 8194, 300) all_that_came(s) } else { turn(s) }
        put(decimal(s[S_GOT]))
        return 0
    }
    turn(s)
    if test == 1 {
        turn(s)
        s[S_LINE][6] = 1
        turn(s)
        s[S_LINE][6] = 0
        turn(s)
    }
    if test == 2 {
        # Same hardware and MAC. The previous notification was sent to a
        # service instance which has just exited.
        s[S_WHO] = 78 s[S_TOLD] = 1
        turn(s)
        put(decimal(s[S_TOLD]))
    }
    return 0''')
    (folder / 'card-test.txt').write_text(s)
    s = (ROOT / 'programs/usb.txt').read_text()
    s = replace_fn(s, 'events', 'return 0')
    s = replace_fn(s, 'net_send', 'put("TX") return 1')
    s = replace_fn(s, 'main', '''
        m = read("request")
        u = list(32)
        u[U_MAC] = read("usb-info")
        u[U_QUEUE] = "RX"
        u[U_QUEUED] = 2
        return net_answer(u, m, what(m))''')
    (folder / 'usb-test.txt').write_text(s)
    s = (ROOT / 'programs/net.txt').read_text()
    s = replace_fn(s, 'main', '''
        s = list(47)
        s[N_MODE] = read("request")[0] s[N_UP] = read("request")[1]
        s[N_IN] = 0 s[N_T] = bytes(64 * REC)
        packets(s)
        put(decimal(s[N_IN]))
        return 0''')
    (folder / 'batch-test.txt').write_text(s)
    for which in ('card', 'usb', 'batch'):
        subprocess.run([H, 'make', which + '-test.txt', '--output', which + '.hb'],
                       cwd=folder, stdout=subprocess.DEVNULL, check=True)


def message(op, mode=0, part=3, stall=0, generation=17):
    m = bytearray(96)
    struct.pack_into('<QQqq', m, 0, 77, op, mode, generation)
    m[40] = m[41] = 1
    struct.pack_into('<Q', m, 64, stall)
    struct.pack_into('<Q', m, 88, part)
    if op == 5:
        m[40] = 2
        struct.pack_into('<Q', m, 16, 96 | 14 << 32)
        m.extend(bytes(14))
    return m


def run(folder, which, request, usb, want):
    (folder / 'request').write_bytes(request)
    (folder / 'usb-info').write_bytes(usb)
    p = subprocess.run([H, 'run', which + '.hb', '--read', '.', '--allow', 'functions',
                        '--allow', 'log', '--allow', 'time', '--allow', 'random'],
                       cwd=folder, capture_output=True, timeout=10)
    if p.returncode or p.stdout != want:
        raise AssertionError((which, request.hex(), usb.hex(), p.returncode, p.stderr,
                              p.stdout, want, (folder / 'pci').read_bytes()))


def snapshot(state=0, mac=bytes(6), speed=0, other=OTHER, generation=0):
    return struct.pack('<BI', state, speed) + other + mac + struct.pack('<Q', generation)


def main():
    with TemporaryDirectory() as temp:
        folder = Path(temp)
        build(folder)
        (folder / 'mac').write_bytes(WIRE)
        pci, carrier = folder / 'pci', folder / 'carrier'
        via_usb = b'?D17.' + snapshot(3, PHONE, generation=17)
        count = 0
        # Both controller orders. A PCI class 0280 controller remains visible
        # even when another card is active. A USB-only request never uses PCI.
        for (device, link), mode, phone, before in product(
                [(b'', 0), (VIRTIO, 0), (VIRTIO, 1), (VIRTIO, 2), (INTEL, 0), (INTEL, 1)],
                range(4), [False, True], [False, True]):
            pci.write_bytes(UNKNOWN + (OTHER + device if before else device + OTHER))
            carrier.write_bytes(bytes([link, 0]))
            have_wire = bool(device) and mode in (0, 1)
            if have_wire and link:
                want = snapshot(link, WIRE, 1000 if device == INTEL else 0)
            elif mode in (0, 2) and phone:
                want = via_usb
            else:
                want = (b'?' if mode in (0, 2) else b'') + snapshot(mac=WIRE if have_wire else bytes(6))
            run(folder, 'card', message(4, mode), ATTACH if phone else b'', want)
            count += 1
        print('good', count, 'mode, adapter, link and inventory permutations')
        for device, driver, link, usb_type in product([VIRTIO, INTEL], [1, 2], [0, 1], range(4)):
            if driver != (1 if device == VIRTIO else 2):
                continue
            pci.write_bytes(device)
            carrier.write_bytes(bytes([link, 0]))
            # No D (drain), ? (subscribe) or X (unsubscribe) may accompany this reply.
            run(folder, 'card', message(5), bytes(usb_type),
                str(driver | link << 8 | usb_type << 16).encode())
        print('good 16 passive inventory reads')
        pci.write_bytes(VIRTIO + OTHER)
        carrier.write_bytes(bytes([0, 1]))
        run(folder, 'card', message(4), ATTACH, via_usb + b'?' + snapshot(3, PHONE, generation=17)
            + b'X' + snapshot(1, WIRE) + via_usb)
        print('good USB activation, stable queue, carrier restore and fallback')
        carrier.write_bytes(bytes([0, 2]))
        run(folder, 'card', message(4), ATTACH, via_usb + b'X' + via_usb + b'0')
        carrier.write_bytes(bytes([1, 3]))
        run(folder, 'card', message(4), ATTACH, snapshot(1, WIRE) + b'1')
        carrier.write_bytes(bytes([1, 4]))
        run(folder, 'card', message(4), ATTACH, b'256')
        print('good notification reset, old PCI queue drained and completion limit')
        carrier.write_bytes(bytes([0, 0]))
        for info in (bytes(14), bytes(6) + ATTACH[6:], b'\xff' + ATTACH[1:], PHONE + bytes(8),
                     ATTACH[:13], ATTACH + b'x'):
            run(folder, 'card', message(4), info, b'?' + snapshot(mac=WIRE))
        for request in (message(4, -1), message(4, 4), message(4, part=2), message(4, stall=1),
                        message(2), message(3)):
            run(folder, 'card', request, ATTACH, b'-')
        print('good malformed USB reports, mode bounds, wrong caller, stall, unselected TX and RX')
        for op, want in [(5, b'TX1'), (6, b'RX')]:
            run(folder, 'usb', message(op), ATTACH, want)
            run(folder, 'usb', message(op, generation=16), ATTACH, b'-')
        print('good both directions tied to the attachment even with identical MAC')
        for frame in (b'\x0e', b'\x0e\0' + bytes(13), b'\r\0' + bytes(13),
                      struct.pack('<H', 1601) + bytes(1601)):
            (folder / 'frames').write_bytes(frame)
            run(folder, 'batch', bytes([0, 1]), b'', b'F0')
        (folder / 'frames').write_bytes(b'\x0e\0' + bytes(14))
        run(folder, 'batch', bytes([0, 1]), b'', b'FFFFFFFF112')
        run(folder, 'batch', bytes([3, 1]), b'', b'0')
        run(folder, 'batch', bytes([0, 0]), b'', b'0')
        print('good malformed boundaries, busy receiver yields, offline and down skip input')


if __name__ == '__main__':
    main()
