"""Replay desk exit warnings in Humboldt. Run python3 tests/brand/exit_notice.py [HUMBOLDT].

Use the actual exit and notification functions. The host supplies one unsaved
window, a controlled clock and inert drawing calls. A power request fails the test.
"""
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[2]

HOST = r'''
const CLOCK_ = 100
const SECOND = 1000000000
const G_C = 0
const G_WINDOW = 1
const G_WIDE = 2
const G_HIGH = 3
const C_SIZE = 0
const C_BUF = 1
const SCREEN = 2
const PLACE = 3
const ASKCLOSE = 1
const CLOSE = 4
const SANS = 0
const T_NIGHT = 0
const T_SNOW = 1
const BARE = 1
const ABOVE = 2
const ROUND_ = 4
fn list_windows(s) { s[D_WINDOWS][2047] = 1 }
fn power_(a, b, c) { stop("unexpected power request") }
fn ask(to, a, b, c) { return 1 }
fn drop(b) {}
fn face(g, f) {}
fn clear(g) {}
fn fill(c, b, x) {}
fn centred(c, b, t, x) {}
fn flowing(g, b, t, x) {}
fn show(g) {}
fn tint(g, i) { return 0 }
fn before(t, i) { return i - 1 }
fn width(c, t) { return 400 }
fn smaller(a, b) { if a < b { return a } return b }
fn larger(a, b) { if a > b { return a } return b }
fn lines_of(c, t, w) { return 1 }
fn box(x, y, w, h) { return 0 }
fn ui_at(t, b, flags) {
    g = list(4)
    g[G_C] = list(2)
    g[G_WINDOW] = 1
    g[G_WIDE] = 1024
    return g
}
fn fixture_() {
    s = list(101)
    s[CLOCK_] = 10 * SECOND
    s[D_BAR] = ui_at("", 0, 0)
    s[D_WINDOWS] = bytes(2048)
    paste(s[D_WINDOWS], 8, "Note")
    s[D_LEAVES] = 0
    s[D_UNTIL] = 0
    s[D_NOTEEND] = 0
    return s
}
fn armed_(s, phase) {
    if s[D_LEAVES] != phase or kind(s[D_NOTE]) != 3 { stop("missing exit warning") }
    if s[D_NOTEEND] != s[D_UNTIL] or s[D_UNTIL] <= s[CLOCK_] { stop("wrong warning deadline") }
}
fn pending_(phase) {
    s = fixture_()
    notify(s, "Ordinary notice")
    if phase == 8 { leave(s, 1) } else {
        how = phase - 5
        # For sign out the unsaved-window warning replaces the first prompt.
        if how == 1 { leave(s, 1) armed_(s, 8) }
        leave(s, how)
        if s[D_LEAVES] != how + 1 { stop("windows were not asked to close") }
        s[CLOCK_] = s[D_UNTIL]
        leaving(s)
    }
    armed_(s, phase)
    return s
}
fn main(mode) {
    for phase in 5 .. 9 {
        if not HAS_SIGN_OUT and (phase == 6 or phase == 8) { continue }
        s = pending_(phase)
        if mode == "dismiss" or mode == "replace" {
            if mode == "dismiss" {
                note_off(s)
                if kind(s[D_NOTE]) != 0 or s[D_NOTEEND] != 0 { stop("notice not dismissed") }
            } else {
                notify(s, "A different message")
                if kind(s[D_NOTE]) != 3 or s[D_NOTEEND] <= s[CLOCK_] { stop("replacement lost") }
            }
            if s[D_LEAVES] != 0 or s[D_UNTIL] != 0 { stop("hidden warning remains armed") }
            # The next click must start over instead of discarding the document.
            if phase == 8 or phase == 6 { leave(s, 1) armed_(s, 8) }
            else { leave(s, phase - 5) if s[D_LEAVES] != phase - 4 { stop("did not restart close") } }
        }
        if mode == "expired" {
            # The timer may fire just after a click at the deadline.
            s[CLOCK_] = s[D_UNTIL]
            if phase == 8 or phase == 6 { leave(s, 1) armed_(s, 8) }
            else { leave(s, phase - 5) if s[D_LEAVES] != phase - 4 { stop("expired confirmation") } }
        }
        if mode == "unrelated" {
            s[D_NOTEEND] = s[D_UNTIL] - 1
            old = s[D_UNTIL]
            note_off(s)
            if s[D_LEAVES] != phase or s[D_UNTIL] != old { stop("unrelated notice cancelled exit") }
        }
        if mode == "switch" and (phase == 5 or phase == 7) {
            # The new 15s prompt ends exactly when the old 20s warning would.
            s[CLOCK_] = s[CLOCK_] + 5 * SECOND
            leave(s, 1)
            armed_(s, 8)
        }
    }
    for phase in 1 .. 4 {
        s = fixture_()
        notify(s, "Ordinary notice")
        s[D_LEAVES] = phase
        s[D_UNTIL] = s[D_NOTEEND]
        note_off(s)
        if s[D_LEAVES] != phase or not s[D_UNTIL] { stop("close request cancelled too early") }
    }
    return "ok"
}
'''


def replay(desk, sign_out):
    names = "HIGH|D_BAR|D_WINDOWS|D_CARD|D_NOTE|D_NOTEEND|D_LEAVES|D_UNTIL"
    parts = re.findall(rf"(?m)^const (?:{names}) = .*", desk)
    for name in ("leave", "leaving", "notify", "note_off"):
        body = re.search(rf"(?ms)^fn {name}\(.*?^}}", desk)
        if not body:
            raise ValueError(f"Missing desk function {name}")
        parts.append(body[0].replace("now()", "s[CLOCK_]").replace("host(", "power_("))
    return f"const HAS_SIGN_OUT = {int(sign_out)}\n" + "\n".join(parts) + HOST


def main():
    compiler = sys.argv[1] if len(sys.argv) > 1 else os.getenv("HUMBOLDT", ROOT.parent / "humboldt/humboldt")
    with tempfile.TemporaryDirectory() as tmp:
        driver = Path(tmp) / "exit.txt"
        binary = driver.with_suffix(".hb")
        desk = (ROOT / "programs/desk.txt").read_text()
        sign_out = "s[D_LEAVES] = 8" in desk
        driver.write_text(replay(desk, sign_out))
        subprocess.run([compiler, "make", driver, binary], check=True, timeout=20)
        failures = []
        cases = ["dismiss", "replace", "expired", "unrelated"]
        if sign_out:
            cases.append("switch")
        for case in cases:
            run = subprocess.run([compiler, "run", binary, "=" + case], timeout=20,
                                 capture_output=True, text=True)
            if run.returncode or run.stdout.strip() != "ok":
                failures.append(f"{case} failed {(run.stderr or run.stdout).strip()}")
        if failures:
            raise SystemExit("\n".join(failures))
    phases = "5/6/7/8" if sign_out else "5/7 (no sign out)"
    print(f"Desk exit warning phases {phases} passed {', '.join(cases)}.")


if __name__ == "__main__":
    main()
