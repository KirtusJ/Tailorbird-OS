#!/usr/bin/env python3
"""Hold one SPACE request in the file service while the network changes.

Run python3 tests/net_status_wait.py in a built tree. Requires QEMU, OVMF,
Humboldt and the kernel and hall artifacts. No changes to production rights.
"""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile

from net_failover import Guest

ROOT = Path(__file__).resolve().parents[1]
H = Path(os.environ.get("HUMBOLDT", ROOT.parent / "humboldt/humboldt")).resolve()


def replace_once(s, key, value):
    if s.count(key) != 1:
        raise ValueError('status test needs an updated fixture for ' + key)
    return s.replace(key, value)


def instrument():
    name = 'storestatus' if Path('programs/storestatus.txt').exists() else 'status'
    reader = Path(f'programs/{name}.txt').read_text()
    files = Path('programs/files.txt').read_text()
    desk = Path('programs/desk.txt').read_text()

    # Tag only the reader's queries using the unused first argument. Allow
    # initial DHCP and the firewall settings read to finish before stalling.
    start = reader.index('{', reader.index('fn main(')) + 1
    reader = reader[:start] + '\n    probes_ = 0' + reader[start:]
    reader = replace_once(reader, 'f = ask(FILES | SPACE << 8, nil, nil, nil)',
                          'probes_ += 1 f = ask(FILES | SPACE << 8, probes_, nil, nil)')
    files = replace_once(files, 'if w == 8 {', r'''if w == 8 {
        if int(m, 0) == 7 { log("TEST storage waiting\n") sleep(9 * SECOND) }''')
    files = replace_once(files, '\n        return reply(m, o)\n',
                         r'''
        if int(m, 0) == 7 { log("TEST storage released\n") }
        return reply(m, o)
''')

    # A watchdog timeout calls network_is(s, nil). Only count a real state
    # record, and require the BY_LINE reason on physical disconnection.
    desk = replace_once(desk, 'fn network_is(s, a) {', r'''fn network_is(s, a) {
    if kind(a) == 2 and len(a) >= 77 {
        if a[34] == NOT_CONNECTED and a[35] == BY_LINE { log("TEST cable down\n") }
        if a[34] == NO_INTERNET and a[60] == 1 { log("TEST wired LAN\n") }
    }''')
    # Observe a valid state after the desk has checked the sender and updated
    # its bar. The old single-reader handler updates storage before network_is.
    accepted = r''' if kind(b) == 1 and b >= 0 and (b <= 4 or b == 6) and b == s[D_LASTS] {
            log("TEST storage reply\n")
        } '''
    if 'const D_STORAGE =' in desk:
        hook = '\n            storage_is(s, b)'
        desk = replace_once(desk, hook, hook + accepted)
    else:
        hook = 'network_is(s, copied(a))'
        desk = replace_once(desk, hook, accepted + hook)
    return [(name, reader), ('files', files), ('desk', desk)]


def check(guest):
    guest.wait('ready after', 120)
    guest.wait('TEST wired LAN', 18)
    guest.wait('TEST storage waiting', 20)
    guest.cable(False)
    guest.wait('TEST cable down', 4)
    guest.cable(True)
    guest.wait('TEST wired LAN', 8)
    # Compare log order, not host polling time at the end of the cycle.
    if 'TEST storage released' in guest.log()[:guest.cursor]:
        raise AssertionError('the cable cycle did not fit within the blocked SPACE request')
    guest.wait('TEST storage released', 14)
    guest.wait('TEST storage reply', 5)
    guest.wait('TEST wired LAN', 3)
    log = guest.log()
    if ' stopped:' in log:
        raise AssertionError(log[-1400:])
    print('good  real cable reports during blocked SPACE and fresh storage and LAN reports afterwards')


def restart_fixture():
    # Ask the ordinary supervisor to restart a disposable desk three times.
    # Count all live helpers, including any detached from earlier desks.
    desk = Path('programs/desk.txt').read_text()
    desk = replace_once(desk, 'loop { turn(s) }', r"""
    settle_ = now() + 4 * SECOND
    while now() < settle_ { turn(s) }
    all_ = listing()
    net_ = 0
    stores_ = 0
    live_ = 0
    for i in 1 .. 128 {
        r_ = row_in(all_, i)
        if is_there(r_) {
            live_ += 1
            if called(r_) == "status" { net_ += 1 }
            if called(r_) == "storestatus" { stores_ += 1 }
        }
    }
    log(join("TEST readers ", decimal(net_), " ", decimal(stores_), " live ", decimal(live_), "\n"))
    if kind(s[D_NET]) == 2 and len(s[D_NET]) >= 77 and s[D_LASTS] != 5 { log("TEST both reporting\n") }
    loop { turn(s) }
""")
    supervisor = Path('programs/start.txt').read_text()
    supervisor = replace_once(supervisor, 'fn turn(l) {', r"""fn turn(l) {
    d_ = l[11]
    if d_[TIMES_] <= 3 and now() - d_[SINCE_] > 7 * SECOND {
        host(5, 8, d_[NUMBER_])
    }""")
    return [('desk', desk), ('start', supervisor)]


def check_restarts(guest):
    for i in range(4):
        if i:
            guest.wait('desk is started again', 12)
        guest.wait('ready after', 120 if not i else 15)
        guest.wait('TEST readers 1 1 live ', 12)
        guest.wait('TEST both reporting', 3)
    if 'status stopped:' in guest.log():
        raise AssertionError(guest.log()[-1400:])
    print('good  one network and one storage reader after each of three desktop restarts')


def run(restarts=False):
    os.chdir(ROOT)
    Path('tests/tmp').mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir='tests/tmp') as d, tempfile.TemporaryDirectory() as t:
        folder, tmp = Path(d).resolve().relative_to(ROOT), Path(t)
        spec = Path('system.txt').read_text()
        for name, source in (restart_fixture() if restarts else instrument()):
            path = folder / (name + '.txt')
            path.write_text(source)
            spec = replace_once(spec, 'program ' + name + ' programs/' + name + '.txt',
                                'program ' + name + ' ' + str(path))
        (folder / 'test.list').write_text(spec)
        image = tmp / 'test.iso'
        p = subprocess.run([H, 'run', 'build.txt', folder / 'test.list', '--read', '.', '--allow',
                            'programs', '--allow', 'log', '--memory', '1800000000', '--steps',
                            '1000000000000', '--output', image], capture_output=True, text=True)
        if p.returncode:
            raise RuntimeError(f'build returned {p.returncode}\n' + (p.stdout + p.stderr)[-1200:])
        guest = Guest(tmp, image, 'virtio-net-pci')
        try:
            if restarts:
                check_restarts(guest)
            else:
                check(guest)
        finally:
            guest.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--restarts', action='store_true', help='check that desktop restarts do not leak readers')
    run(parser.parse_args().restarts)
