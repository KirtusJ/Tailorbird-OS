#!/usr/bin/env python3
"""Exercise the desktop's Humboldt code on the host with a clock we can advance.

Run python3 tests/desktop_units.py [HUMBOLDT] [--faults]. The drivers use small in-memory
windows and the real input queue. The file cases use a disposable directory,
with or without the parent needed by write(). No VM or mounted disk is needed.
"""
import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def replace_once(source, old, new):
    if source.count(old) != 1:
        raise ValueError(f"Expected one {old!r} in the test fixture")
    return source.replace(old, new)


# The Canary drawing routines are unavailable in stock Humboldt. Only the fill
# operation needs an adapter here. Clipping and screen presentation stay intact.
FILL = """for y in by(b) .. by(b) + bh(b) {
        for x in bx(b) .. bx(b) + bw(b) { set4(c[C_BUF], (y * c[C_WIDE] + x) * 4, colour) }
    }"""

# Record the calls on the wire. A protected profile must reach the lock
# before a blank screen is considered, even if both offer the same timeout.
ASK = r'''fn ask(to, a, b, c) {
    mode_ = read("case")
    if to == SCREEN | THEME << 8 {
        if a { put("D") } else { put("L") }
        return 1
    }
    if to == SCREEN | 21 << 8 {
        put("I")
        if mode_ == "idle unavailable" { return nil }
        if mode_ == "idle pending" { return 13 * SECOND }
        return 60 * SECOND
    }
    if a != 60 * SECOND { stop("wrong or missing idle threshold") }
    if to == SCREEN | 20 << 8 {
        put("L")
        if mode_ == "idle absent lock" { return nil }
        return mode_ == "idle protected"
    }
    if to == SCREEN | 24 << 8 { put("B") return 1 }
    stop("unexpected service request")
}'''

SCREEN = r'''
fn advance(delta) {
    if kind(write("clock", decimal(now() + delta))) != 1 { stop("test clock unavailable") }
}
fn device(s, a, b) {
    m = bytes(96)
    set8(m, 56, DEVICES)
    m[40] = 1 m[41] = 1
    set8(m, 16, a) set8(m, 24, b)
    answer(s, m, INPUT)
}
fn keyboard_event(s, k) { device(s, 1, k) }
const STILL = 0x800080008000
fn mouse_event(s, buttons) { device(s, 2, STILL | buttons << 48) }
fn event_total(s, what_) {
    q = s[S_EVENTS]
    n = 0
    for i in 0 .. get8(q, 0) { n += q[16 + 8 * i] == what_ }
    return n
}
fn fixture() {
    s = list(64)
    s[S_N] = SCREEN_NUMBERS
    s[S_WIN] = bytes(32 * WIN)
    s[S_EVENTS] = bytes(128 * 528)
    s[S_WAITS] = bytes(128 * 16)
    s[S_DAMAGE] = bytes(16 * 8)
    s[S_LAYOUT] = bytes(256)
    layout(s, 0)
    s[S_ORDER] = SCREEN_ORDER
    s[S_ORDER][1] = 1 s[S_ORDER][32] = 2
    # A desk and a focused window. Both send us their events. The pointer
    # rests on the close button, where a stray release can close a window.
    w = s[S_WIN]
    set8(w, W_USED, 1) set8(w, W_FLAGS, BARE | BELOW)
    set8(w, W_BOX, box(0, 0, 128, 128))
    set8(w, WIN + W_USED, 1) set8(w, WIN + W_BOX, box(8, 46, 112, 64))
    put_num(s, N_X, 100) put_num(s, N_Y, 30)
    put_num(s, N_WIDE, 128) put_num(s, N_HIGH, 128) put_num(s, N_SCALE, 4)
    put_num(s, N_FOCUS, 1) put_num(s, N_OVER, 1) put_num(s, N_HELD, -1)
    s[S_POINTERS] = list(7)
    for i in 0 .. 7 { s[S_POINTERS][i] = bytes(2048) }
    s[S_FRONT] = canvas(bytes(65536), 128, 128, 128)
    s[S_CANVAS] = canvas(bytes(65536), 128, 128, 128)
    fill(s[S_CANVAS], s[S_CANVAS][C_SIZE], 0x123456)
    present(s, s[S_CANVAS][C_SIZE])
    return s
}
fn preview(s) {
    m = bytes(96)
    set8(m, 56, SEES)
    m[40] = 1
    if answer(s, m, SAVER) != 1 or num(s, N_SAVER) != 1 { stop("preview did not start") }
}
fn awake(s) {
    if num(s, N_SAVER) != 0 { stop("a real input did not wake the screen") }
}
fn timing() {
    s = fixture()
    if saver_start(s, -1) or saver_start(s, nil) { stop("invalid delay started saver") }
    keyboard_event(s, 30) keyboard_event(s, 286)
    advance(60 * SECOND - 1)
    mouse_event(s, 0)
    device(s, 3, 25600 | 7680 << 16 | 0x8000 << 32)
    if saver_start(s, 60 * SECOND) != 0 { stop("blanked before the idle deadline") }
    awake(s)
    advance(1)
    if saver_start(s, 60 * SECOND) != 1 { stop("idle deadline lost to a stationary mouse or tablet") }
    before = join(s[S_FRONT][C_BUF])
    if before != bytes(len(before)) { stop("saver did not cover the entire desk") }
    fill(s[S_CANVAS], s[S_CANVAS][C_SIZE], 0xabcdef)
    present(s, s[S_CANVAS][C_SIZE])
    mouse_event(s, 0)
    device(s, 3, 25600 | 7680 << 16 | 0x8000 << 32)
    if num(s, N_SAVER) != 1 or s[S_FRONT][C_BUF] != before { stop("idle reports or redraw exposed the desk") }
    device(s, 2, STILL + 1)
    awake(s)
    if s[S_FRONT][C_BUF] != s[S_CANVAS][C_BUF] { stop("wake did not restore the updated canvas") }
    if saver_start(s, 60 * SECOND) != 0 { stop("wake failed to reset idle time") }
}
fn wake_key(k) {
    s = fixture()
    preview(s)
    keyboard_event(s, k)
    awake(s)
    keyboard_event(s, k) keyboard_event(s, k | 256)
    if event_total(s, E_KEY) or event_total(s, E_LAUNCH) or event_total(s, E_CLOSE) { stop("wake key escaped ", decimal(k)) }
    if num(s, N_KEYS) or num(s, N_ALONE) { stop("sticky modifier ", decimal(k)) }
    keyboard_event(s, 30) keyboard_event(s, 286)
    if event_total(s, E_KEY) != 1 { stop("first deliberate key lost ", decimal(k)) }
    if get8(s[S_EVENTS], 16 + 8 * (get8(s[S_EVENTS], 0) - 1)) >> 16 & 255 != 'a' { stop("character changed") }
}
fn buttons() {
    s = fixture()
    preview(s)
    keyboard_event(s, 25 | 256)
    if not num(s, N_SAVER) { stop("release of preview shortcut dismissed the saver") }
    mouse_event(s, 1)
    awake(s)
    mouse_event(s, 1) mouse_event(s, 0)
    if event_total(s, E_CLOSE) or event_total(s, E_DOWN) or event_total(s, E_UP) { stop("wake click escaped") }
    mouse_event(s, 1) mouse_event(s, 0)
    if event_total(s, E_CLOSE) != 1 { stop("deliberate click on close lost") }
    s = fixture()
    preview(s)
    device(s, 2, STILL + (1 << 32))
    awake(s)
    if event_total(s, E_WHEEL) { stop("wake wheel escaped") }
    device(s, 2, STILL + (1 << 32))
    if event_total(s, E_WHEEL) != 1 { stop("deliberate wheel lost") }
    s = fixture()
    mouse_event(s, 1)
    if saver_start(s, 0) != 0 { stop("blanked with mouse held") }
    mouse_event(s, 0)
    keyboard_event(s, 42)
    if saver_start(s, 0) != 0 { stop("blanked with Shift held") }
    keyboard_event(s, 298)
    preview(s)
}
fn held_during_wake(keyboard_) {
    s = fixture()
    preview(s)
    if keyboard_ { keyboard_event(s, 42) } else { mouse_event(s, 1) }
    awake(s)
    advance(61 * SECOND)
    if saver_start(s, 60 * SECOND) { stop("blanked while wake input still held") }
    if keyboard_ { keyboard_event(s, 298) } else { mouse_event(s, 0) }
    if saver_start(s, 60 * SECOND) { stop("blanked immediately upon release") }
    advance(60 * SECOND)
    if not saver_start(s, 60 * SECOND) { stop("saver stuck after wake input released") }
}
fn main() {
    timing()
    buttons()
    held_during_wake(0) held_during_wake(1)
    for k in 0 .. 256 { wake_key(k) }
    put("ok")
}
'''

DESK = r'''
fn content(s) { return join(s[D_SETS][0 : s[D_LONG]]) }
fn idle_case(s, mode_) {
    if idle_delay(s) != 600 * SECOND { stop("wrong default timeout") }
    set_(s, "saver", "0")
    changed(s, "saver")
    check_idle(s)
    if s[D_CHECK] != 0 { stop("disabled saver has a deadline") }
    set_(s, "saver", "1")
    changed(s, "saver")
    if s[D_CHECK] != now() + 60 * SECOND { stop("wrong initial deadline") }
    check_idle(s)
    if mode_ == "idle pending" {
        if s[D_CHECK] != now() + 47 * SECOND { stop("wrong remaining time") }
    } else if s[D_CHECK] != now() + SECOND { stop("wrong retry time") }
}
fn main(mode_) {
    s = list(64)
    s[D_SETS] = bytes(16384)
    s[D_LONG] = 0
    if starts(mode_, "idle") { idle_case(s, mode_) put("ok") return 0 }
    if mode_ == "menu" {
        for first in 0 - 4 .. 0 - 1 {
            for n in 1 .. 46 {
                i = 0
                for j in 0 .. n - first {
                    before_ = i
                    i = menu_next(i, n, first, 0)
                    if i < first or i >= n { stop("focus off menu") }
                    if menu_next(i, n, first, 1) != before_ { stop("reverse focus lost") }
                    if i == 0 and j + 1 < n - first { stop("menu action skipped") }
                }
                if i != 0 { stop("did not return to grid") }
            }
        }
        put("ok") return 0
    }
    if mode_ == "queued" {
        s[D_NIGHT] = 0
        # Delay display notifications through two, seven, and six shortcut presses.
        for i in 0 .. 15 {
            if kind(switch_theme(s)) != 1 { stop("theme write failed") }
            expected_ = "dark"
            if i & 1 { expected_ = "light" }
            if get_(s, "theme") != expected_ { stop("lost a queued toggle") }
        }
        put("ok") return 0
    }
    if mode_ == "cancel" {
        s[D_APPS] = "text|Mockingbird|note\nfiles_|Files|browser\n"
        s[D_KIDS] = bytes(128 * 16)
        s[D_LEAVES] = 6
        s[D_UNTIL] = now() + SECOND
        for i in 1 .. 3 {
            set8(s[D_KIDS], 8, i)
            if kind(cancel_exit(s, 0)) != 0 or s[D_LEAVES] != 6 { stop("unrelated program cancelled the exit") }
        }
        set8(s[D_KIDS], 8, 0)
        if cancel_exit(s, 0) != 1 or s[D_LEAVES] or s[D_UNTIL] or s[D_NOTEEND] { stop("pending sign-out still armed") }
        if cancel_exit(s, 0) != 0 { stop("duplicate cancellation") }
        put("ok") return 0
    }
    if set_(s, "theme", "dark") != 1 or set_(s, "saver", "5") != 1 { stop("valid setting refused") }
    before = content(s)
    if set_(s, "", "x") or set_(s, "sa\0ver", "5") or set_(s, "saver", "0\0") { stop("invalid entry accepted") }
    if set_(s, "saver", "5m") or set_(s, "saver", "-1") or set_(s, "saver", "900000000000") { stop("bad timeout accepted") }
    if set_(s, "background", "/") or set_(s, "background", "unknown") { stop("bad backdrop accepted") }
    if not valid_setting("background", "/pictures/my photo.jpg") or not valid_setting("background", "") { stop("valid backdrop refused") }
    if before != content(s) { stop("invalid entry changed the settings") }
    if mode_ == "full" {
        # Fill the last byte. A larger replacement must preserve the old value.
        pad = bytes(16384 - s[D_LONG] - 5)
        for i in 0 .. len(pad) { pad[i] = 'x' }
        if set_(s, "pad", pad) != 1 or s[D_LONG] != 16384 { stop("exact fit refused") }
        before = content(s)
        if set_(s, "saver", "15") { stop("oversized replacement accepted") }
        if content(s) != before { stop("overflow discarded an existing setting") }
        if set_(s, "x", "") or content(s) != before { stop("append on full settings changed data") }
        if set_(s, "saver", "1") != 1 or get_(s, "saver") != "1" { stop("same size replacement failed") }
    } else {
        result = save_setting(s, "saver", "15")
        if mode_ == "refused" {
            if kind(result) != 0 { stop("write refusal reported success") }
            if before != content(s) { stop("write refusal changed the live preferences") }
        } else {
            if result != 1 or get_(s, "saver") != "15" { stop("write not applied") }
            if get_(s, "theme") != "dark" { stop("unrelated setting changed") }
        }
    }
    put("ok")
}
'''


# One change per disposable source copy. Require the intended failure, so an
# unrelated compile error or process failure cannot count as detecting a fault.
FAULTS = {
    "screen": [
        ("", "idle_time(s) < delay", "idle_time(s) <= delay", "idle deadline lost"),
        ("", "if num(s, N_SAVER) { return 0 }", "", "redraw exposed"),
        ("", "if blanked or wake_keys(s) {", "if blanked {", "wake key escaped"),
        ("", "if num(s, N_WAKE_BUTTONS) or wake_keys(s) { return 0 }", "", "blanked while wake input"),
        ("", "put_num(s, N_WAKE_BUTTONS, buttons)\n    wake_screen(s)", "wake_screen(s)", "wake click escaped"),
        ("", "return x != num(s, N_X) or y != num(s, N_Y)", "return 1", "idle deadline lost"),
    ],
    "desk": [
        ("queued", 'if kind(last) == 2 and last == "dark"', "if s[D_NIGHT]", "lost a queued toggle"),
        ("menu", "if i == 0 { return -1 }", "if i == 0 { return 0 }", "reverse focus lost"),
        ("full", "if s[D_LONG] - (n + 1 - at) + len(name) + len(v) + 2 > len(d) { return 0 }", "", "overflow discarded"),
        ("refused", "s[D_SETS] = old", "", "write refusal changed"),
        ("idle absent lock", "if kind(locked) == 1 and locked == 1", "if locked == 1", "one side of this comparison is nil"),
        ("idle protected", "if kind(locked) == 1 and locked == 1 { return 0 }", "", "b'ILBok'"),
    ],
}


def exercise(humboldt, folder, program, source, driver, cases, faults=False):
    path = folder / "driver.txt"
    # Load the real program as a library so only functions reached by the
    # driver count against Humboldt's limit on string constants.
    (folder / "subject.txt").write_text(replace_once(source, "fn main(", "fn _entry("))
    path.write_text("use subject\n" + driver)
    files = folder / "files"
    for case, expected in cases.items():
        (files / "clock").write_text("10000000000")
        (files / "case").write_text(case)
        if case in ("saved", "queued"):
            (files / "settings").mkdir(exist_ok=True)
        destination = folder / "missing_parent" if case == "refused" else files
        destination.mkdir(exist_ok=True)
        args = [humboldt, "run", path] + (["=" + case] if case else [])
        result = subprocess.run(args + ["--read", files, "--write", destination, "--allow", "functions",
                                        "--allow", "log", "--allow", "time", "--allow", "random"],
                                capture_output=True, timeout=30)
        if result.returncode or result.stdout != expected + b"ok":
            raise AssertionError(f"{program} {case} expected {expected + b'ok'!r}, got {result.stdout!r}\n"
                                 f"{result.stderr.decode(errors='replace')}")
        if case == "saved" and (files / "settings/desk").read_bytes() != b"theme\0dark\0saver\x0015\0":
            raise SystemExit("Wrong preference bytes on disk")
        print("PASS", program, case or "idle, redraw, wake, 256 key codes, repeat, buttons and wheel")
    if faults:
        for case, old, new, reason in FAULTS[program]:
            altered = replace_once(source, old, new)
            try:
                exercise(humboldt, folder, program, altered, driver, {case: cases[case]})
            except AssertionError as failure:
                detail = str(failure)
                if reason not in detail or ("stopped at offset" not in detail and f"got {reason}" not in detail):
                    raise
                print("CAUGHT", program, case or reason, "at", old.splitlines()[0])
            else:
                raise AssertionError(f"Missed fault in {program} at {old!r}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("humboldt", type=Path, nargs="?",
                        default=os.environ.get("HUMBOLDT", ROOT.parent / "humboldt" / "humboldt"))
    parser.add_argument("--faults", action="store_true", help="also require detection of deliberately broken copies")
    args = parser.parse_args()
    h = args.humboldt.resolve()
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        files = folder / "files"
        files.mkdir()
        for lib in (ROOT / "lib").glob("*.txt"):
            shutil.copyfile(lib, folder / lib.name)
        os_lib = folder / "os.txt"
        io = os_lib.read_text()
        io = re.sub(r"(?m)^fn reply\(m, v\) .*", "fn reply(m, v) { return v }", io)
        io = re.sub(r"(?m)^fn ask\(to, a, b, c\) .*", ASK, io)
        io = re.sub(r"(?m)^fn now\(\) .*", 'fn now() { return number(read("clock")) }', io)
        os_lib.write_text(io)
        draw = folder / "draw.txt"
        draw.write_text(replace_once(draw.read_text(), 'host(5, "draw_fill", c[C_BUF], for_hall(c, b, colour))', FILL))
        screen = (ROOT / "programs/screen.txt").read_text()
        desk = replace_once((ROOT / "programs/desk.txt").read_text(), '"/settings/desk"', '"settings/desk"')
        numbers = re.search(r"s\[S_N\] = (bytes\(\d+\))", screen)
        if numbers is None:
            raise ValueError("Cannot find the screen state allocation")
        # The switcher stores traversal state after the original window list.
        order = re.search(r"s\[S_ORDER\] = (bytes\(\d+\))", screen)
        if order is None:
            raise ValueError("Cannot find the window order allocation")
        driver = SCREEN.replace("SCREEN_NUMBERS", numbers[1]).replace("SCREEN_ORDER", order[1])
        if "s[S_USER] = new_session()" in screen:
            # Use the merged account implementation's own initial state. The
            # lock-mode check covers saver refusal, not password verification.
            driver = replace_once(driver, "    s[S_WIN] = bytes(32 * WIN)",
                                  "    s[S_USER] = new_session()\n    s[S_WIN] = bytes(32 * WIN)")
            driver = replace_once(driver, "    timing()", """    timing()
    s = fixture()
    s[S_USER][U_MODE] = 6
    if saver_start(s, 0) { stop("preview over a locked session") }""")
        exercise(h, folder, "screen", screen, driver, {"": b""}, args.faults)
        exercise(h, folder, "desk", desk, DESK, {
            "menu": b"", "cancel": b"", "full": b"", "refused": b"", "queued": b"DL" * 7 + b"D", "saved": b"",
            "idle unavailable": b"I", "idle pending": b"I", "idle live": b"ILB",
            "idle absent lock": b"ILB", "idle protected": b"IL",
        }, args.faults)


if __name__ == "__main__":
    main()
