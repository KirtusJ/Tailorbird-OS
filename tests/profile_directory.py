"""Directory and input checks for the private file service. No disk or guest required.

Usage: python3 tests/profile_directory.py ./hall.humboldt
Only synthetic record framing is supplied. AEAD is exercised in the VM and
privateblocks.py. A valid checksum here never counts as a login.
"""
from pathlib import Path
import hashlib
import shutil
import struct
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
H = str(Path(sys.argv[1]).resolve())
CLIENT = """
use profiles
fn main(mode, value) {
    if mode == "input" {
        if profile_input(value) { put("yes") }
        else { put("no") }
        return 0
    }
    homes = profile_directory(value, 1820)
    if kind(homes) != 3 { put("refused") return 0 }
    put(profile_names(homes))
}
"""
ZERO = bytes(512)
SETUP = b"TBSETUP2" + bytes(504)


def frame(slot, name, previous=bytes(32)):
    h = bytearray(512)
    h[:8] = b"TBUSER02"
    struct.pack_into("<IIQB", h, 8, slot, 600000, 1820, len(name))
    h[25:25 + len(name)] = name
    h[64:108] = bytes(range(44))
    h[156:188] = previous
    h[480:] = hashlib.sha256(h[:480]).digest()
    return bytes(h)


def table(records, mirrors=None):
    if mirrors is None:
        mirrors = records
    return b"".join(r.ljust(2048, b"\x00") for r in (b"".join(records), b"".join(mirrors)))


def exercise(tmp, mode, data, expected):
    (tmp / "data").write_bytes(data)
    result = subprocess.check_output([H, "run", "judge.hb", "=" + mode, "data",
                                      "--allow", "functions"], cwd=tmp)
    if result != expected:
        raise AssertionError(f"{mode} expected {expected!r}, saw {result!r}")


with tempfile.TemporaryDirectory() as directory:
    tmp = Path(directory)
    for src in (ROOT / "lib").glob("*.txt"):
        shutil.copyfile(src, tmp / src.name)
    (tmp / "judge.txt").write_text(CLIENT)
    subprocess.run([H, "make", "judge.txt", "judge.hb"], cwd=tmp, check=True)
    names = [b"Raven", b"Finch", b"Jay", b"A" * 24]
    records = [frame(i, n) for i, n in enumerate(names)]
    original = records[0]
    changed = frame(0, names[0], original[480:])
    broken = original[:-1] + bytes([original[-1] ^ 1])
    for i in range(1, 5):
        exercise(tmp, "directory", table(records[:i]), b"\n".join(names[:i]))
    exercise(tmp, "directory", table([SETUP], []), b"")
    exercise(tmp, "directory", table([SETUP], [original]), names[0])
    exercise(tmp, "directory", table([original], [changed]), names[0])
    for data in (bytes(4096), bytes(4095), table([broken]), table([ZERO, records[1]]),
                 table([original, ZERO, records[2]]), table([original, frame(1, names[0])]),
                 table([records[1]]), table([frame(0, b"..")]), table([frame(0, b"/")]),
                 table([original], [frame(0, b"Finch", original[480:])]),
                 table([original], [frame(0, names[0], bytes([7]) * 32)]),
                 table([changed], [original]), table([original], [])):
        exercise(tmp, "directory", data, b"refused")
    for name, size, ok in ((b".", 15, False), (b"..", 15, False), (b"x", 14, False),
                           (b"x", 15, True), (b"u" * 24, 96, True), (b"x", 97, False),
                           (b"u" * 25, 15, False), (b"test-01.dev_", 16, True),
                           (b"two words", 15, False)):
        exercise(tmp, "input", bytes([len(name)]) + name + b"A" * size, b"yes" if ok else b"no")
    for data in (b"", b"\xff", b"\x01a" + b"x" * 15 + b"\x00", b"\x00suffix"):
        exercise(tmp, "input", data, b"no")
    print("PASS 20 directory cases including four slots and interrupted updates, 13 input cases")
