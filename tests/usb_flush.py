#!/usr/bin/env python3
"""Run the USB storage dispatch, retry and barrier code against a scripted SCSI device.

Usage: python3 tests/usb_flush.py ../humboldt/humboldt [programs/usb.txt]
The controller and IPC are doubles. Tests/card_swap.py exercises the real path in QEMU.
"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
source = Path(sys.argv[2] if len(sys.argv) > 2 else root / "programs/usb.txt").read_text()
code = (root / "lib/usb.txt").read_text() + "\n"
code += "\n".join(re.findall(r"^const (?:V_\w+|H_\w+|MOST_STORES|U_DEVS|PAGE) = .*", source, re.M)) + "\n"
for name in ("said", "order", "store_of", "store_answer", "made_safe", "write_protected", "same_card", "moved_", "changed_card"):
    match = re.search(r"^fn " + name + r"\(.*?(?=^fn |\Z)", source, re.M | re.S)
    if not match:
        sys.exit("Missing USB implementation: " + name)
    code += match[0] + "\n"

code += r"""
fn int(m, i) { if i == 2 { return m } return 0 }
fn reply(m, a) { return kind(a) }
fn another_card(u, v) { u[2] = u[2] + 1 }
fn scsi(u, v, c, w) {
    mode = u[0]
    v[V_WHOLE] = 1
    if c[0] == 0x1a {
        if c[2] != 0x3f or c[4] != 4 or w != (4 | 1 << 32) { return 0 }
        h = said(v, 4)
        h[0] = 3 h[2] = 128
        if mode == 9 { v[V_WHOLE] = 0 }
        if mode == 10 { h[0] = 0 }
        return 1
    }
    if c[0] == 0x35 { u[3] = u[3] + 1 return mode == 0 or mode >= 6 }
    if c[0] == 0x2a { u[1] = u[1] + 1 return mode != 6 and mode != 7 or u[1] > 1 }
    if c[0] != 3 { return 0 }
    b = said(v, 18)
    b[0] = 0x70 b[2] = 5 b[7] = 10 b[12] = 0x20
    if mode == 2 { b[2] = 6 b[12] = 0x28 }
    if mode == 3 or mode == 6 { b[0] = 0x72 b[1] = 6 b[2] = 0x28 }
    if mode == 4 { v[V_WHOLE] = 0 }
    if mode == 5 or mode == 7 { return 0 }
    return 1
}
fn main() {
    # Same slot and ordinal after a restart must not revive an old handle.
    h = list(4)
    h[H_STORES] = bytes(MOST_STORES * 8)
    set8(h[H_STORES], 0, 1 | 3 << 24)
    h[H_LIFE] = 101 << 16
    if store_of(h, 1 << 16) != -1 or store_of(h, 101 << 16) != (3 << 8) { stop("USB lifetime") }
    u = nil
    for i in 0 .. 8 {
        u = list(32)
        u[0] = i u[1] = 0 u[2] = 0 u[3] = 0
        v = list(32)
        for j in 0 .. 32 { v[j] = 0 }
        v[V_SECTORS] = 500 v[V_M] = bytes(5 * PAGE) v[V_USED] = 1
        u[U_DEVS] = list(1) u[U_DEVS][0] = v
        ok = store_answer(u, 1 | 1 << 16, USB_RUN)
        put(decimal(ok), decimal(u[1]), decimal(u[2]), decimal(u[3]), "\n")
    }
    # A later flush must still reach the device and report refusal.
    u[0] = 0
    ok = store_answer(u, 2 << 16, USB_RUN)
    u[0] = 1
    bad = store_answer(u, 2 << 16, USB_RUN)
    put(decimal(ok), decimal(bad), "\n")
    for i in 8 .. 11 {
        u[0] = i
        put(decimal(write_protected(u, u[U_DEVS][0])), "\n")
    }
    protected(u, u[U_DEVS][0])
    return 0
}
fn protected(u, v) {
    u[1] = 0 u[3] = 0
    v[V_PROTECTED] = 1
    x = store_answer(u, 1 | 1 << 16, USB_RUN)
    v[V_PROTECTED] = 0 v[V_SHIFT] = 3
    y = store_answer(u, 8 | 1 << 16, USB_RUN)
    put(decimal(x), decimal(y), decimal(u[1]), decimal(u[3]), "\n")
}
"""
# Reply type, write count, retirements of old identity, number of flushes.
expected = ["1101", "0001", "0011", "0011", "0011", "0011", "0111", "0111", "10", "1", "0", "0", "0000"]
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "usb_.txt"
    path.write_text(code)
    result = subprocess.run([sys.argv[1], "run", str(path), "--allow", "log"], text=True,
                            stdout=subprocess.PIPE, check=True)
    actual = result.stdout.strip().splitlines()
    if actual != expected:
        sys.exit(f"USB refusal mismatch. Expected {expected}, got {actual}")
print("USB barriers: success, refusal, media change, short and missing replies, retry, protection and 4K refusal passed")
