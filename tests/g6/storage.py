#!/usr/bin/env python3
"""Run HUMBOLDT=/path/to/humboldt python3 tests/g6/storage.py.

Tests production Humboldt functions on synthetic USB completions and a
memory-backed GPT. Omission controls modify temporary copies only. Neither
hardware behavior nor power loss is simulated by these microtests.
"""
import os
from pathlib import Path
import re
import struct
import subprocess
import tempfile
import zlib

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
HUMBOLDT = Path(os.environ.get("HUMBOLDT", ROOT.parent / "Humboldt/humboldt")).resolve()


def program(name, functions, fixture):
    source = (ROOT / "programs" / (name + ".txt")).read_text()
    parts = [line for line in source.splitlines() if line.startswith(("const ", "data "))]
    for fn in functions.split():
        start = source.index("\nfn " + fn + "(") + 1
        end = source.index("\n", start)
        if not source[start:end].rstrip().endswith("}"):
            end = source.index("\n}\n", end) + 2
        parts.append(source[start:end])
    return "\n".join(parts) + "\n" + (HERE / fixture).read_text()


def tables(last_lba, last_sector):
    """Construct both tables independently (UEFI 2.10 sections 5.2 and 5.3)."""
    mbr = bytearray(512)
    mbr[446:454] = bytes.fromhex("00 00 02 00 ee ff ff ff")
    struct.pack_into("<II", mbr, 454, 1, last_lba)
    mbr[510:] = b"\x55\xaa"
    entries = bytearray(128 * 128)
    struct.pack_into("<16s16sQQ", entries, 0, b"TAILORBIRD FILES", b"test partition", 2048, last_sector)

    def header(here, other, array):
        data = bytearray(512)
        struct.pack_into("<8sIIIIQQQQ16sQIII", data, 0, b"EFI PART", 65536, 92, 0, 0,
                         here, other, 34, last_lba - 33, b"test disk", array, 128, 128, zlib.crc32(entries))
        struct.pack_into("<I", data, 16, zlib.crc32(data[:92]))
        return data

    return mbr + header(1, last_lba, 2) + entries, entries + header(last_lba, 1, last_lba - 32)


def disk_image():
    old, old_backup = tables(32767, 32733)
    _, divergent = tables(32767, 32727)
    primary, backup = tables(65535, 63487)
    return old + old_backup + primary + backup + divergent


def run(src, image=None):
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "test.txt"
        path.write_text(src)
        cmd = [HUMBOLDT, "run", path]
        if image is not None:
            data = path.with_name("input")
            data.write_bytes(image)
            cmd.append(data)
        result = subprocess.run(cmd + ["--allow", "log", "--steps", "100000000", "--memory", "100000000"],
                                capture_output=True, text=True, timeout=30)
        if result.returncode:
            raise RuntimeError(result.stderr + result.stdout)
        return result.stdout.strip().splitlines()


def verify(label, src, expected, controls, image=None):
    got = run(src, image)
    if got != expected:
        raise AssertionError(f"{label}: expected {expected}, got {got}")
    for before, after, edits in controls:
        if src.count(before) != 1:
            raise AssertionError(f"{label}: cannot isolate control {before!r}")
        changed = run(src.replace(before, after), image)
        want = expected.copy()
        for row, wrong in edits.items():
            if wrong == expected[row]:
                raise AssertionError(f"{label}: control must change the expected result")
            want[row] = wrong
        if changed != want:
            raise AssertionError(f"{label}: omission of {before!r} yielded {changed}")
    print(f"{label}: PASS, {len(controls)} omission controls detected")


def growth_source(sectors=65536, old_list=32735, cases=14):
    files = program("files", "crc_table crc grown matching_backup marked smaller_ larger_ "
                    "copied_ two_ list_head look part_of",
                    "storage_gpt.txt")
    # Route server calls to io, passing the test state instead of the unused buffer offset.
    files = re.sub(r"ask\(DISK \| ([^()]+), (?:0|nil)\)", r"io(s, \1)", files)
    files = files.replace("host(5, 20, 15)", "1")
    if "ask(" in files:
        raise AssertionError("unhandled disk call")
    disk = (ROOT / "lib" / "disk.txt").read_text()
    files = "\n".join(re.findall(r"^const .*", disk, re.M)) + "\n" + files
    return (f"const SECTORS_ = {sectors}\nconst OLD_LIST = {old_list}\n"
            f"const CASES_ = {cases}\n" + files)


def main():
    driver = (ROOT / "programs/usb.txt").read_text()
    barrier = "fn same_card(" in driver
    helpers = " ".join(name for name in ("same_card", "write_protected")
                       if f"fn {name}(" in driver)
    usb = program("usb", "scsi came_whole order said moved_ changed_card made_safe another_card "
                  "no_store store_of store_as " + helpers, "storage_usb.txt")
    # Older services use the bare attachment number. Exercise a nonzero
    # lifetime whenever the production service includes that field.
    if "const H_LIFE =" in driver:
        usb = "const TEST_LIFE = 17\n" + usb
    else:
        usb = "const H_LIFE = 3\nconst TEST_LIFE = 0\n" + usb
    usb += "\nfn sleep(ns) { return 0 }\n"
    # Complete, short, failed, nonzero write residue, short status.
    # For flushes, observe result, disappearance of the old disk ID, sense reads.
    expected = ["1", "0", "0", "0", "0", "1 0 0", "0 1 1", "0 1 1", "1 0 1", "0 0 1"]
    if barrier:
        expected[8] = "0 0 1"  # unsupported flush is now refused
    verify("ST-03", usb, expected, [
        (" and came_whole(v, k)", "", {1: "1"}),
        ("v[V_WHOLE] = bulk(u, v, k, v[V_DATA] | n << 40) and ",
         "bulk(u, v, k, v[V_DATA] | n << 40) v[V_WHOLE] = ", {2: "1"}),
        ("if not in and get4(m, at + 72) != 0", "if 0", {3: "1"}),
        ("not came_whole(v, k) or ", "", {4: "1"}),
    ])
    verify("ST-13", usb, expected, [
        ("if v[V_USED] { another_card(u, v) }", "", {6: "0 0 1", 7: "0 0 1"}),
    ] if barrier else [
        ("if v[V_USED] and changed_card(said(v, 14)) { another_card(u, v) return 0 }\n    return said",
         "return said", {6: "0 0 1", 7: "0 0 1"}),
    ])

    files = growth_source()
    # R reads the original backup. B and P mean byte-exact backup and
    # primary writes, F a flush. Damaged primaries stop before any R.
    verify("ST-15", "const STARTUP = 0\n" + files,
           ["RBFPF1", "RB-1", "RBF-1", "RBFP-1", "RBFPF-1", "-1", "-1", "R-1", "R-1", "R-1", "R-1", "RBF-1", "RBFPF-1"], [
        ("if kind(io(s, WRITE << 8, d | 33 << 16, end - 33)) != 1 { return -1 }",
         "io(s, WRITE << 8, d | 33 << 16, end - 33)", {1: "RBF-1"}),
        ("if kind(io(s, FLUSH << 8, d, nil)) != 1 { return -1 }\n    paste(t, 512,",
         "io(s, FLUSH << 8, d, nil)\n    paste(t, 512,", {2: "RBFPF1"}),
        ("if kind(io(s, WRITE << 8, d | 34 << 16, 0)) != 1 { return -1 }",
         "io(s, WRITE << 8, d | 34 << 16, 0)", {3: "RBFPF-1"}),
        ("if kind(io(s, FLUSH << 8, d, nil)) != 1 { return -1 }\n    # Confirm",
         "io(s, FLUSH << 8, d, nil)\n    # Confirm", {4: "RBFPF1"}),
        ("if crc(s, h[0 : k]) != get4(t, 512 + 16) { return -1 }", "", {5: "R-1"}),
        ("if crc(s, t[1024 : 1024 + 16384]) != get4(t, 512 + 88) { return -1 }", "", {6: "R-1"}),
        ("if not known or not matching_backup(s, d, t, end) {", "if not known or not matching_backup(s, d, t, end) and 0 {",
         {7: "RBFPF1", 8: "RBFPF1", 9: "RBFPF1", 10: "RBFPF1"}),
        ("if not matching_backup(s, d, t, end) { return -1 }", "", {11: "RBFPF1"}),
        ("if b[0 : 17408] != t { return -1 }", "", {12: "RBFPF1"}),
    ], disk_image())
    # A failed table write, flush or reread must force RAM fallback.
    verify("ST-15 startup", "const STARTUP = 1\n" + files,
           ["RBFPFD7680", "RBM", "RBFM", "RBFPM", "RBFPFM", "M", "M", "RBFPFM", "RM", "RM", "RM", "RM", "RBFM", "RBFPFM"], [
        ("if growth < 0 {", "if 0 {", {1: "RBD3835", 2: "RBFD3835", 3: "RBFPD3835", 4: "RBFPFD3835",
            5: "D3835", 6: "D3835", 8: "RD3835", 9: "RD3835", 10: "RD3835",
            11: "RD3835", 12: "RBFD3835", 13: "RBFPFD3835"}),
        ("if growth == 1 and not part_of(s, d) {", "if growth == 1 and not part_of(s, d) and 0 {",
         {7: "RBFPFD3835"}),
    ], disk_image())


if __name__ == "__main__":
    main()
