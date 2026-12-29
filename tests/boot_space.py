#!/usr/bin/env python3
"""Run Terminal's staging code with a counted in-memory file service.

python3 tests/boot_space.py ../humboldt/humboldt
"""
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
text = (root / "programs/terminal.txt").read_text()
body = text[text.index("fn boot_fits("):text.index("fn mv(")]
body = body.replace("same_start(info)", "same_start(s, info)")
body = body.replace("ask(FILES | STARTED_FROM << 8, 1, nil, nil)", "disk_info(s)")
body = body.replace("ask(FILES | FACTS << 8, b, nil, nil)", "s[7]")
body = body.replace("read(", "fetch(s, ").replace("is_saved(", "save(s, ")
test = r"""
const A_FILE = 1
fn wrong(s, a, b) { s[0] = 0 }
fn line(s, a) { s[0] = 1 }
fn disk_info(s) {
    s[4] = s[4] + 1
    if s[1] == 8 { return nil }
    d = bytes(24)
    set8(d, 0, 200)
    set8(d, 8, 512)
    if s[1] == 1 { set8(d, 0, 4) }
    if s[1] == 2 and s[4] >= 2 or s[1] == 3 and s[4] >= 3 { set8(d, 16, 9) }
    return join(d, "EFI")
}
fn fetch(s, path) {
    if path == "/disks/EFI/EFI/BOOT/BOOTX64.EFI" { return s[5] }
    if path == "/disks/EFI/EFI/BOOT/BEFORE.EFI" { return s[6] }
    return nil
}
fn save(s, path, data) {
    if path == "/disks/EFI/EFI/BOOT/BEFORE.EFI" {
        s[2] = s[2] + 1
        if s[1] == 4 { return 0 }
        if s[1] != 5 { s[6] = data }
        return 1
    }
    if path == "/disks/EFI/EFI/BOOT/BOOTX64.EFI" {
        s[3] = s[3] + 1
        if s[1] == 6 { return 0 }
        if s[1] != 7 { s[5] = data }
        return 1
    }
    return 0
}
fn main() {
    d = bytes(24)
    set8(d, 8, 512)
    # A fresh 56 MiB ESP, and the same update with room for three copies.
    set8(d, 0, 112869 - 38746)
    put(decimal(boot_fits(d, 19837952, 19837952, nil)))
    set8(d, 0, 77493)
    put(decimal(boot_fits(d, 19837952, 19837952, nil)))
    # Exact cluster boundary, including a previous backup that is reclaimed
    # only after the new backup is saved.
    f = bytes(17) f[0] = 1 set8(f, 1, 1025)
    set8(d, 0, 3)
    put(decimal(boot_fits(d, 1025, 1536, f)))
    put(decimal(boot_fits(d, 1025, 1537, f)))
    set8(d, 0, 2)
    put(decimal(boot_fits(d, 1025, 512, f)))
    set8(d, 8, 0)
    put(decimal(boot_fits(d, 512, 512, f)), "\n")
    for mode in 0 .. 9 {
        s = list(8)
        s[0] = 2 s[1] = mode s[2] = 0 s[3] = 0 s[4] = 0
        s[5] = join("MZ", bytes(1024))
        s[6] = "previous"
        stage_boot(s, join("MZ", bytes(2048)))
        put(decimal(s[0]), decimal(s[2]), decimal(s[3]), "\n")
    }
    return 0
}
"""
with tempfile.TemporaryDirectory() as tmp:
    program = Path(tmp) / "check.txt"
    program.write_text(test + body)
    actual = subprocess.check_output([sys.argv[1], "run", str(program), "--allow", "log"], text=True).splitlines()
    # Outcome, attempted backup writes, attempted loader writes.
    expected = ["011000", "111", "000", "000", "010", "010", "010", "011", "011", "000"]
    if actual != expected:
        sys.exit(f"Expected {expected}, got {actual}")
print("Boot staging passed capacity, identity, write failure and readback checks.")
