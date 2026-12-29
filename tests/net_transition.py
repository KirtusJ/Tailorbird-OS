#!/usr/bin/env python3
"""Run the network service's actual link and lease transitions without a VM.

python3 tests/net_transition.py [HUMBOLDT]
The fixture substitutes the card, clock, transaction ID source and IPC replies. tests/net_state.py and
tests/usb_net.py exercise the separate VM/device boundary.
"""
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
MAC = b'BCDEFG'
IP, ROUTER, DNS = 0xc0a80188, 0xc0a80101, 0xc0a801fe
NEW_ROUTER, NEW_DNS = 0xc0a80102, 0xc0a801fd


def dhcp(kind=5, router=ROUTER, dns=DNS, lease=3600, portal=None):
    """Server reply for the same client and address, including during renewal."""
    data = bytearray(240)
    struct.pack_into('>BBBBI', data, 0, 2, 1, 6, 0, 12345)
    if kind == 5:
        struct.pack_into('>I', data, 16, IP)
    data[28:34] = MAC
    data[236:] = b'\x63\x82\x53\x63'
    data += bytes([53, 1, kind])
    for option, value in [(54, ROUTER), (51, lease), (1, 0xffffff00), (3, router), (6, dns)]:
        data += struct.pack('>BBI', option, 4, value)
    if portal:
        data += bytes([114, len(portal)]) + portal
    return data + b'\xff'


# Preserve the production initialization before serve(NET). Then seed two active
# callers, one stream, a listening socket, queued traffic and cached answers.
FIXTURE = r'''
    s[N_MAC] = "BCDEFG"
    s[N_IP] = 0xc0a80188
    s[N_MASK] = 0xffffff00
    s[N_WAY] = 0xc0a80101
    s[N_NAMES] = 0xc0a801fe
    s[N_SERVER] = s[N_WAY]
    s[N_LEASE] = s[N_IP]
    s[N_DHCPID] = 12345
    s[N_DHCP] = 2
    s[N_REQUESTED] = 61 * SECOND
    s[N_REBIND] = 150 * SECOND
    s[N_DHCPTIME] = 90 * SECOND
    s[N_END] = 180 * SECOND
    s[N_IN] = 22
    s[N_OUT] = 33
    s[N_UP] = SECOND
    s[N_LINE] = copied(read("before"))
    s[N_FIRST] = SECOND
    s[N_HEARD] = 60 * SECOND
    s[N_OUTSIDE] = 60 * SECOND
    s[N_HIM] = "UVWXYZ"
    s[N_STAND] = CONNECTED
    s[N_PROBEID] = 42
    s[N_PROBE] = 60 * SECOND
    set8(s[N_HELD], 0, s[N_WAY])
    set8(s[N_ARP], 0, s[N_WAY])
    set8(s[N_KNOWN], 0, 1)
    set8(s[N_ASKS], 0, 11)
    set8(s[N_ASKS], 8, 120 * SECOND)
    set8(s[N_ASKS], 16, 120 * SECOND)
    set8(s[N_PINGS], 0, 12)
    set8(s[N_PINGS], 8, 120 * SECOND)
    set8(s[N_T], 0, OPEN_)
    set8(s[N_T], C_OWNER, 20)
    set8(s[N_T], REC, LISTENS)
    set8(s[N_T], REC + C_OWNER, 21)
    if event == "expire" or event == "down-expire" { s[N_END] = 61 * SECOND }
    if event == "renew-timer" { s[N_DHCPTIME] = 61 * SECOND }
    if event == "down" or event == "down-expire" or event == "nak" { s[N_SIGN] = "https://old.example/" }
    if event == "unrestricted" { s[N_SIGN] = "1" }
    if len(packet_) > 0 { dhcp_in(s, packet_) }
    if event == "late-nak" or event == "late-ack" {
        dhcp_in(s, read("late"))
        put("transaction ", decimal(s[N_DHCPID]), "\n")
    }
    if len(request_) > 0 {
        answer(s, request_, 11)
        put("mode ", decimal(s[N_MODE]), "\n")
    }
    if event == "down-expire" or event == "renew-timer" { timers(s, 61 * SECOND) } else { standing(s, 61 * SECOND) }
    if event == "renew-timer" { put("transaction ", decimal(s[N_DHCPID]), "\n") }
    a = state_bytes(s)
    if len(a) > 77 { put("marker ", a[77 : len(a)], "\n") }
    put("state ", decimal(a[34]), " ", decimal(a[35]), " ", decimal(a[60]), "\n")
    put("lease ", decimal(get4b(a, 6)), " ", decimal(get4b(a, 10)), " ", decimal(get4b(a, 14)), " ", decimal(len(a) - 77), "\n")
    put("path ", decimal(get8(s[N_HELD], 0)), " ", decimal(get8(s[N_ARP], 0)), " ", decimal(get8(s[N_KNOWN], 0)), " ", decimal(s[N_PROBEID]), "\n")
    put("wait ", decimal(get8(s[N_ASKS], 0)), " ", decimal(get8(s[N_PINGS], 0)), "\n")
    put("stream ", decimal(get8(s[N_T], 0) == OPEN_), " ", decimal(get8(s[N_T], REC)), "\n")
    put("totals ", decimal(get8(a, 18)), " ", decimal(get8(a, 26)), "\n")
    put("up ", decimal(s[N_UP] != 0), "\n")
    if event == "short" or event == "zero" { put("remaining ", decimal(get4(a, 73)), "\n") }
    return 0
}
fn response_(token, value) { put("reply ", decimal(token), " ", decimal(kind(value)), "\n") return 0 }
'''

CARD = '''
    if to == CARD | 4 << 8 { put("route ", decimal(a), "\\n") return read("after") }
    if to == CARD | 2 << 8 {
        if len(a) == 42 and get2b(a, 12) == 0x0806 and get2b(a, 20) == 1 {
            put("arp ", decimal(get4b(a, 38)), "\\n")
        } else if len(a) == 342 and get2b(a, 36) == 67 {
            put("dhcp ", decimal(get4b(a, 46)), " ", decimal(a[284]), "\\n")
        } else { put("sent ", decimal(len(a)), "\\n") }
        return 1
    }
    return nil
'''


def build(folder):
    for f in (ROOT / 'lib').glob('*.txt'):
        shutil.copy(f, folder)
    os_lib = folder / 'os.txt'
    text = os_lib.read_text().replace('return host(0, 1)', 'return 61 * SECOND')
    text = text.replace('return host(5, 1 | to << 8, a, b, c)', CARD)
    text = text.replace('return host(5, 3, get8(m, 0), v)',
                        'if kind(v) == 1 { put("chosen ", decimal(v), "\\n") } '
                        'else { put("chosen nil\\n") } return 0')
    os_lib.write_text(text)
    text = (ROOT / 'programs/net.txt').read_text()
    start = text.rindex('\n', 0, text.index('serve(NET)')) + 1
    text = text[:start] + FIXTURE + text[text.index('\n}', start) + 2:]
    text = text.replace('fn main()', 'fn main(event, packet_, request_)', 1)
    text = text.replace('host(5, 13)', '""').replace('host(5, 26, CARD)', '1')
    text = text.replace('random(4)', r'"\x04\x03\x02\x01"')
    text = re.sub(r'host\(5, 3,\s*', 'response_(', text)
    (folder / 'fixture.txt').write_text(text)
    subprocess.run([H, 'make', 'fixture.txt', '--output', 'fixture.hb'],
                   check=True, cwd=folder, stdout=subprocess.DEVNULL)


def mode(value, manages=True, stall=0):
    m = bytearray(96)
    struct.pack_into('<Q', m, 8, 11)
    if value is not None:
        m[40] = 1
        struct.pack_into('<q', m, 16, value)
    struct.pack_into('<QQ', m, 56, 1 << 29 if manages else 0, stall)
    return m


def card(carrier, mac=MAC, attachment=0):
    return bytes([carrier]) + bytes(12) + mac + struct.pack('<Q', attachment)


def check(folder, event, line, expected, message=b'', before=1, same=False, request=b'', wire=None):
    for filename, carrier, sequence in [('before', before, 1), ('after', line, 2)]:
        attachment = sequence if carrier == 3 and not same else int(carrier == 3)
        mac = bytes(6) if filename == 'after' and request and not carrier else MAC
        snapshot = card(carrier, mac, attachment)
        if filename == 'after':
            if event == 'no-card-response':
                (folder / filename).unlink(missing_ok=True)
                continue
            if wire is not None:
                snapshot = wire
        (folder / filename).write_bytes(snapshot)
    (folder / 'late').write_bytes(dhcp(6) if event == 'late-nak' else dhcp())
    (folder / 'reply').write_bytes(message)
    (folder / 'request').write_bytes(request)
    run = subprocess.run([H, 'run', 'fixture.hb', '=' + event, 'reply', 'request',
                          '--allow', 'log', '--allow', 'functions', '--allow', 'time',
                          '--allow', 'random', '--read', '.'], cwd=folder, capture_output=True,
                         text=True, timeout=10)
    if run.returncode:
        raise RuntimeError(event + ' ' + run.stderr)
    if 'portal.example' in run.stdout + run.stderr or 'private-session' in run.stdout + run.stderr:
        raise AssertionError('DHCP option 114 URI exposed in public state or service log')
    got = sorted(run.stdout.splitlines())
    # A new route needs exactly one ARP request. Other changes cannot send
    # traffic on the old path. Byte counts survive a transition.
    selected = next((s for s in expected if s.startswith('mode ')), 'mode 0')
    want = [f'up {int(line > 0)}', 'route ' + selected.split()[1], *expected]
    if event == 'renew-timer':
        want += ['totals 22 375', 'dhcp 16909060 3', 'transaction 16909060']
    elif event == 'new-route':
        want += ['totals 22 75', f'arp {NEW_ROUTER}']
    else:
        want += ['totals 22 33']
    if same:
        want += [f'path {ROUTER} {ROUTER} 1 42', 'wait 11 12', 'stream 1 4']
    else:
        want += ['path 0 0 0 0', 'wait 0 0', 'stream 0 4', 'reply 11 0', 'reply 12 0']
    if got == sorted(want):
        print('good', event)
        return 0
    print('WRONG', event, 'got', got, 'expected', sorted(want))
    return 1


def main():
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        build(folder)
        down = ['state 3 3 0', 'lease 0 0 0 0']
        waiting = ['state 4 0 1', 'lease 0 0 0 0']
        good = ['state 1 0 1', f'lease {IP} {ROUTER} {DNS} 0']
        bad = check(folder, 'stable', 1, good, same=True)
        bad += check(folder, 'renew', 1, good, dhcp(5, ROUTER, DNS), same=True)
        bad += check(folder, 'short', 1, good + ['remaining 15'], dhcp(lease=15), same=True)
        bad += check(folder, 'zero', 1, good + ['remaining 119'], dhcp(lease=0), same=True)
        # RFC 8910 advertises an API, not a login page or proof of captivity.
        # A device-specific URI must never be copied to a public state record.
        bad += check(folder, 'portal', 1, [good[0], f'lease {IP} {ROUTER} {DNS} 1', 'marker 1'],
                     dhcp(portal=b'https://portal.example/private-session'), same=True)
        bad += check(folder, 'insecure-uri', 1, good,
                     dhcp(portal=b'http://portal.example/private-session'), same=True)
        bad += check(folder, 'unrestricted', 1, good,
                     dhcp(portal=b'urn:ietf:params:capport:unrestricted'), same=True)
        bad += check(folder, 'renew-timer', 1, good, same=True)
        bad += check(folder, 'late-nak', 1, good + ['transaction -1'], dhcp(), same=True)
        bad += check(folder, 'late-ack', 1, waiting + ['transaction -1'], dhcp(6))
        bad += check(folder, 'down', 0, down)
        for event, wire in [('no-card-response', None), ('short-card-response', card(1)[:13]),
                            ('bad-carrier', card(255)), ('zero-mac', card(1, bytes(6))),
                            ('usb-without-id', card(3)), ('pci-with-usb-id', card(1, attachment=4))]:
            bad += check(folder, event, 0, ['state 3 1 0', 'lease 0 0 0 0'], wire=wire)
        bad += check(folder, 'down-expire', 0, down)
        bad += check(folder, 'expire', 1, waiting)
        bad += check(folder, 'nak', 1, waiting, dhcp(6, ROUTER, DNS))
        bad += check(folder, 'usb-stable', 3, ['state 1 0 3', good[1]], before=3, same=True)
        bad += check(folder, 'usb-replug', 3, ['state 4 0 3', 'lease 0 0 0 0'], before=3)
        bad += check(folder, 'new-route', 1,
                     ['state 4 0 1', f'lease {IP} {NEW_ROUTER} {NEW_DNS} 0'],
                     dhcp(5, NEW_ROUTER, NEW_DNS))
        for event, value, reason in [('off', 3, 12), ('no-usb', 2, 13), ('no-wired', 1, 14)]:
            stopped = [f'state 3 {reason} 0', 'lease 0 0 0 0', f'mode {value}', f'chosen {value}']
            bad += check(folder, event, 0, stopped, request=mode(value))
            wrong_path = card(3, attachment=2) if value == 1 else card(1)
            bad += check(folder, 'conflict-' + event, 0, stopped, request=mode(value), wire=wrong_path)
        for event, request, reply in [('query', mode(None, manages=False), '0'),
                                      ('no-right', mode(3, manages=False), 'nil'),
                                      ('stall', mode(3, stall=1), 'nil'),
                                      ('negative', mode(-1), 'nil'), ('unknown', mode(4), 'nil')]:
            bad += check(folder, event, 1, good + ['mode 0', 'chosen ' + reply],
                         request=request, same=True)
        print(bad, 'network transitions wrong')
        return bool(bad)


if __name__ == '__main__':
    sys.exit(main())
