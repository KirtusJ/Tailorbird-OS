#!/usr/bin/env python3
"""Mockingbird read and Save as failure regressions, without a VM.

Run python3 tests/desktop_note_io.py [HUMBOLDT]. Real file operations use
disposable directories. Only the picker and window/desk messages are mocked.
"""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]

MESSAGES = '''fn ask(to, a, b, c) {
    if to == DESK | CHOOSE << 8 {
        if a != 1 { stop("unexpected open instead of Save as") }
        put("pick[", b, "]")
        choice = read("choice")
        if len(choice) == 0 { return nil }
        return choice
    }
    if to == DESK | HOLDS << 8 { put("holds[", a, "]") return 1 }
    if to == SCREEN | TITLE << 8 { put("title[", b, "]") return 1 }
    stop("unexpected message")
}'''

DRIVER = '''use subject
fn start() {
    s = list(8)
    s[S_NAME] = bytes(300)
    s[S_SAYS] = ""
    s[S_PICK] = 0
    return s
}
fn edited(s) {
    e = list(16)
    e[E_TEXT] = "new bytes"
    e[E_LONG] = len(e[E_TEXT])
    e[E_CHANGED] = 1
    s[S_E] = e
}
fn refused(g, s, as_, old) {
    if save(g, s, as_) != 0 { stop("false save acknowledgement") }
    if path_(s) != old { stop("renamed before saving") }
    if not s[S_E][E_CHANGED] or all_text(s[S_E]) != "new bytes" { stop("lost pending edit") }
}
fn main(which) {
    g = list(25)
    s = start()
    if which == "read" {
        if read_note(s, nil) != "" or path_(s) != "" { stop("unnamed launch") }
        if kind(read_note(s, "missing.txt")) != 0 { stop("failed read opened an empty editor") }
        if path_(s) != "" or len(s[S_SAYS]) == 0 { stop("bound unreadable file or hid error") }
        if kind(write("missing.txt", "recovered")) != 1 { stop("fixture write failed") }
        if read_note(s, "missing.txt") != "recovered" or path_(s) != "missing.txt" { stop("retry failed") }
        if s[S_SAYS] != "" { stop("stale error") }
        s = start()
        if read_note(s, "empty.txt") != "" or path_(s) != "empty.txt" { stop("empty file refused") }
        return 0
    }
    if which == "denied" {
        if kind(read_note(s, "existing.txt")) != 0 or path_(s) != "" { stop("bound file after denied read") }
        return 0
    }
    old = ""
    if which != "unnamed" {
        old = "notes/original.txt"
        if read_note(s, old) != "prior bytes" { stop("initial read failed") }
    }
    edited(s)
    if which == "direct" {
        refused(g, s, 0, old)
        if len(s[S_SAYS]) == 0 { stop("silent write failure") }
        return 0
    }
    refused(g, s, 1, old)
    if len(s[S_SAYS]) == 0 { stop("silent Save as failure") }
    # Ctrl+S after a failed Save as must ask again. Cancel keeps the draft.
    write("choice", "")
    refused(g, s, 0, old)
    write("choice", "new.txt")
    if save(g, s, 0) != 1 or path_(s) != "new.txt" or s[S_E][E_CHANGED] { stop("recovery failed") }
    # Normal Ctrl+S uses the confirmed destination without asking again.
    s[S_E][E_TEXT] = "next edit"
    s[S_E][E_CHANGED] = 1
    if save(g, s, 0) != 1 or s[S_E][E_CHANGED] { stop("second save failed") }
}'''


def run(humboldt, root):
    for lib in (ROOT / 'lib').glob('*.txt'):
        shutil.copyfile(lib, root / lib.name)
    os_lib = root / 'os.txt'
    source = os_lib.read_text()
    ask, = [line for line in source.splitlines() if line.startswith('fn ask(')]
    os_lib.write_text(source.replace(ask, MESSAGES))
    text = (ROOT / 'programs/text.txt').read_text()
    (root / 'subject.txt').write_text(text.replace('fn main(', 'fn _entry(', 1))
    driver = root / 'driver.txt'
    driver.write_text(DRIVER)
    for case in ('read', 'denied', 'direct', 'named', 'unnamed'):
        files = root / case
        (files / 'notes').mkdir(parents=True)
        original = files / 'notes/original.txt'
        original.write_bytes(b'prior bytes')
        (files / 'empty.txt').touch()
        (files / 'choice').write_text('missing-parent/failed.txt')
        writes = files
        if case in ('denied', 'direct'):
            # A file may already exist in writable storage even when it
            # cannot be read. Conversely a readable file may reject writes.
            writes = root / (case + '-writes')
            writes.mkdir()
            (writes / 'existing.txt').write_bytes(b'must survive')
        expected = b''
        if case in ('named', 'unnamed'):
            hint = b'notes/original.txt' if case == 'named' else b''
            expected = (b'pick[' + hint + b']') * 3 + b'holds[new.txt]title[new.txt]' * 2
        result = subprocess.run([humboldt, 'run', driver, '=' + case, '--read', files, '--write', writes],
                                capture_output=True, timeout=30)
        if result.returncode or result.stdout != expected:
            raise AssertionError(f'{case}: expected {expected!r}, saw {result.stdout!r}\n'
                                 f'{result.stderr.decode(errors="replace")}')
        if original.read_bytes() != b'prior bytes':
            raise AssertionError(f'{case}: original overwritten')
        if writes != files and (writes / 'existing.txt').read_bytes() != b'must survive':
            raise AssertionError('unreadable file overwritten')
        if expected and (files / 'new.txt').read_bytes() != b'next edit':
            raise AssertionError('wrong destination or contents')
        print('PASS', case)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('humboldt', type=Path, nargs='?',
                        default=os.environ.get('HUMBOLDT', ROOT.parent / 'humboldt/humboldt'))
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        run(args.humboldt.resolve(), Path(tmp))
