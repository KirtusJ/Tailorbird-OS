#!/usr/bin/env python3
"""Exercise the storage reader and desktop warning transitions on the host.

python3 tests/net_storage_state.py [HUMBOLDT] [source tree]
Only paint_bar is replaced. No guest, IPC or storage devices are involved.
"""
import os
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory


def function(source, name):
    start = source.index('fn ' + name + '(')
    return source[start:source.index('\n}', start) + 2]


def report(state, total=4096, free=1024):
    data = struct.pack('<qqB', total, free, state)
    return '"' + ''.join(f'\\x{b:02x}' for b in data) + '"'


def run(root, compiler):
    status = (root / 'programs/storestatus.txt').read_text()
    desk = (root / 'programs/desk.txt').read_text()
    slot = next(line for line in desk.splitlines() if line.startswith('const D_LASTS ='))
    program = [slot, function(status, 'storage_state'), function(desk, 'storage_is'),
               'fn paint_bar(s) { s[D_LASTS + 1] += 1 }',
               'fn main() {', 's = list(D_LASTS + 2)', 's[D_LASTS] = 5 s[D_LASTS + 1] = 0']
    checks = []
    last, paints = 5, 0

    def check(value, expected, *, raw=False):
        nonlocal last, paints
        expr = f'storage_state({value})' if raw else value
        # Check the reader separately so retained warnings cannot mask a bad result.
        if raw:
            program.append(f'if {expr} != {expected} {{ stop("reader case {len(checks)}") }}')
        if expected != last:
            paints += 1
        last = expected
        program.extend([f'storage_is(s, {expr})',
                        'out = bytes(2) out[0] = s[D_LASTS] out[1] = s[D_LASTS + 1] put(out)'])
        checks.append((expr, bytes([last, paints])))

    check('nil', 5, raw=True)
    check(report(1), 1, raw=True)
    for bad in ['nil', '1', 'list(1)', *(f'bytes({i})' for i in range(17)),
                report(5), report(6), report(255), report(1, 0, 0), report(1, -1, 0),
                report(1, 9, -1), report(1, 9, 10)]:
        check(bad, 5, raw=True)
    check(report(1, 1, 1), 1, raw=True)
    for warning in (0, 2, 3, 4, 6):
        # An explicit failure takes precedence over capacity. Zero free on a
        # writable volume is the only way the reader should synthesize "full".
        raw = report(1 if warning == 6 else warning, 4096, 0)
        check(raw, warning, raw=True)
        check(raw, warning, raw=True)
        for unavailable in ('5', 'nil', '""', '-1', '7'):
            check(unavailable, warning)
        check(report(1), 1, raw=True)
        check(report(1), 1, raw=True)
    for invalid in ('nil', '""', '-1', '7'):
        check(invalid, 5)
        check(report(1), 1, raw=True)
    program.append('}')
    with TemporaryDirectory() as folder:
        Path(folder, 'fixture.txt').write_text('\n'.join(program) + '\n')
        out = subprocess.check_output([compiler, 'run', 'fixture.txt'], cwd=folder, timeout=20)
    if len(out) != len(checks) * 2:
        raise AssertionError(f'expected {len(checks)} reports, got {len(out)} bytes')
    for i, (expr, expected) in enumerate(checks):
        actual = out[i * 2:i * 2 + 2]
        if actual != expected:
            raise AssertionError(f'case {i} {expr}: state, paints {tuple(actual)} != {tuple(expected)}')
    print(f'good {len(checks)} storage reports and desktop transitions, {paints} repaints')


if __name__ == '__main__':
    root = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else Path(__file__).resolve().parents[1]
    h = sys.argv[1] if len(sys.argv) > 1 else os.getenv('HUMBOLDT', root.parent / 'humboldt/humboldt')
    run(root, Path(h).resolve())
