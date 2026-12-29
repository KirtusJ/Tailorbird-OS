#!/usr/bin/env python3
"""Check the real Print to PDF Open and Save handlers with simulated service replies.

Run HUMBOLDT=/path/to/humboldt python3 tests/printpdf/choices.py. The trace
records each read, create and readback. No host write permission is granted.
"""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
H = os.environ.get("HUMBOLDT", str(ROOT.parent / "humboldt" / "humboldt"))

DRIVER = r'''
fn test_ask(to, a, b, c) {
    mode = read("case")
    if to == DESK | CHOOSE << 8 {
        if a == 0 {
            if b != "" { stop("wrong Open suggestion") }
            if mode == "cancel-open" { return nil }
            return "/notes/jnote.txt"
        }
        if a != 3 or b != "jnote.pdf" { stop("wrong Save mode or suggestion") }
        if mode == "cancel-save" { return nil }
        if mode == "external" { return "/disks/other/test.pdf" }
        if mode == "sibling" { return "/notes-other/a.pdf" }
        if mode == "parent" { return "/notes/../test.pdf" }
        if mode == "dot" { return "/notes/./a.pdf" }
        if mode == "slash" { return "/notes//a.pdf" }
        if mode == "suffix" { return "/notes/a.pdf.txt" }
        if mode == "long" { return "/notes/file5678912345678912345678912345678912345678912345678912345678.pdf" }
        if mode == "short" { return "/notes/.pdf" }
        return "/notes/jnote.pdf"
    }
    f = bytes(17)
    if to == FILES | FACTS << 8 {
        if a == "/notes/jnote.txt" {
            if mode == "unavailable" { return nil }
            if mode == "short-facts" { return f[0 : 12] }
            f[0] = A_FILE
            if mode == "folder" { f[0] = A_FOLDER }
            set8(f, 1, 6)
            if mode == "changed" { set8(f, 1, 7) }
            if mode == "oversize" { set8(f, 1, 65537) }
            if mode == "empty" { set8(f, 1, 0) }
            return f
        }
        if mode == "collision" { return f }
        return nil
    }
    if to == FILES | SPACE << 8 {
        if mode == "no-status" { return nil }
        if mode == "short-status" { return f[0 : 13] }
        set8(f, 0, 8192)
        set8(f, 8, 4096)
        f[16] = 1
        if mode == "memory" { f[16] = 0 }
        if mode == "read-only" { f[16] = 2 }
        if mode == "gone" { f[16] = 3 }
        if mode == "ambiguous" { f[16] = 4 }
        if mode == "unknown" { f[16] = 6 }
        if mode == "full" { set8(f, 8, 4095) }
        return f
    }
    if to != (FILES | CREATE_ONLY << 8) or a != "/notes/jnote.pdf" or b != pdf_make("hello!", 0) {
        stop("unexpected request or bytes")
    }
    put("create ")
    if mode == "refused" { return nil }
    if mode == "zero" { return 0 }
    if mode == "bad-reply" { return "1" }
    return 1
}
fn test_read(p) {
    mode = read("case")
    if p == "/notes/jnote.txt" {
        put("read ")
        if mode == "failed-read" { return nil }
        if mode == "bad-text" { return "hello\0" }
        return "hello!"
    }
    if p != "/notes/jnote.pdf" { stop("unexpected read") }
    put("verify ")
    if mode == "no-readback" { return nil }
    if mode == "mismatch" { return pdf_make("hello?", 0) }
    return pdf_make("hello!", 0)
}
fn main() {
    mode = read("case")
    s = list(9)
    s[P_A4] = 0
    s[P_INPUT] = "old"
    s[P_ROWS] = pdf_lines("old")
    s[P_NAME] = "/notes/old.txt"
    t = open_note(s)
    if mode == "cancel-open" {
        if s[P_NAME] != "/notes/old.txt" or s[P_INPUT] != "old" or s[P_ROWS][0] != "old" { stop("lost preview") }
        put(t)
        return 0
    }
    if kind(s[P_ROWS]) != 3 {
        if kind(s[P_INPUT]) != 0 or kind(s[P_NAME]) != 0 { stop("stale input") }
        put(t)
        return 0
    }
    if s[P_INPUT] != "hello!" or s[P_ROWS][0] != "hello!" { stop("stale preview") }
    put(save_pdf(s))
    if s[P_INPUT] != "hello!" or s[P_NAME] != "/notes/jnote.txt" { stop("changed source") }
    return 0
}
'''

# Each response must start with both the expected actions and a useful message.
CASES = {
    "success": "read create verify Saved and verified /notes/jnote.pdf",
    "cancel-save": "read Save cancelled",
    "cancel-open": "Open cancelled",
    "external sibling parent dot slash suffix long short": "read Choose a new name ending in .pdf",
    "unavailable short-facts folder": "File unavailable",
    "changed failed-read": "read The file changed",
    "oversize empty": "Choose a nonempty",
    "bad-text": "read Use UTF-8",
    "collision": "read That name is in use",
    "no-status short-status": "read Storage status unavailable",
    "memory ambiguous unknown": "read This session only keeps files in memory",
    "read-only": "read The disk is read-only",
    "gone": "read The disk is disconnected",
    "full": "read There is not enough room",
    "refused zero bad-reply": "read create The disk did not confirm",
    "no-readback mismatch": "read create verify The PDF could not be verified",
}


def main():
    app = (ROOT / "programs/printpdf.txt").read_text()
    app = app.replace("fn main()", "fn unused_window()")
    app = app.replace("ask(", "test_ask(").replace("read(p)", "test_read(p)")
    with tempfile.TemporaryDirectory() as folder:
        tmp = Path(folder)
        for library in (ROOT / "lib").glob("*.txt"):
            shutil.copy(library, tmp)
        (tmp / "driver.txt").write_text(app + DRIVER)
        subprocess.run([H, "make", tmp / "driver.txt", "--output", tmp / "driver.hb"], check=True)
        count = 0
        for group, expected in CASES.items():
            for mode in group.split():
                (tmp / "case").write_text(mode)
                result = subprocess.run(
                    [H, "run", tmp / "driver.hb", "--read", tmp, "--allow", "log", "--allow", "functions"],
                    capture_output=True, text=True, timeout=20,
                )
                if result.returncode or not result.stdout.startswith(expected):
                    raise SystemExit(f"{mode} expected {expected!r}, got {result.stdout!r} {result.stderr!r}")
                count += 1
    print(f"Print to PDF passed {count} Open and Save cases with simulated services.")


if __name__ == "__main__":
    main()
