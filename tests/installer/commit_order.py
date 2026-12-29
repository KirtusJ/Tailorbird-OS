"""Check the install decision and publication order using only in-memory services.

Run python3 tests/installer/commit_order.py HUMBOLDT. This exercises production
check_sectors, write_install and send_region. It cannot simulate a physical disk or firmware.
"""
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

root = Path(sys.argv[2] if len(sys.argv) > 2 else Path(__file__).resolve().parents[2])
source = (root / 'lib' / 'installer.txt').read_text(encoding='utf8')

def body(fn):
    m = re.search(r'^fn ' + fn + r'\(.*?\}(?=\n(?:[^ \t}]|$))', source, re.S | re.M)
    if not m:
        raise ValueError('Missing installer function ' + fn)
    return m[0]

code = '\n'.join(re.findall(r'^(?:const [A-Z_]+ = .*|data ENROLL = .*)', source, re.M)) + '\n'
for fn in ('disk_count', 'install_stop', 'check_sectors', 'write_install'):
    code += body(fn) + '\n'

# Thread in-memory service state into the production sector routine.
disk = (root / 'lib' / 'disk.txt').read_text(encoding='utf8')
code += '\n'.join(re.findall(r'^const (?:FLUSH|INSTALL_WRITE) = .*', disk, re.M)) + '\n'
code += body("disk_ok") + '\n'
code += (body("send_region").replace("fn send_region(", "fn sector_trial(")
         .replace("disk_request(", "trial_request(").replace("/ 512, 0))", "/ 512, s))").replace("d, nil, nil))", "d, nil, s))")
         .replace("disk_read(", "trial_read(s, ")) + '\n'
code += r"""
fn now() { return 0 }
fn release_target(s) { s[I_HOLD] = 0 }
fn disk_matches(r) { return r[DRIVE_ID] == 7 }
fn disk_read(d, at, n) { return d != 9 }
fn install_tables(t, sectors, ids) {
    a = list(2)
    a[0] = bytes(34 * 512)
    a[1] = bytes(33 * 512)
    return a
}
fn install_fat(n, serial) { return bytes(512) }
fn send_region(s, at, data) {
    if at == DATA_FIRST and data[0 : 8] == "TBSETUP2" { put("M") }
    else if at == ESP_FIRST + EFI_FIRST { put("E") }
    else if at == ESP_FIRST { put("F") }
    else if at == INSTALL_MIN - 33 and len(data) == 33 * 512 { put("B") }
    else if at == 2 and len(data) == 32 * 512 { put("T") }
    else if at == 1 and len(data) == 512 { put("H") }
    else if at == 0 and len(data) == 512 { put("P") }
    else { put("?") }
    s[17] = s[17] + 1
    return s[17] != s[16]
}
fn fixture() {
    s = list(18)
    r = list(4)
    r[DRIVE_ID] = 7
    r[DRIVE_INFO] = bytes(8)
    set8(r[DRIVE_INFO], 0, INSTALL_MIN)
    s[I_PICK] = r
    s[I_PHASE] = WRITE_DISK
    s[I_AT] = INSTALL_MIN
    s[I_HOLD] = 1
    s[17] = 0
    return s
}
fn trial_read(s, d, at, n) {
    if d != 7 or at != 8 or n != 1 { put("?") return 0 }
    if s[17] == 0 {
        put("R")
        if s[16] == 1 { return 0 }
        if s[16] == 2 { s[I_BUFFER][0] = 1 }
    } else {
        put("V")
        if s[16] == 5 { return 0 }
        if s[16] == 6 { s[I_BUFFER][0] = 0 }
    }
    return 1
}
fn trial_request(op, a, b, s) {
    if op == INSTALL_WRITE {
        put("W")
        if a != (7 | 1 << 16) or b != 8 or s[I_BUFFER][0] != 99 { put("?") return 0 }
        s[17] = 1
        if s[16] == 3 { return nil }
        return 1
    }
    if op != FLUSH or a != 7 { put("?") return 0 }
    put("F")
    if s[16] == 4 { return nil }
    return 1
}
fn main() {
    for i in 0 .. 8 {
        s = fixture()
        s[16] = i
        s[I_WRITE] = 0
        s[I_BUFFER] = bytes(512)
        s[I_ZERO] = bytes(512)
        if i == 7 { s[I_HOLD] = 0 }
        data = bytes(512)
        data[0] = 99
        ok = sector_trial(s, 8, data)
        put(" ", decimal(ok), decimal(s[I_WRITE]), "\n")
    }
    for i in 0 .. 9 {
        s = fixture()
        s[16] = i
        if i == 8 { s[I_PICK][DRIVE_ID] = 8 }
        w = write_install(s, 0, bytes(512), bytes(48))
        put(" ", decimal(w), decimal(s[I_PHASE]), decimal(s[I_HOLD]), "\n")
    }
    for i in 0 .. 3 {
        s = fixture()
        s[I_PHASE] = CHECK_DISK
        s[I_AT] = INSTALL_MIN / 2
        s[I_BUFFER] = bytes(1 << 20)
        s[I_ZERO] = bytes(1 << 20)
        if i == 0 { s[I_BUFFER][512] = 1 }
        if i == 1 { s[I_PICK][DRIVE_ID] = 9 }
        if i == 2 { s[I_AT] = INSTALL_MIN - 1 }
        w = check_sectors(s)
        put("scan ", decimal(w), decimal(s[I_PHASE]), decimal(s[I_HOLD]), "\n")
    }
}
"""
with TemporaryDirectory() as d:
    p = Path(d) / 'trial.txt'
    p.write_text(code, encoding='utf8')
    result = subprocess.run([sys.argv[1], 'run', str(p), '--allow', 'log'],
                            text=True, stdout=subprocess.PIPE, check=True)
order = 'MEFBTHP'
expected = ['RWFV 11', 'R 00', 'R 00', 'RW 01', 'RWF 01', 'RWFV 01', 'RWFV 01', ' 00']
expected += [order + ' 140'] + [order[:i] + ' 050' for i in range(1, 8)]
expected += [' 050', 'scan 050', 'scan 050', 'scan 131']
if result.stdout.splitlines() != expected:
    raise SystemExit(f'Expected {expected}, received {result.stdout!r}')
print('20 installer controls passed. Seven staged failures stopped publication. Changed target, nonzero interior and read error refused.')
