"""Run python3 tests/brand/empty_picker.py [HUMBOLDT] to check an empty file picker.

The host runs lib/browse.txt unchanged. Fake the two folder listings, the time
zone preference and shared memory. No window or real files are opened.
"""
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[2]
DRIVER = r'''
use browse

fn key_in(g, b, k) {
    g[G_KEY] = k
    g[G_CHAR] = 0
    g[G_KEYS] = 0
    g[G_AGAIN] = 0
    return browse_keys(g, b, box(0, 0, 480, 300))
}

fn main(case_) {
    b = browser("/notes/empty")
    g = list(25)
    if b[B_COUNT] != 0 or b[B_CHOSEN] != -1 { stop("empty fixture") }
    k = K_ENTER
    if case_ == "Up" { k = K_UP }
    if case_ == "PageUp" { k = K_PAGEUP }
    if case_ == "Back" { k = K_BACK }
    if key_in(g, b, k) { stop("opened an empty row") }
    if b[B_CHOSEN] != -1 or b[B_AT] != 0 { stop("selected a nonexistent row") }
    if chosen_folder(b) or kind(chosen_name(b)) != 0 { stop("unexpected selection") }
    if case_ == "Back" {
        if browsed(b) != "/notes" or b[B_COUNT] != 1 or not g[G_AGAIN] { stop("did not return to parent") }
        if key_in(g, b, K_DOWN) or b[B_CHOSEN] != 0 { stop("cannot select real folder") }
        if not key_in(g, b, K_ENTER) or chosen_path(b) != "/notes/empty" { stop("cannot enter real folder") }
    } else {
        if browsed(b) != "/notes/empty" or key_in(g, b, K_ENTER) { stop("empty folder changed") }
    }
    return "ok"
}
'''

SERVICES = r'''
fn ask(to, a, b, c) {
    if to == DESK | GET << 8 { return "0" }
    if to != (FILES | LIST << 8) { stop("unexpected service") }
    if a == "/notes/empty" { return "" }
    if a != "/notes" { stop("unexpected folder") }
    entry = bytes(24)
    set2(entry, 0, 5)
    entry[2] = A_FOLDER
    paste(entry, 19, "empty")
    return entry
}
fn sheet(n) { return bytes(n) }
fn drop(s) { return 0 }
'''


def main():
    compiler = sys.argv[1] if len(sys.argv) > 1 else os.getenv("HUMBOLDT", ROOT.parent / "humboldt/humboldt")
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        for lib in ("browse", "gui", "screen", "draw", "files", "desk", "words"):
            shutil.copyfile(ROOT / "lib" / (lib + ".txt"), work / (lib + ".txt"))
        api = (ROOT / "lib/os.txt").read_text()
        api = re.sub(r"(?m)^fn (ask|sheet|drop)\(.*$", "", api)
        (work / "os.txt").write_text(api + SERVICES)
        driver = work / "picker.txt"
        driver.write_text(DRIVER)
        binary = work / "picker.hb"
        subprocess.run([compiler, "make", driver, binary], check=True, timeout=20)
        failed = []
        for case in ("Up", "PageUp", "Enter", "Back"):
            result = subprocess.run([compiler, "run", binary, "=" + case], timeout=20,
                                    capture_output=True, text=True)
            if result.returncode or result.stdout.strip() != "ok":
                failed.append(f"{case} failed {(result.stderr or result.stdout).strip()}")
        if failed:
            raise SystemExit("\n".join(failed))
    print("Empty picker passed Up, PageUp, Enter, Back and parent folder selection.")


if __name__ == "__main__":
    main()
