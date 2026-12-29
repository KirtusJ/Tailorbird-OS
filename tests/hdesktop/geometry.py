#!/usr/bin/env python3
"""Offline geometry checks. Run python3 tests/hdesktop/geometry.py in the OS tree.

Use the working screen and drawing functions with the host Humboldt runtime.
The Python judge expects screen-space rectangles, including the one-pixel
frame for a half window. This does not test rendering or keyboard dispatch.
"""
import os
from pathlib import Path
import re
import struct
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
HUMBOLDT = Path(os.environ.get("HUMBOLDT", ROOT.parent / "Humboldt/humboldt")).resolve()

# Physical pixels, requested and expected initial scale, requested and
# expected new scale. Quarters, with zero requesting automatic sizing.
CASES = [
    (1280, 720, 0, 4, 3, 3),
    (1920, 1080, 0, 4, 6, 6),
    (2560, 1440, 0, 6, 4, 4),
    (1365, 767, 0, 4, 3, 3),
    (1919, 1079, 0, 4, 5, 5),
    (2559, 1439, 0, 6, 7, 7),
    (3840, 2160, 0, 8, 12, 12),
    (1280, 720, 12, 4, 3, 3),
    (1024, 600, 0, 3, 4, 3),
]


def select(path, functions="", constants=""):
    source = (ROOT / path).read_text(encoding="utf-8")
    parts = []
    for name in constants.split():
        matches = re.findall(rf"^const {name} = .*", source, re.M)
        if len(matches) != 1:
            raise ValueError(f"expected one {name} constant in {path}")
        parts.extend(matches)
    for name in functions.split():
        matches = re.findall(rf"^fn {name}\([^\n]*?(?:\}}[^\n]*$|\n.*?^\}}[^\n]*$)", source, re.S | re.M)
        if len(matches) != 1:
            raise ValueError(f"expected one {name} function in {path}")
        parts.extend(matches)
    return "\n".join(parts) + "\n"


def driver():
    return (select("programs/desk.txt", constants="HIGH")
            + select("lib/draw.txt", "box bx by bw bh inner larger smaller", "C_SIZE")
            + select("lib/screen.txt", constants="BARE ABOVE FIXED POPUP ROUND_ T_PAPER E_THEME "
                     "E_SIZE HIDE RAISE LARGE ASKCLOSE TELL E_CLOSE E_TOLD")
            + select("programs/screen.txt",
                     "num put_num u bar fitting_scale largest_scale scale rescaled scaled_box "
                     "wbox flags hidden body outer paper_on somewhere place_window on_screen "
                     "resize usable enlarge maximize snap half up_down",
                     "S_WIN S_N S_CANVAS S_SHEETS WIN W_USED W_FLAGS W_BOX W_STATE W_OLD W_ROWS "
                     "N_SCALE N_HIGH N_WIDE N_FLASH N_DRAGY N_X N_Y N_FOCUS")
            + (HERE / "geometry.txt").read_text(encoding="utf-8"))


def check(case, output):
    w, h, _, scale, _, new = case
    got = {}
    for line in output.splitlines():
        key, *values = line.split()
        if key in got:
            raise ValueError(f"duplicate result for {key}")
        got[key] = tuple(map(int, values))

    def normal(k):
        return 40 * k, 40 * k, 120 * k, 72 * k

    def full(k):
        top = 8 * k + (34 * k + 2) // 4
        return 0, top, w, h - top

    def tiled(k, right):
        # The two frames must share a boundary and cover the usable area.
        split = w // 2
        return (split if right else 0), 8 * k, (w - split if right else split), h - 8 * k

    expected = {
        "scale": (scale,), "usable": (0, 8 * scale, w, h - 8 * scale),
        "hidden_bar": (0, 0, w, h), "bare": (0, 0, w, h),
        "large_open": full(scale), "inside": normal(scale), "left": tiled(scale, False), "right": tiled(scale, True),
        "restore": normal(scale), "top": full(scale), "restore_top": normal(scale),
        "fixed": normal(scale), "key_left": tiled(scale, False), "up": full(scale),
        "up_again": full(scale), "down": normal(scale), "restored_hidden": (0,), "minimized": (1,),
        "new_scale": (new,), "scaled_left": tiled(new, False), "scaled_right": tiled(new, True),
        "scaled_full": full(new), "from_left": normal(new), "from_right": normal(new),
        "from_full": normal(new), "late_left": tiled(scale, False),
        "late_right": tiled(scale, True), "late_full": full(scale),
    }
    for name in ("oversize", "left_limit", "right_limit", "new"):
        x, y, width, height = got.pop(name)
        if name == "oversize" and y + height > h:
            yield f"{name} extends {y + height - h} pixels past the display"
        if name == "new":
            _, _, width, height = normal(scale)
            if x < 0 or x + width > w or y + height > h:
                yield f"new window outside display at {(x, y)}"
        if not (50 - width <= x <= w - 50 and full(scale)[1] <= y <= h - 10
                and 0 < width <= w and 0 < height <= h):
            yield f"{name} unreachable or oversized {(x, y, width, height)}"
    for name in sorted(expected.keys() | got.keys()):
        if got.get(name) != expected.get(name):
            yield f"{name} expected {expected.get(name)}, got {got.get(name)}"


def main():
    with tempfile.TemporaryDirectory() as directory:
        src = Path(directory) / "geometry.txt"
        src.write_text(driver(), encoding="utf-8")
        data = src.with_name("cases")
        data.write_bytes(b"".join(struct.pack("<HHBB", w, h, k, target)
                                  for w, h, k, _, target, _ in CASES))
        result = subprocess.run([HUMBOLDT, "run", src, data], capture_output=True,
                                text=True, timeout=30, stdin=subprocess.DEVNULL)
        if result.returncode:
            raise SystemExit(result.stdout + result.stderr)
    preamble, *rows = result.stdout.split("case\n")
    if preamble or len(rows) != len(CASES):
        raise SystemExit(f"incomplete geometry output: {result.stdout!r}")
    failures = []
    for case, row in zip(CASES, rows):
        w, h, requested, initial, _, final = case
        label = f"{w}x{h}, request {requested or 'auto'}, {initial * 25}% to {final * 25}%"
        failures.extend(f"{label}: {error}" for error in check(case, row))
    if failures:
        raise SystemExit("\n".join(failures))
    print(f"Window geometry PASS, {len(rows)} display and scale combinations")


if __name__ == "__main__":
    main()
