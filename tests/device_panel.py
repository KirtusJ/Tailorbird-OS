#!/usr/bin/env python3
"""Files → Disks and USB. Run the production decision functions with a fake disk service.

python3 tests/device_panel.py ../humboldt/humboldt
The fixture logs each disk retirement request, including failed ones. Real USB needs a separate VM or hardware check.
"""
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def exercise(humboldt, name, main, overrides):
    source = (ROOT / 'programs' / (name + '.txt')).read_text()
    if name in ("fat", "folder"):
        source = source.replace("ask(", "fake(")
    for fn, body in dict(overrides, main=main).items():
        # A function ends at a closing brace on its own line, or before the next top-level item.
        source, matches = re.subn(r'^fn ' + fn + r'\(.*?\}(?=\n(?:[^ \t}]|$))',
                                  lambda _: body, source, count=1, flags=re.M | re.S)
        assert matches == 1, fn
    with tempfile.TemporaryDirectory() as d:
        test = Path(d) / 'fixture.txt'
        for path in (ROOT / 'lib').glob('*.txt'):
            shutil.copy(path, d)
        test.write_text(source)
        output = subprocess.run([humboldt, 'run', str(test), '--allow', 'functions', '--allow', 'random', '--allow', 'time', '--allow', 'log', '--read', d, '--write', d],
                                capture_output=True, text=True)
        if output.returncode:
            sys.exit(output.stderr + output.stdout)
        return output.stdout.splitlines()


# Three slots on two media. The boot volume, if present, is deliberately the last slot.
FAT = r'''
fn fake(to, a, b, c) {
    w = to >> 8
    if w == PLUG { if a == 9 { return 2 } return 4 }
    if w == MEDIA_STATE { if a == 6 { return 1 } if a == 8 { return 2 } return 0 }
    if w == ABOUT { return "12345678ACME|USB" }
    if w == FLUSH { put("unexpected flush ") return 1 }
    if w == RETIRE {
        put("retire ", decimal(a), " ")
        if a == 12 { return nil }
        if a == 13 { return 0 }
        return 1
    }
    return nil
}
fn fixture_volume(d, n) {
    v = list(21)
    v[V_DISK] = d
    v[V_NAME] = n
    v[V_START] = n == "BOOT"
    v[V_BITS] = 16
    v[V_EACH] = 1
    v[V_FREE] = 1
    v[V_MOST] = 4
    v[V_GUARD] = 0
    return v
}
fn report(s, d, r) {
    put(decimal(kind(r)), " ")
    for i in 0 .. len(s[D_VOLS]) { if kind(s[D_VOLS][i]) == 3 { put(decimal(i), ",") } }
    put(" out ", decimal(s[D_OUT][d]), "\n")
}
fn main() {
    for test in 0 .. 13 {
        d = 0
        own = 7
        second = "MUSIC"
        if test == 1 { own = 0 }
        if test == 2 { second = "BOOT" }
        if test == 3 { own = nil }
        if test == 4 { d = 12 }
        if test == 5 { d = 13 }
        if test == 6 { d = 9 }
        if test == 7 { d = 65000 }
        if test == 11 { d = 8 }
        id = d
        if test == 8 { id = 1 }
        if test == 9 { id = nil }
        if test == 10 { id = 65001 }
        s = list(4)
        s[D_VOLS] = list(16)
        s[D_SEEN] = 65001
        s[D_OUT] = bytes(65536)
        s[D_VOLS][8] = fixture_volume(1, "PHOTOS 2")
        if test == 11 { report(s, d, ejected(s, "ACME USB", id, own)) continue }
        s[D_VOLS][0] = fixture_volume(d, "PHOTOS")
        s[D_VOLS][15] = fixture_volume(d, second)
        if test == 12 {
            s[D_BUF] = bytes(512)
            s[D_BUF][38] = 0x29
            paste(s[D_BUF], 43, "BAD|0|FAKE ")
            v = fixture_volume(6, "")
            named_(s, v)
            put(v[V_NAME], details(s, 6, 7, 1))
            put("readonly ", decimal(kind(order(s, v, message(), "x"))), "\n")
            continue
        }
        report(s, d, ejected(s, "PHOTOS", id, own))
    }
}
fn message() { m = bytes(64) set8(m, 8, REMOVE) return m }
'''

FOLDER = r'''
fn fake(to, a, b, c) { put("unexpected service request\n") return nil }
fn main() {
    a = "PHOTOS|0|USB|2048|512|FAT16|1|0|0|USB|1|1"
    b = "PHOTOS 2|0|USB|1024|0|FAT12|1|5|0|USB|1|0"
    sys = "START|2|USB|1024|0|FAT32|1|1|1|USB|0|0"
    bad = "ACME|3|ACME|1024|0||1|2|0|USB|0|0"
    large = "ACME|3|ACME|1024|0||1|3|0|USB|0|2"
    s = list(25)
    s[S_LOST] = 0
    s[S_CHILD] = 99
    s[S_AT] = "/disks/PHOTOS/trip"
    s[S_CUT] = "/disks/PHOTOS/item"
    s[S_BACK] = "/disks/PHOTOS\0"
    s[S_ASKS] = Q_DELETE
    s[S_VOLUMES] = join(a, "\n", b, "\n")
    put("read only ", decimal(read_only_here(s)), " startup ", decimal(can_eject_disk(sys)), "\n")
    put("open ", decimal(can_open_disk(a)), decimal(can_open_disk(b)), decimal(can_open_disk(sys)), decimal(can_open_disk(bad)), "\n")
    takes_out(s, a)
    put(s[S_SAYS], "\n")
    update_disks(s, join(a, "\n"))
    put("other gone ", s[S_AT], " ", decimal(s[S_ASKS]), "\n")
    update_disks(s, "PHOTOS|0|USB|2048|512|FAT16|1|4|0|USB|1|0\n")
    put("swapped ", s[S_AT], " ", decimal(s[S_ASKS]), " ", decimal(s[S_LOST]), " ", decimal(len(s[S_CUT])), "\n")
    put(not_readable(bad), "\n", disk_text(large), "\n")
}
'''


SHELF = r'''
fn main() {
    t = bytes(128 * 128)
    r = 127 * 128
    paste(t, r + L_NAME, "carry")
    put(decimal(copy_in_flight(t)))
    set8(t, r + L_STATE, 1)
    put(decimal(copy_in_flight(t)))
    set8(t, r + L_STALL, 2)
    put(decimal(copy_in_flight(t)))
    set8(t, r + L_STALL, 0)
    set8(t, r + L_STATE, 5)
    put(decimal(copy_in_flight(t)), decimal(copy_in_flight(nil)), "\n")
}
'''


def host(humboldt):
    assert exercise(humboldt, 'files', SHELF, {}) == ['01001']
    fat = exercise(humboldt, 'fat', FAT, {
        'started_here': 'fn started_here(v) { return v[V_NAME] == "BOOT" }',
    })
    held = '0 0,8,15, out 0'
    ok = 'retire 0 1 8, out 1'
    wanted = [ok, held, held, held, 'retire 12 ' + held, 'retire 13 ' + held,
              held, 'retire 65000 1 8, out 1', held, ok, held, 'retire 8 1 8, out 1',
              'BAD_0_FAKE|1|6|0|USB|1|1', 'readonly 0']
    assert fat == wanted, (fat, wanted)
    folder = exercise(humboldt, 'folder', FOLDER, {})
    assert folder[:2] == ['read only 1 startup 0', 'open 1100'], folder
    assert 'Wait' in folder[2] and 'Eject' in folder[2], folder
    assert folder[3:5] == ['other gone /disks/PHOTOS/trip 4', 'swapped /disks 0 1 0'], folder
    assert 'still be files' in folder[5] and 'format it' not in folder[5].lower(), folder
    assert 'Unsupported sector size' in folder[6], folder
    print('OK: whole-disk ejection, refusal, read-only media, busy copy, same-label replacement, damaged and unsupported disks')


if __name__ == '__main__':
    host(sys.argv[1])
