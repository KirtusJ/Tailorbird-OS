#!/usr/bin/env python3
"""Exercise the joined keyboard, lock and saver with an in-memory compositor.

Run python3 tests/laptop/idle.py [HUMBOLDT] on the integrated system.
Only clock, kernel replies, frame acknowledgements, capture delivery and fill
are substituted. The desktop fixture supplies real queues and two canvases.
"""
import os
from pathlib import Path
import re
import shutil
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests"))
from desktop_units import SCREEN, FILL, replace_once, exercise

H = Path(sys.argv[1] if len(sys.argv) > 1 else os.getenv("HUMBOLDT", ROOT.parent / "humboldt/humboldt")).resolve()

CHECK = r'''
fn main(case_) {
    s = fixture()
    s[S_ORDER][32] = 1
    s[S_SHEETS] = list(32)
    frame = bytes(65536)
    s[S_SHEETS][0] = frame
    s[S_WAITERS] = bytes(8)
    set8(s[S_WAITERS], 0, 1)
    old = join(s[S_CANVAS][C_BUF])
    keyboard_event(s, 30)
    preview(s)
    keyboard_event(s, 286)
    if s[S_USER][U_HELD][30] { stop("lost release") }
    # A changing window. Flush and acknowledge each frame even while blank.
    for i in 0 .. 120 {
        set4(frame, 0, i + 1)
        spoil(s, box(0, 0, 1, 1))
        put_num(s, N_WAITERS, 1)
        put_num(s, N_FLASH, 0)
        flush(s)
        if num(s, N_WAITERS) or num(s, N_DAMAGED) { stop("missed acknowledgement") }
        if get4(s[S_CANVAS][C_BUF], 0) != get4(old, 0) { stop("composed while blank") }
    }
    m = bytes(96)
    if kind(answer(s, m, COPYOF)) != 0 { stop("unexpected capture") }
    set8(m, 56, SEES)
    if answer(s, m, COPYOF) != 120 { stop("stale capture") }
    if s[S_FRONT][C_BUF] != bytes(65536) { stop("visible capture") }
    set4(frame, 0, 121)
    set4(frame, 65532, 122)
    spoil(s, box(0, 0, 1, 1))
    spoil(s, box(127, 127, 1, 1))
    flush(s)
    if s[S_FRONT][C_BUF] != bytes(65536) { stop("visible update") }
    keyboard_event(s, 31)
    awake(s)
    if s[S_FRONT][C_BUF] != frame { stop("stale wake") }
    keyboard_event(s, 287)
    set4(frame, 0, 123)
    spoil(s, box(0, 0, 1, 1))
    flush(s)
    if s[S_FRONT][C_BUF] != frame { stop("missed live change") }
    keyboard_event(s, 30)
    preview(s)
    keyboard_event(s, 30)
    awake(s)
    keyboard_event(s, 286)
    if s[S_USER][U_HELD][30] or wake_keys(s) { stop("lost repeat release") }
    s[S_USER][U_MODE] = 6
    if kind(answer(s, m, COPYOF)) != 0 or saver_start(s, 0) { stop("locked desktop") }
    put("ok")
}
'''


def main():
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        (folder / 'files').mkdir()
        for lib in (ROOT / 'lib').glob('*.txt'):
            shutil.copyfile(lib, folder / lib.name)
        api = folder / 'os.txt'
        code = re.sub(r'(?m)^fn reply\(m, v\).*', 'fn reply(m, v) { return v }', api.read_text())
        code = re.sub(r'(?m)^fn lend_to_read\(m, sheet\).*', 'fn lend_to_read(m, sheet) { return get4(sheet, 0) }', code)
        code = re.sub(r'(?m)^fn now\(\).*', 'fn now() { return 10 * SECOND }', code)
        api.write_text(code)
        draw = folder / 'draw.txt'
        draw.write_text(replace_once(draw.read_text(), 'host(5, "draw_fill", c[C_BUF], for_hall(c, b, colour))', FILL))
        src = (ROOT / 'programs/screen.txt').read_text()
        src = replace_once(src, 'host(5, 3, get8(s[S_WAITERS], i * 8), 1)', 'put(".")')
        driver = SCREEN.split('fn main()')[0] + CHECK
        for field in ('N', 'ORDER'):
            size = re.search(rf's\[S_{field}\] = (bytes\([0-9]+\))', src)[1]
            if field == 'N':
                driver = driver.replace('SCREEN_NUMBERS', size)
            else:
                driver = driver.replace('SCREEN_ORDER', size)
                driver = driver.replace('s[S_ORDER] = bytes(33)', 's[S_ORDER] = ' + size)
        driver = replace_once(driver, '    s[S_WIN] = bytes(32 * WIN)', '    s[S_USER] = new_session()\n    s[S_WIN] = bytes(32 * WIN)')
        cases = {'120 updates, release, capture, wake': b'.' * 120}
        exercise(H, folder, 'screen', src, driver, cases)
        for before, after, reason in [
            ('if blanked or swallowed { session_scan(s, k, 1) }', '', 'lost release'),
            ('if blanked or swallowed { session_scan(s, k, 1) }', 'if blanked { session_scan(s, k, 1) }', 'lost repeat release'),
            ('if n > 0 and num(s, N_SAVER)', 'if 0', 'composed while blank'),
            ('if changed { return compose(s, s[S_CANVAS][C_SIZE]) }', '', 'stale wake'),
            ('if num(s, N_SAVER) == 2 {', 'if 0 {', 'stale capture'),
        ]:
            try:
                exercise(H, folder, 'screen', replace_once(src, before, after), driver, cases)
            except AssertionError as err:
                if reason not in str(err) or 'stopped at offset' not in str(err):
                    raise
                print('Caught', reason)
            else:
                raise AssertionError('Undetected change ' + before)


if __name__ == '__main__':
    main()
