"""Check the scope of the connectivity label inside the real network service.

python3 tests/net_reachability.py [HUMBOLDT]. No VM, real packets or sockets.
"""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory


ROOT = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else Path(__file__).resolve().parents[1]
spec = spec_from_file_location("network_fixture", ROOT / "tests/net_transition.py")
fixture = module_from_spec(spec)
spec.loader.exec_module(fixture)
fixture.FIXTURE = fixture.FIXTURE.split('    if event == "expire"')[0] + r'''
    s[N_OUTSIDE] = 0
    if event == "no-router" { s[N_WAY] = 0 }
    if event == "stale-router" { s[N_HEARD] = 30 * SECOND }
    if event == "no-dns" { s[N_NAMES] = 0 }
    if event == "off" { s[N_MODE] = NET_OFF }
    if event == "hint" { s[N_SIGN] = "1" }
    if event == "local" { outside_heard(s, 0xc0a80112) }
    if event == "other-private" { outside_heard(s, 0x0a000001) }
    if len(packet_) > 0 {
        probe_in(s, packet_)
        if event == "twice" {
            s[N_PROBEID] = 42
            probe_in(s, packet_)
        }
    }
    s[N_STAND] = state_now(s, now())
    a = state_bytes(s)
    put(decimal(a[34]), " ", decimal(a[35]), " ", standing_word(a), ". ", standing_why(a))
    return 0
}
fn response_(token, value) { return 0 }
'''


def reply(rcode, ip=None):
    query = b'\x0cabcdefghijkl\x07example\x03com\0\0\1\0\1'
    wire = struct.pack('!6H', 42, 0x8180 | rcode, 1, int(ip is not None), 0, 0) + query
    if ip is not None:
        wire += struct.pack('!HHHIHI', 0xc00c, 1, 1, 60, 4, ip)
    return wire


def main():
    cases = [
        ('waiting', b'', '4 0 Connecting'),
        ('local', b'', '4 0 Connecting'),
        ('other-private', b'', '1 0 Connected'),
        ('local-dns', reply(3), '1 0 Connected'),
        ('no-records', reply(0), '1 0 Connected'),
        ('hint', reply(3), '1 0 Connected'),
        ('portal', reply(0, 0xc0a80101), '2 10 No internet'),
        ('no-router', reply(3), '2 6 No internet'),
        ('stale-router', reply(3), '3 5 Not connected'),
        ('no-dns', b'', '2 7 No internet'),
        ('off', reply(3), '3 12 Not connected'),
        ('twice', reply(2), '2 9 No internet. The router answers. The DNS check failed.'),
        ('twice', reply(5), '2 9 No internet. The router answers. The DNS check failed.'),
    ]
    with TemporaryDirectory() as tmp:
        d = Path(tmp)
        fixture.build(d)
        (d / 'before').write_bytes(fixture.card(1))
        (d / 'request').write_bytes(b'')
        for event, packet, expected in cases:
            (d / 'packet').write_bytes(packet)
            cmd = [fixture.H, 'run', 'fixture.hb', '=' + event, 'packet', 'request',
                   '--allow', 'log', '--allow', 'functions', '--allow', 'time',
                   '--allow', 'random', '--read', '.']
            actual = subprocess.check_output(cmd, cwd=d, text=True, timeout=10)
            print(event, actual)
            if not actual.startswith(expected):
                raise SystemExit(f'{event} expected {expected!r}, saw {actual!r}')
    print(f'{len(cases)} synthetic reachability cases passed.')


if __name__ == '__main__':
    main()
