#!/usr/bin/env python3
"""Run from the OS tree with python3 tests/monitor/run.py ../humboldt/humboldt.

Extract Task Manager logic and library helpers for an in-memory listing.
The process list, clock, core count, rendering and stop requests are simulated.
No GUI, guest, network or process control is required.
"""
import difflib
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
EXE = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("HUMBOLDT", ROOT.parent / "humboldt/humboldt")
CHECKS = """empty end bottom home top page-down page-up all-rows scrolled-away sparse initial no-match
app stale core startup service devices disk ended released absent receiver monitor status storage_status backdrop installer
ask cancel changed-row other-token replaced finished ready stop:831 cleared stop:320 declined first-sample cpu new-token resampled
wheel draw-last hit-last click-ask repeated-click delete repeat-delete focus resize
tab back invalid-list wide-buttons narrow-buttons narrow stop:382 confirmed""".split()


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"Expected one occurrence of {old!r}, found {text.count(old)}")
    return text.replace(old, new)


def test_source():
    def section(path, pattern):
        source = (ROOT / (path + ".txt")).read_text(encoding="utf8")
        return "\n".join(re.findall(pattern, source, flags=re.MULTILINE)) + "\n"

    def functions(path, names):
        # Include a complete top-level function, either inline or closing at column zero.
        pattern = r"^fn (?:%s)\([^\n]*?(?:\}[^\n]*$|\n[\s\S]*?^\}[^\n]*$)"
        return section(path, pattern % "|".join(names.split()))

    text = "use words\n"
    text += section("lib/os", r"^const (?:L_\w+|SECOND|SERVES|DEVICES|DISK) = .*")
    text += section("lib/os", r"^fn (?:row_in|called)\(.*")
    text += section("lib/screen", r"^const (?:K_\w+|E_\w+|T_\w+|SHIFT|CTRL|SUPER|ALT) = .*")
    text += section("lib/gui", r"^const (?:G_\w+|SANS|BOLD) = .*")
    text += functions("lib/draw", "box bx by bw bh xy within larger smaller mix inner common")
    text += functions("lib/gui", "key again hot pressed held clicked wheel scroll button button_ choice chosen")
    text += section("programs/monitor", r"^const S_.*")
    monitor = (ROOT / "programs/monitor.txt").read_text(encoding="utf8")
    text += monitor[monitor.index("fn task_state("):monitor.index("fn memory(")]
    text = replace_once(text, "t = listing()", "t = g[25]")
    text = replace_once(text, "s[S_WHEN] = now()", "s[S_WHEN] = SECOND")
    text = replace_once(text, "    n = now()\n", "    n = s[S_WHEN] + SECOND\n")
    text = replace_once(text, "host(5, 20, 11)", "2")
    text = replace_once(text, "host(5, 8, id)", "note_stop(id)")
    return text


def run(program, title, body, failed=(), extra_stop_before=None):
    program.write_text(body + "\n" + (HERE / "checks.txt").read_text(encoding="utf8"), encoding="utf8")
    result = subprocess.run([EXE, "run", program], stdin=subprocess.DEVNULL, capture_output=True,
                            text=True, timeout=40)
    # Only expected requests with complete tokens may appear, in the specified order.
    expected = []
    for check in CHECKS:
        name, _, value = check.partition(":")
        if name == extra_stop_before:
            expected.append("stop 575\n")
        expected.append(f"{name} {value or int(name not in failed)}\n")
    if result.returncode or result.stdout != "".join(expected):
        diff = difflib.unified_diff(expected, result.stdout.splitlines(True), "expected", "observed")
        raise SystemExit(f"{title} failed ({result.returncode})\n{result.stderr}{''.join(diff)}")
    print(title, "passed", *failed, flush=True)


def main():
    with tempfile.TemporaryDirectory() as directory:
        scratch = Path(directory)
        shutil.copyfile(ROOT / "lib/words.txt", scratch / "words.txt")
        program = scratch / "monitor.txt"
        source = test_source()
        run(program, f"Task Manager ({len(CHECKS)} observations)", source)
        # An unrelated failure, crash or compiler error cannot pass these controls.
        for guard, failures in [
            (" or id != get8(s[S_TOKENS], p * 8)", ["new-token"]),
            (" or get8(r, L_PARENT) <= 1", ["startup"]),
            (" and x != 5", ["ended", "finished"]),
            (" and name != \"installer\"", ["installer"]),
            (" | DEVICES", ["devices"]),
            (" or index >= s[S_AT] + rows", ["scrolled-away"]),
            ("g[G_EVENT] == E_FOCUS or ", ["focus"]),
            (" or g[G_EVENT] == E_SIZE", ["resize"]),
            (" + wheel(g, b) * 3", ["wheel"]),
        ]:
            if not set(failures) <= set(CHECKS):
                raise ValueError("Unknown expected failure")
            run(program, "Omission control", replace_once(source, guard, ""), failures)
        run(program, "Reserved slot control",
            replace_once(source, "for p in 1 .. 127", "for p in 1 .. 128"), ["end", "bottom"])
        run(program, "Two-pixel overlap control",
            replace_once(source, "x = w - 260", "x = w - 248"), ["wide-buttons"])
        run(program, "Wrong confirmation control",
            replace_once(source, "if asked != id", "if asked == 0"), ["other-token"], "other-token")
        run(program, "Stale selection control",
            replace_once(source, "get8(r, L_TOKEN) != id or ", ""), ["stale"], "replaced")


if __name__ == "__main__":
    main()
