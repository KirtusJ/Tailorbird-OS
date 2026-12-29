"""Host-side keyboard regression. Use HUMBOLDT=/path/to/humboldt python3 tests/hdesktop/switching.py."""
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "tests/g6"))
from source import select

HUMBOLDT = os.environ.get("HUMBOLDT", ROOT.parent / "Humboldt/humboldt")
# The three normal windows start in activation order 7, 2, 14. System layers
# never participate. Releasing Alt starts a fresh most-recently-used order.
EXPECTED = """forward 2 7 14 2
reverse 7 2 14 7
switch direction 2 14 2 7
new gestures 2 14 2
single 14 14
closed 2 14
mouse 2 down up 7 2
restore 2 1 14 2
"""


def main():
    paths = ("lib/screen", "programs/screen")
    constants = "\n".join(line for path in paths
                          for line in (ROOT / (path + ".txt")).read_text().splitlines()
                          if line.startswith("const "))
    screen = (ROOT / "programs/screen.txt").read_text()
    size, = re.findall(r"s\[S_ORDER\] = bytes\(([^)]+)\)", screen)
    constants += f"\nconst ORDER_BYTES = {size}"
    extra = " end_switch" if "fn end_switch(" in screen else ""
    code = select("programs/screen", "num put_num flags hidden insert rank take_out focus "
                  "next_front place_window key another close press lift wbox" + extra)
    fixture = (HERE / "switching.txt").read_text()
    with tempfile.TemporaryDirectory() as tmp:
        case = Path(tmp) / "switching.txt"
        case.write_text(constants + "\n" + code + fixture)
        p = subprocess.run([HUMBOLDT, "run", case], capture_output=True, text=True,
                           stdin=subprocess.DEVNULL, timeout=20)
        if p.returncode or p.stdout != EXPECTED:
            raise SystemExit(f"Window switching failed ({p.returncode})\n"
                             f"Expected\n{EXPECTED}Received\n{p.stdout}{p.stderr}")
        print("Alt+Tab passed for held, reversed and repeated gestures with minimized restore, close and mouse resets.")


if __name__ == "__main__":
    main()
