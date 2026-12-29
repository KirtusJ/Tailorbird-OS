"""Check desktop scan 86 (ISO key), U and layout changes using the host runtime.

Expected base and Shift keys match XKB <LSGT> on US, GB and DE.
Exercise printable AltGr keys as well. This does not drive account entry.
"""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "tests/g6"))
from source import select

DRIVER = """
fn main() {
    s = list(32)
    s[S_N] = bytes(256)
    s[S_LAYOUT] = bytes(256)
    for j in 0 .. 4 {
        layout(s, j % 3)
        b = bytes(12)
        b[0] = typed(s, 86, 0)
        b[1] = typed(s, 86, SHIFT)
        b[2] = typed(s, 86, 16)
        b[3] = typed(s, 22, 0)
        b[4] = typed(s, 22, SHIFT)
        b[5] = typed(s, 22, 16)
        b[6] = typed(s, 86, 16 | SHIFT)
        b[7] = typed(s, 16, 16)
        b[8] = typed(s, 12, 16)
        b[9] = typed(s, 9, 16)
        b[10] = typed(s, 43, 0)
        b[11] = typed(s, 43, SHIFT)
        put(b)
    }
}
"""


def main():
    humboldt = Path(os.environ.get("HUMBOLDT", ROOT.parent / "Humboldt/humboldt")).resolve()
    screen = (ROOT / "programs/screen.txt").read_text()
    data = "\n".join(line for line in screen.splitlines() if line.startswith("data ") and
                     line.split()[1] in ("US", "USUP", "UK", "UKUP", "DE", "DEUP"))
    code = (data + "\n" + select("lib/screen", "", "SHIFT K_ENTER K_TAB K_BACK K_ESC")
            + select("programs/screen", "layout typed num", "S_LAYOUT S_N N_CAPS") + DRIVER)
    with tempfile.TemporaryDirectory() as directory:
        f = Path(directory) / "layout.txt"
        f.write_text(code)
        p = subprocess.run([humboldt, "run", f], capture_output=True, timeout=20)
        us = b"<><uUu>q-8\\|"
        uk = b"\\||uUu\xa6@\\[#~"
        de = b"<>|uUu|@\\[#'"
        want = us + uk + de + us
        if p.returncode or p.stdout != want:
            raise SystemExit(f"Expected {want!r}, received {p.stdout!r} {p.stderr!r}")
        print("Desktop ISO and U keys passed US, UK, German and return to US.")


if __name__ == "__main__":
    main()
