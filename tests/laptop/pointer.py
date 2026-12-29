#!/usr/bin/env python3
"""Run python3 tests/laptop/pointer.py [HUMBOLDT] without a VM.

Feed synthetic physical input to the real Humboldt screen dispatcher and check
its window queues, focus and pointer state. Only the kernel reply, clock and
framebuffer rendering are stubbed. The joined build also exercises saver
wake and a transition through the locked keyboard handler.
"""
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
H = sys.argv[1] if len(sys.argv) > 1 else os.getenv('HUMBOLDT', ROOT.parent / 'humboldt/humboldt')

DRIVER = r'''
fn fixture() {
    s = list(64)
    s[S_N] = ALLOC_N
    s[S_WIN] = bytes(WIN * 32)
    s[S_EVENTS] = bytes(128 * 528)
    s[S_WAITS] = bytes(128 * 16)
    s[S_DAMAGE] = bytes(16 * 8)
    s[S_CANVAS] = canvas(bytes(80000), 200, 200, 100)
    s[S_LAYOUT] = bytes(256)
    layout(s, 0)
    s[S_ORDER] = ALLOC_ORDER
    s[S_ORDER][0] = 0 s[S_ORDER][1] = 1 s[S_ORDER][32] = 2
    # Adjacent windows share an event queue. Its high byte records the target.
    for i in 0 .. 2 {
        set8(s[S_WIN], i * WIN + W_USED, 1)
        set8(s[S_WIN], i * WIN + W_FLAGS, BARE)
        set8(s[S_WIN], i * WIN + W_BOX, box(i * 100, 0, 100, 100))
    }
    put_num(s, N_X, 90) put_num(s, N_Y, 48)
    put_num(s, N_WIDE, 200) put_num(s, N_HIGH, 100) put_num(s, N_SCALE, 4)
    put_num(s, N_FOCUS, 0) put_num(s, N_OVER, 0) put_num(s, N_HELD, -1)
    INIT_SESSION
    return s
}
fn inject(s, key_) {
    m = bytes(96)
    set8(m, 56, DEVICES)
    m[40] = 1 m[41] = 1
    set8(m, 16, 1) set8(m, 24, key_)
    answer(s, m, INPUT)
}
fn tap(s, k) { inject(s, k) inject(s, k | 256) }
fn chord_on(s) { inject(s, 29) inject(s, 56) }
fn chord_off(s) { inject(s, 56 | 256) inject(s, 29 | 256) }
fn incomplete_input() {
    s = fixture()
    m = bytes(96)
    set8(m, 56, DEVICES)
    answer(s, m, INPUT)
    m[40] = 1 set8(m, 16, 1)
    answer(s, m, INPUT)
    if get8(s[S_EVENTS], 0) or num(s, N_SPACE) { stop("incomplete event used") }
}
fn position(s, x, y) {
    if num(s, N_X) != x or num(s, N_Y) != y { stop("pointer position") }
}
fn events_of(s, code) {
    q = s[S_EVENTS]
    n = 0
    for i in 0 .. get8(q, 0) { if q[16 + 8 * i] == code { n += 1 } }
    return n
}
fn event_at(s, code, which) {
    q = s[S_EVENTS]
    for i in 0 .. get8(q, 0) {
        v = get8(q, 16 + 8 * i)
        if v & 255 != code { continue }
        if which == 0 {
            if v >> 48 & 255 { stop("modifiers escaped") }
            return v
        }
        which -= 1
    }
    stop("missing event ", decimal(code))
}
fn button_at(s, code, which) { return event_at(s, code, which) >> 40 & 255 }
fn movement() {
    s = fixture()
    chord_on(s)
    tap(s, K_RIGHT)
    position(s, 114, 48)
    if num(s, N_KEYS) != (CTRL | ALT) { stop("lost movement modifiers") }
    if num(s, N_FOCUS) != 0 or num(s, N_OVER) != 1 { stop("hover stole focus") }
    v = event_at(s, E_MOVE, 0)
    if v >> 56 != 1 or v >> 8 & 65535 != 14 or v >> 24 & 65535 != 48 { stop("window coordinates") }
    tap(s, K_PAGEUP) tap(s, K_PAGEDOWN)
    if button_at(s, E_WHEEL, 0) != 127 or button_at(s, E_WHEEL, 1) != 129 { stop("wheel direction") }
    if event_at(s, E_WHEEL, 1) >> 56 != 1 { stop("wheel target") }
    tap(s, 57)
    if num(s, N_FOCUS) != 1 or event_at(s, E_DOWN, 0) >> 56 != 1 { stop("click target") }
    if num(s, N_KEYS) != (CTRL | ALT) { stop("lost modifiers") }
    put_num(s, N_SCALE, 6)
    tap(s, K_DOWN)
    position(s, 114, 84)
    inject(s, 42)
    tap(s, K_LEFT) tap(s, K_UP)
    position(s, 113, 83)
    inject(s, 42 | 256)
    for i in 0 .. 6 { tap(s, K_RIGHT) tap(s, K_DOWN) }
    position(s, 199, 99)
    for i in 0 .. 6 { tap(s, K_LEFT) tap(s, K_UP) }
    position(s, 0, 0)
    if events_of(s, E_KEY) { stop("pointer shortcut typed") }
    put_num(s, N_OVER, -1)
    tap(s, K_PAGEUP)
    if events_of(s, E_WHEEL) != 2 { stop("wheel without target") }
    chord_off(s)
    if num(s, N_KEYS) { stop("sticky modifiers") }
}
fn clicks() {
    s = fixture()
    chord_on(s)
    inject(s, 57) inject(s, 57)
    chord_off(s)
    inject(s, 57)
    if events_of(s, E_DOWN) != 1 or events_of(s, E_UP) != 1 or events_of(s, E_KEY) { stop("repeat click") }
    if button_at(s, E_DOWN, 0) != 1 or button_at(s, E_UP, 0) != 1 { stop("primary click") }
    if num(s, N_BUTTONS) or num(s, N_HELD) >= 0 or num(s, N_DRAG) { stop("stuck mouse") }
    inject(s, 57 | 256)
    chord_on(s)
    tap(s, 57)
    if button_at(s, E_DOWN, 1) != 17 { stop("double click") }
    s = fixture()
    chord_on(s)
    tap(s, 57) inject(s, 42) tap(s, 57)
    if button_at(s, E_DOWN, 1) != 2 or button_at(s, E_UP, 1) != 2 { stop("secondary after primary") }
    s = fixture()
    chord_on(s)
    inject(s, 42) tap(s, 57) inject(s, 42 | 256) tap(s, 57)
    if button_at(s, E_DOWN, 1) != 1 { stop("primary after secondary") }
}
fn typing() {
    s = fixture()
    inject(s, 57) inject(s, 57)
    chord_on(s) inject(s, 57) chord_off(s)
    inject(s, 57 | 256)
    tap(s, 57) tap(s, K_RIGHT)
    inject(s, 29) tap(s, K_LEFT)
    inject(s, 184) tap(s, K_LEFT)
    inject(s, 184 | 256) inject(s, 29 | 256)
    chord_on(s) tap(s, 30) chord_off(s)
    if events_of(s, E_KEY) != 7 or events_of(s, E_DOWN) { stop("typing or AltGr") }
    if event_at(s, E_KEY, 0) >> 16 & 255 != 32 { stop("space changed") }
    position(s, 90, 48)
}
fn physical() {
    for i in 0 .. 3 {
        s = fixture()
        if i == 0 { put_num(s, N_BUTTONS, 1) }
        if i == 1 { put_num(s, N_HELD, 0) }
        if i == 2 { put_num(s, N_DRAG, 1) }
        chord_on(s)
        tap(s, K_RIGHT) tap(s, K_PAGEUP) inject(s, 57)
        position(s, 90, 48)
        if num(s, N_BUTTONS) != (i == 0) or num(s, N_HELD) != (i == 1) - 1 or num(s, N_DRAG) != (i == 2) { stop("drag disturbed") }
        put_num(s, N_BUTTONS, 0) put_num(s, N_HELD, -1) put_num(s, N_DRAG, 0)
        inject(s, 57) inject(s, 57 | 256)
        if get8(s[S_EVENTS], 0) { stop("shortcut during drag") }
    }
}
fn main() {
    incomplete_input() movement() typing() physical() clicks()
    CHECK_SESSION
    put("ok")
}
'''

SESSION = r'''
fn session_checks() {
    s = fixture()
    chord_on(s) inject(s, 57)
    s[S_USER][U_MODE] = 6 reset_input(s)
    inject(s, 57 | 256) chord_off(s)
    chord_on(s) tap(s, K_DOWN) tap(s, 57) chord_off(s)
    position(s, 90, 48)
    if events_of(s, E_DOWN) != 1 or events_of(s, E_KEY) { stop("lock forwarded input") }
    s[S_USER][U_MODE] = -1 reset_input(s)
    tap(s, 57)
    if events_of(s, E_KEY) != 1 { stop("lost Space after lock") }
    s = fixture()
    s[S_FRONT] = canvas(bytes(16), 2, 2, 2)
    if not saver_start(s, 0) { stop("no preview") }
    chord_on(s) tap(s, K_RIGHT) tap(s, 57) chord_off(s)
    position(s, 90, 48)
    if num(s, N_SAVER) or get8(s[S_EVENTS], 0) { stop("wake replayed chord") }
    chord_on(s) tap(s, 57)
    if events_of(s, E_DOWN) != 1 { stop("first deliberate click after wake") }
    # Preview can be requested while Space is still held after a click.
    # If accepted, the release must clear the latch even while blanked.
    s = fixture()
    s[S_FRONT] = canvas(bytes(16), 2, 2, 2)
    chord_on(s) inject(s, 57) chord_off(s)
    blank = saver_start(s, 0)
    inject(s, 57 | 256)
    if blank { tap(s, K_RIGHT) }
    tap(s, 57)
    if events_of(s, E_KEY) != 1 { stop("lost Space after saver") }
}
'''


def patch(text, pattern, replacement):
    result, n = re.subn(pattern, replacement, text, flags=re.MULTILINE)
    if n != 1:
        raise ValueError(f"Expected one match for {pattern!r}, got {n}")
    return result


def test(folder, source, reason=None):
    (folder / "subject.txt").write_text(source)
    run = subprocess.run([H, "run", folder / "driver.txt", "--allow", "functions",
                          "--allow", "log", "--allow", "random", "--allow", "time"],
                         capture_output=True, timeout=30)
    if reason:
        if run.returncode == 1 and "stopped at offset" in run.stderr.decode() and (
                ": " + reason + "\n") in run.stderr.decode():
            return
    elif run.returncode == 0 and run.stdout == b"ok":
        return
    sys.exit(f"Pointer test expected {reason or 'success'}, got {run.returncode}, "
             f"{run.stdout!r} {run.stderr.decode()}")


def main():
    with TemporaryDirectory() as temp:
        folder = Path(temp)
        for lib in (ROOT / "lib").glob("*.txt"):
            shutil.copyfile(lib, folder / lib.name)
        api = folder / "os.txt"
        txt = patch(api.read_text(), r"^fn now\(\).*", "fn now() { return 10 * SECOND }")
        api.write_text(patch(txt, r"^fn reply\(m, v\).*", "fn reply(m, v) { return v }"))
        screen = (ROOT / "programs/screen.txt").read_text()
        screen = patch(screen, r"^fn main\(", "fn _entry(")
        screen = patch(screen, r"^fn present\(s, b\) \{[\s\S]*?^\}", "fn present(s, b) { return 0 }")
        driver = DRIVER
        for field in ("N", "ORDER"):
            allocation = re.search(rf"s\[S_{field}\] = (bytes\([^)]+\))", screen)[1]
            driver = driver.replace("ALLOC_" + field, allocation)
        joined = "session_scan(" in screen
        driver = driver.replace("INIT_SESSION", "s[S_USER] = new_session()" if joined else "")
        driver = driver.replace("CHECK_SESSION", "session_checks()" if joined else "")
        if joined:
            driver += SESSION
            draw = folder / "draw.txt"
            draw.write_text(patch(draw.read_text(), r'^    host\(5, "draw_fill", .*', '    return 0'))
        (folder / "driver.txt").write_text("use subject\n" + driver)
        test(folder, screen)
        print("PASS keyboard pointer, scale, edges, focus, scrolling, modifiers, click pairs and drag",
              "plus lock and wake" if joined else "(no session hooks in this checkout)")
        # Each single change must fail its intended assertion, not just fail to compile.
        start = screen.index("fn pointer_key(")
        end = screen.index("\n}", start)
        changes = [
            ("step_ = 1", "step_ = 2", "pointer position"),
            ("put_num(s, N_KEYS, 0)", "", "modifiers escaped"),
            ("put_num(s, N_KEYS, h)", "", "lost movement modifiers"),
            ("if old == 2 { return 1 }", "", "repeat click"),
            ("if old { return 1 }", "", "typing or AltGr"),
            ("127 + 2", "129 - 2", "wheel direction"),
            ("num(s, N_BUTTONS) or ", "", "pointer position"),
            ("1 + (h & SHIFT)", "1", "secondary after primary"),
        ]
        for before, after, reason in changes:
            altered = patch(screen[start:end], re.escape(before), after)
            test(folder, screen[:start] + altered + screen[end:], reason)
        print(f"PASS detected {len(changes)} deliberate changes")
        if joined:
            # Moving the release back into key() loses it to a blank preview.
            late = patch(screen, r"^ +if a == 1 and b == 313 .*$", "")
            key = "fn key(s, k, up_) {"
            late = patch(late, re.escape(key), key + "\n    if k == 57 and up_ { put_num(s, N_SPACE, 0) }")
            test(folder, late, "lost Space after saver")
            print("PASS detected late Space release")


if __name__ == "__main__":
    main()
