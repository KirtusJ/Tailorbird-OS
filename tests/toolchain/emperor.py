#!/usr/bin/env python3
"""Compare guest Emperor output to hall.humboldt, without running the exported code.

After tools/make.sh, with the same prerequisites as guest.py, run
    python3 tests/toolchain/emperor.py made.iso
"""
import argparse
from pathlib import Path
import re
import tempfile
import time

import guest
from guest import OUT, PROBE, ROOT, STOP, VM, digest, require, run

RESULT = re.compile(r"\bEmperor (?:code|check) (?:OK|refused)\b")


def command(v, text, shot, status="OK"):
    wanted = "Emperor " + text.split()[0] + " " + status
    start = len(v.log())
    v.type("emperor " + text + "\n")
    deadline = time.monotonic() + 90
    found = None
    while v.on() and time.monotonic() < deadline:
        log = v.log()[start:]
        found = RESULT.search(log)
        if found or STOP.search(log):
            break
        time.sleep(.1)
    if v.on():
        time.sleep(.4)
        guest.capture(v, shot)
    require(found and found.group() == wanted, f"Expected {wanted}, see {v.serial}\n{v.log()[-900:]}")
    print(wanted, shot, flush=True)


def exercise(live, probe, prefix):
    disks = (guest.disk(live, keep=True)
             + f" -drive format=raw,file={probe},if=none,id=probe"
               " -device virtio-blk-pci,drive=probe")
    v = VM(disks, more="-nic none", memory=512, name=prefix)
    try:
        require(v.until("ready after", 180), "No desktop in " + v.serial)
        require("stay in memory only" not in v.log(), "Live disk was unavailable")
        v.open("terminal")
        command(v, f"code /system/tools/hello.txt -o {PROBE}/hello.eh02", "code")
        command(v, f"check {PROBE}/hello.eh02 -o {PROBE}/eh.txt", "check")
        v.type(f"cat {PROBE}/eh.txt\n")
        command(v, f"check {PROBE}/bad.txt", "plain-text", "refused")
        problem = guest.shutdown(v)
    finally:
        v.end()
        v.p.wait(timeout=10)
    require(b"The gate is open." in Path(v.serial).read_bytes(), "Missing UEFI entry")
    require(not STOP.search(v.log()), "Unexpected process stop in " + v.serial)
    return problem


def verify(probe, reference):
    run("fsck.vfat", "-n", probe)
    expected = dict(guest.INPUTS)
    expected["eh.txt"] = b"EH02 accepted\n"
    expected["hello.eh02"] = reference.read_bytes()
    require(expected["hello.eh02"], "Empty host code")
    names = run("mdir", "-b", "-i", probe, "::/").decode().lower().splitlines()
    require(sorted(names) == sorted("::/" + n for n in expected), f"Unexpected FAT contents {names}")
    for name, body in expected.items():
        require(run("mcopy", "-i", probe, "::/" + name, "-") == body, "Mismatch in " + name)
    print("Guest and host EH02 match, SHA-256", digest(reference))
    print("The guest accepted the translation and refused plain text. Original files unchanged.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("iso", type=Path)
    parser.add_argument("--hall", type=Path, default=ROOT / "hall.humboldt")
    args = parser.parse_args()
    require(args.iso.is_file() and 0 < args.iso.stat().st_size <= 257 << 20, "Use a fresh ISO")
    before = digest(args.iso)
    with tempfile.TemporaryDirectory(prefix="emperor-") as folder:
        require(not re.search(r"[,\s]", folder + OUT), "Use simple temporary and OUT paths")
        base = Path(folder)
        live, probe, reference = base / "live.img", base / "probe.img", base / "host.eh02"
        guest.copy_live(args.iso, live)
        require(digest(live) == before, "Initial ISO copy differs")
        guest.fresh_image(live)
        run(args.hall.resolve(), "code", ROOT / "tools/hello.txt", reference)
        guest.prepare(probe)
        print("ISO SHA-256", before, "Evidence prefix", Path(OUT) / base.name, flush=True)
        problem = exercise(live, probe, base.name)
        require(digest(args.iso) == before, "Source ISO changed")
        verify(probe, reference)
        require(not problem, problem)
        print("Guest shut down cleanly.")


if __name__ == "__main__":
    main()
