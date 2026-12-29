"""Exercise the shipped Taylor system help with synthetic storage replies and no rights."""
from pathlib import Path
import os
import shutil
import struct
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
H = Path(sys.argv[1] if len(sys.argv) > 1 else os.environ["HUMBOLDT"]).resolve()
checks = 0
with tempfile.TemporaryDirectory() as folder:
    tmp = Path(folder)
    for name in ("version", "words", "plain", "files", "firstday"):
        shutil.copyfile(ROOT / "lib" / (name + ".txt"), tmp / (name + ".txt"))
    (tmp / "os.txt").write_text("""const FILES = 1
fn ask(to, a, b, c) {
    if to == (1 | 63 << 8) { return 0 }
    if to != (1 | 8 << 8) { return nil }
    r = bytes(17)
    set8(r, 0, 2000)
    set8(r, 8, 500)
    r[16] = 1
    return r
}
""")
    (tmp / "trial.txt").write_text("""use firstday
fn main(p, x) {
    if p == "profile" { put(profile_report(x[0])) return 0 }
    if p == "missing" { put(profile_report(nil)) return 0 }
    if p == "status" { put(shelf_report(x)) return 0 }
    r = first_day(plain_(p))
    if kind(r) == 2 { put(r) }
}
""")
    subprocess.run([H, "make", "trial.txt", "trial.hb"], cwd=tmp, check=True)
    def check(prompt, expected, blob=None):
        global checks
        (tmp / "prompt").write_bytes(prompt.encode())
        (tmp / "reply").write_bytes(blob or b"")
        result = subprocess.check_output([H, "run", "trial.hb", "prompt", "reply"], cwd=tmp).decode()
        if (expected and expected not in result) or (not expected and result):
            raise ValueError((prompt, blob, expected, result))
        checks += 1
    check("Taylor, PLEASE System  Check?", "Tailorbird OS " + (ROOT / "RELEASE").read_text().splitlines()[0][1:])
    check("system check", "500 B free")
    check("system check", "Live session. Files here are not encrypted.")
    check("profile", "Private profile active", bytes([1]))
    check("profile", "unavailable", bytes([2]))
    check("missing", "unavailable")
    for topic, marker in {"storage": "Persistent storage", "install": "separate blank disk",
                          "accounts": "Ctrl+Alt+L", "shop": "offline", "desktop": "Super+B", "laptop": "Battery level",
                          "usb": "Eject", "wifi": "unavailable", "privacy": "locally",
                          "unknown": "Local help", "help": "Local help"}.items():
        check("system " + topic, marker)
    for ordinary in ("systems", "change my system", "make a shopping list", "stop", "no", "yes"):
        check(ordinary, "")
    for code, marker in enumerate(("Memory only", "Persistent", "Read only", "disconnected",
                                   "Ambiguous", "unavailable")):
        check("status", marker, struct.pack("<QQB", 2048, 128, code))
    for data in (b"", b"\0" * 16, struct.pack("<QQB", 128, 2048, 1),
                 struct.pack("<QQB", 0, 0, 1), struct.pack("<QqB", 128, -1, 1)):
        check("status", "unavailable", data)
    check("status", "Disk full", struct.pack("<QQB", 128, 0, 1))
print(f"Taylor offline help and storage replies passed {checks} checks.")

