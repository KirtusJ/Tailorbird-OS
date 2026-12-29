#!/usr/bin/env python3
"""Run the actual Shop app functions with controlled inputs, without a VM.

    python3 tests/shop_apps.py ../humboldt/humboldt

Window and desktop IPC are outside this test. tests/shop.py covers guest launch.
Only the temporary Tally file-service fixture substitutes IPC responses.
"""
from fractions import Fraction as F
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
H = Path(sys.argv[1]).resolve()
M = 10**6
KEYS = '''
fn event(g, scan, char, mods) {
    take(g, E_KEY | scan << 8 | char << 16 | mods << 48)
}
'''


def exercise(work, app, driver, cases, *, read=None, write=None):
    source = (ROOT / "store" / app / "main.txt").read_text()
    code = source.replace("fn main()", "fn window_main()", 1) + "\n" + driver
    test = work / f"{app}_test.txt"
    test.write_text(code)
    cmd = [H, "serve", test, "--allow", "functions", "--allow", "time"]
    if read:
        cmd.extend(["--read", read, "--write", write or read])
    r = subprocess.run(cmd, capture_output=True, input="".join(t + "\n" for t in cases).encode("utf8"))
    if r.returncode or r.stderr:
        raise RuntimeError(r.stderr)
    results = r.stdout.decode("utf8").splitlines()
    for text, actual in zip(cases, results, strict=True):
        if cases[text] != actual:
            raise ValueError(f"{app} {text!r} returned {actual!r}, expected {cases[text]!r}")


def focus(work):
    cases = {}
    for i, minutes in enumerate((1, 5, 10, 25, 45)):
        duration = minutes * 60
        cases[str(i)] = f"{duration} {duration - 12} 0 1 0 1 0 {duration}"
    exercise(work, "focus", '''
fn main(i) {
    s = list(4)
    s[FINISHED] = 0
    choose_minutes(s, number(i))
    t = s[DURATION]
    start_or_pause(s, SECOND)
    start_or_pause(s, 13 * SECOND)
    put(decimal(t / SECOND), " ", decimal(left_of(s, t + SECOND) / SECOND))
    start_or_pause(s, 30 * SECOND)
    end = t + 18 * SECOND
    put(" ", decimal(expired(s, end - 1)), " ", decimal(expired(s, end)))
    put(" ", decimal(expired(s, end + 1)), " ", decimal(s[FINISHED]))
    put(" ", decimal(left_of(s, end)), " ")
    start_or_pause(s, end)
    put(decimal(left_of(s, end) / SECOND), "\\n")
}
''', cases)
    exercise(work, "focus", KEYS + r'''
fn main(cmd) {
    s = list(4)
    choose_minutes(s, 0)
    g = list(25)
    event(g, K_LEFT, 0, 0) timer_keys(g, s, SECOND)
    put(decimal(preset(s)), " ")
    event(g, K_RIGHT, 0, 0) timer_keys(g, s, SECOND)
    event(g, 57, ' ', 0) timer_keys(g, s, SECOND)
    event(g, 57, ' ', CTRL) timer_keys(g, s, 2 * SECOND)
    event(g, K_LEFT, 0, SUPER) timer_keys(g, s, 3 * SECOND)
    event(g, 57, ' ', 0) timer_keys(g, s, 5 * SECOND)
    put(decimal(preset(s)), " ", decimal(left_of(s, 7 * SECOND) / SECOND), " ")
    event(g, 19, 'r', 0) timer_keys(g, s, 8 * SECOND)
    put(decimal(left_of(s, 9 * SECOND) / SECOND), "\n")
}
''', {"keys": "4 0 56 60"})


def conversions(work):
    # International inch and avoirdupois pound (NBS LC 1033). US gallon is
    # 231 cubic inches (NIST Handbook 44), imperial gallon 4.54609 L (SP 811 B.8).
    inch, pound = F("0.0254"), F("453.59237")
    groups = ((1, 1000, F("0.01"), inch, 12 * inch, 36 * inch, 63360 * inch),
              (1, 1000, pound / 16, pound),
              (1, F("0.001"), 231 * inch**3 * 1000, F("4.54609")),
              (1, F(5, 9), 1))
    offsets = {16: F(32), 17: F("273.15")}
    cases = {}
    start = 0
    for group in groups:
        for a, src in enumerate(group, start):
            for b, dst in enumerate(group, start):
                for t in ("0", "1", "-1", "0.000001", "-0.000001", "12,5", "-40",
                          "273.15", "999999.999999", "-1000000", "1000000"):
                    x = F(t.replace(",", "."))
                    y = (x - offsets.get(a, 0)) * src / dst + offsets.get(b, 0)
                    n = int(abs(y) * M + F(1, 2))
                    value = f"{n // M}.{n % M:06d}".rstrip("0").rstrip(".")
                    cases[f"{a} {b} {t}"] = ("-" if n and y < 0 else "") + value
        start += len(group)
    for t in ("", "-", ".", "-.", ",", "1.2.3", "zero", "1e6", "1.0000001",
              "-1000000.000001", "1000001", "999999999999999999"):
        cases["0 0 " + t] = "invalid"
    exercise(work, "convert", '''
fn main(t) {
    i = find(t, ' ', 0)
    j = find(t, ' ', i + 1)
    v = millionths(t[j + 1 : len(t)])
    if kind(v) == 0 { return "invalid\\n" }
    return join(shown(turned(v, number(t), number(t[i + 1 : j]))), "\\n")
}
''', cases)
    # Run the normal text editor after the app's shortcuts. Selection replacement,
    # left/right movement and typed digits must still work in every category.
    exercise(work, "convert", KEYS + r'''
fn edited(g, s) { unit_keys(g, s) line_keys(g, s[2]) }
fn main(cmd) {
    s = list(3)
    category(s, number(cmd))
    s[2] = line_of("1", 18)
    s[2][L_FROM] = 0
    g = list(25)
    event(g, K_UP, 0, 0) edited(g, s)
    put(decimal(s[1]), " ")
    event(g, K_DOWN, 0, 0) edited(g, s)
    put(decimal(s[1]), " ")
    event(g, 3, '2', 0) edited(g, s)
    event(g, K_LEFT, 0, 0) edited(g, s)
    event(g, K_TAB, 9, 0) edited(g, s)
    put(decimal(s[1]), " ")
    event(g, K_TAB, 9, SHIFT) edited(g, s)
    event(g, K_TAB, 9, ALT) edited(g, s)
    event(g, K_DOWN, 0, CTRL) edited(g, s)
    event(g, 12, '-', 0) edited(g, s)
    event(g, K_RIGHT, 0, 0) edited(g, s)
    event(g, 52, '.', 0) edited(g, s)
    event(g, 6, '5', 0) edited(g, s)
    put(decimal(s[1]), " ", line_text(s[2]), "\n")
}
''', {"0": "6 0 7 0 -2.5", "1": "10 7 11 7 -2.5",
      "2": "14 11 15 11 -2.5", "3": "17 15 0 15 -2.5"})
    return len(cases)


def tally(work):
    # Only list and storage status are simulated. read() and write() use real
    # temporary folders. A directory in place of the file makes writes fail.
    os_lib = work / "os.txt"
    fake = '''fn ask(to, a, b, c) {
    if to == FILES | LIST << 8 { return "" }
    if to == FILES | SPACE << 8 { b = bytes(17) b[16] = 1 return b }
    return nil
}'''
    os_lib.write_text(re.sub(r"^fn ask\(.*$", fake, os_lib.read_text(), flags=re.M))
    own = work / "private"
    own.mkdir()
    refused = work / "refused"
    (refused / "count.txt").mkdir(parents=True)
    path = own / "count.txt"
    driver = '''
fn main(cmd) {
    s = list(4)
    load_count(s)
    if kind(s[LAST_READ]) != 2 { return "unreadable\\n" }
    if cmd == "change" { write("count.txt", "7") }
    ok = change(s, s[COUNT_NOW] + 1, 0)
    if cmd == "undo" { ok = change(s, s[UNDO_TO], 1) }
    return join(decimal(ok), " ", decimal(s[COUNT_NOW]), "\\n")
}
'''
    exercise(work, "tally", driver, {"start": "1 1"}, read=own)
    exercise(work, "tally", driver, {"undo": "1 1", "change": "0 7"}, read=own)
    exercise(work, "tally", driver, {"refuse": "0 7"}, read=own, write=refused)
    exercise(work, "tally", KEYS + r'''
fn main(cmd) {
    s = list(4)
    load_count(s)
    g = list(25)
    event(g, 57, ' ', 0) count_keys(g, s)
    event(g, 57, ' ', CTRL) count_keys(g, s)
    event(g, K_DOWN, 0, SUPER) count_keys(g, s)
    put(decimal(s[COUNT_NOW]), " ")
    event(g, K_DOWN, 0, 0) count_keys(g, s)
    put(decimal(s[COUNT_NOW]), " ")
    event(g, 19, 'r', CTRL) count_keys(g, s)
    put(decimal(s[COUNT_NOW]), " ")
    event(g, 44, 'z', CTRL) count_keys(g, s)
    event(g, 44, 'z', CTRL) count_keys(g, s)
    put(decimal(s[COUNT_NOW]), " ", read("count.txt"), "\n")
}
''', {"keys": "8 7 0 7 7"}, read=own)
    for content, expected in (("-1", "1 0"), ("999999999", "0 999999999"),
                              ("", "unreadable"), ("7.5", "unreadable"),
                              ("999999999999999999999999", "unreadable")):
        path.write_text(content)
        exercise(work, "tally", driver, {"read": expected}, read=own)
        if path.read_text() != ("0" if content == "-1" else content):
            raise ValueError("Unexpected saved count")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        for lib in (ROOT / "lib").glob("*.txt"):
            shutil.copy(lib, work)
        focus(work)
        total = conversions(work)
        tally(work)
    print(f"PASS 5 timer presets, {total} conversion inputs, saved count, undo, stale and refused writes")
    print("PASS keyboard controls, shortcut modifiers and number editing across four categories")
