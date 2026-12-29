"""Run python3 tests/brand/recovery.py [HUMBOLDT] to check crash guidance."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

DRIVER = """
use stopped
fn main(name, cause, rights) {
    t = list(6)
    t[T_WHICH] = name
    t[T_WHY] = number(cause)
    if cause == "screen" { t[T_WHY] = SCREENLOST }
    return stop_lost(t, rights)
}
"""

REFUSED = "Your files were not touched. The rest of the system is running."
UNSAVED = "Unsaved changes may be lost. Reopen the program and check the last saved version."
CASES = [
    ("macaw", 33, "Reopen Macaw to check for a recovery copy. Your most recent changes may be missing."),
    ("installer", 33, "Installation may be incomplete. Check the selected disk before starting from it."),
    ("installer", 1, REFUSED),
    ("macaw", 1, REFUSED),
    ("text", 33, UNSAVED),
    ("web", 33, UNSAVED),
    ("tailorbird", 33, UNSAVED),
    ("calculator", 33, "Your files were not touched. The rest of the system is still running."),
    ("macaw", "screen", "Unsaved changes may be lost. Reopen your files and check the last saved version."),
]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("compiler", nargs="?", default=os.getenv("HUMBOLDT", "../humboldt/humboldt"))
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    args = parser.parse_args()
    rows = (args.root / "assets/apps.txt").read_text().splitlines()
    rights = {row[0]: row[3] for row in (line.split("|") for line in rows if line and not line.startswith("#"))}
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        for name in ("stopped", "make", "gui", "words", "os", "files", "draw", "screen"):
            shutil.copy(args.root / "lib" / (name + ".txt"), work)
        driver = work / "recovery.txt"
        driver.write_text(DRIVER)
        binary = work / "recovery.hb"
        subprocess.run([args.compiler, "make", driver, binary], check=True, timeout=20)
        for app, reason, want in CASES:
            command = [args.compiler, "run", binary, "=" + app, "=" + str(reason), "=" + rights[app]]
            got = subprocess.check_output(command, text=True, timeout=10).strip()
            if got != want:
                raise AssertionError(f"{app} ({reason}) expected {want!r}, got {got!r}")
    print(f"Recovery guidance passed {len(CASES)} cases.")


if __name__ == "__main__":
    main()
