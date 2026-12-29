#!/usr/bin/env python3
"""Use a writable live disk, hot-swap two lookalike USB drives, then install to NVMe.

Run with the default ISO. As in boot.py only regular disposable files enter
QEMU. The source remains on virtio while the USB drive changes on one port.
"""
import argparse
from contextlib import contextmanager
import hashlib
from pathlib import Path
import re
from struct import unpack_from
import tempfile
import time
from zlib import crc32

import judge
from boot import VM, OUT, SIZE, disk, expect, require, sha, shot


def snapshot(source, destination):
    """Make a sparse writable copy. The original never goes into QEMU."""
    require(source.is_file() and source.stat().st_size == (judge.FILES + 65536 + 40) * 512,
            "Use a regular, model-free ISO file")
    zeros = bytes(1 << 20)
    with source.open("rb") as src, destination.open("xb") as dst:
        for chunk in iter(lambda: src.read(len(zeros)), b""):
            if chunk == zeros[:len(chunk)]:
                dst.seek(len(chunk), 1)
            else:
                dst.write(chunk)
        dst.truncate()
    require(sha(destination) == sha(source), "Source changed during copy")


def stick(backend):
    return f"usb-storage,bus=x.0,port=1,serial=TWINS,id={backend}dev,drive={backend}"


def operations(v, name):
    stats = v.do("info blockstats")
    row = re.search(rf"^{name}:.*?\bwr_operations=(\d+)", stats, re.M)
    require(row, f"No QEMU block statistics for {name}")
    return int(row[1])


def boot_hash(live):
    # The entire prefix through the ESP plus the backup GPT. A writable
    # live session initializes the shelf in between on its first start.
    digest = hashlib.sha256()
    with live.open("rb") as image:
        for _ in range(judge.FILES // 2048):
            digest.update(image.read(1 << 20))
        image.seek(-40 * 512, 2)
        digest.update(image.read())
    return digest.digest()


def shelf(path):
    # Ignore no changed sector. Keep just the nonempty 4 KiB shelf blocks.
    out = {}
    with path.open("rb") as image:
        image.seek(judge.FILES * 512)
        for index in range(8192):
            block = image.read(4096)
            if block != bytes(4096):
                out[index] = block
    return out


def check_journal(before, after):
    # The checkweighman periodically persists system events in /journal.
    # Allow only checksummed records for these files and their named extents.
    changed = {i for i in before.keys() | after.keys() if before.get(i) != after.get(i)}
    accounted = set()
    for i in sorted(changed & set(range(2, 258))):
        r = after.get(i, bytes(4096))
        checksum, _, operation = unpack_from("<IQI", r, 4)
        length, kind, size = unpack_from("<HHQ", r, 28)
        name = r[152:152 + length]
        require(r[:4] == b"HLOG" and checksum == crc32(r[8:]) and operation == kind == 1
                and re.fullmatch(rb"/journal/\d+/\d+", name), "Unexpected live shelf record")
        want, runs = unpack_from("<II", r, 48)
        require(0 < runs <= 12, "Invalid journal extent count")
        payload = bytearray()
        for j in range(runs):
            first, n = unpack_from("<II", r, 56 + j * 8)
            require(258 <= first < first + n <= 8192, "Journal outside the shelf")
            for block in range(first, first + n):
                payload.extend(after.get(block, bytes(4096)))
                accounted.add(block)
        require(0 < size <= len(payload) and crc32(payload[:size]) == want
                and not any(payload[size:]), "Journal payload did not match its record")
        accounted.add(i)
        print("Live shelf", i, name.decode(), size, "bytes")
    lbas = []
    for i in sorted(changed):
        a, b = before.get(i, bytes(4096)), after.get(i, bytes(4096))
        for j in range(0, 4096, 512):
            if a[j:j + 512] != b[j:j + 512]:
                lbas.append(judge.FILES + 8 * i + j // 512)
    print("Changed live LBAs during review and installation", lbas)
    require(changed <= accounted, f"Unexpected live shelf changes in blocks {changed - accounted}")


def review(v, number, steps):
    start = len(v.log())
    for _ in range(steps):
        v.key("down")
    v.key("ret")
    expect(v, f"Installer review disk {number}", start, timeout=30)
    time.sleep(.25)
    shot(v, f"review-{number}")


def confirm(v, number, response):
    start = len(v.log())
    v.type(f"install {number}\n")
    until = time.monotonic() + 180
    while v.on() and time.monotonic() < until:
        if re.search("Installer (stopped|verified|confirmation mismatch)", v.log()[start:]):
            break
        time.sleep(.1)
    time.sleep(.25)
    shot(v, f"result-{number}")
    require(response in v.log()[start:], f"Expected {response!r}, got {v.log()[start:]!r}")


def refresh(v):
    start = len(v.log())
    v.key("f5")
    expect(v, "Installer cancelled", start, timeout=30)


@contextmanager
def machine(devices, name):
    v = VM(devices, more="-nic none", name=name, memory=512)
    try:
        yield v
        require(b"The gate is open." in Path(v.serial).read_bytes(), "No UEFI entry")
        require(not re.search(r"gate is shut| stopped: (?!0\b|43\b)|does not answer", v.log()),
                "Unexpected system stop in " + v.serial)
    except (BrokenPipeError, EOFError) as error:
        if not v.on():
            raise RuntimeError(f"QEMU exited ({v.p.returncode}): {v.p.stderr.read()!r}") from error
        raise
    finally:
        v.end()


def run(source, base, setup):
    live, nvme, original, replacement = (base / name for name in
                                         ("live.img", "nvme.img", "original.img", "replacement.img"))
    snapshot(source, live)
    boot = boot_hash(live)
    efi = judge.source_efi(live)
    for path in (nvme, original, replacement):
        with path.open("xb") as stream:
            stream.truncate(SIZE)
            if path == replacement:
                # Both ends are blank. The only nonzero byte is beyond the EFI partition.
                stream.seek(SIZE // 2 + 31)
                stream.write(b"X")
    empty, marked = sha(original), sha(replacement)
    devices = (disk(live, keep=True)
               + f" -drive format=raw,file={nvme},if=none,id=nv -device nvme,serial=TESTING,drive=nv"
               + " -device qemu-xhci,id=x"
               + f" -drive format=raw,file={original},if=none,id=orig"
               + f" -drive format=raw,file={replacement},if=none,id=spare"
               + " -device " + stick("orig"))
    with machine(devices, base.name + "-live") as v:
        expect(v, "ready after")
        require("stay in memory only" not in v.log(), "Writable live disk was not used")
        v.open("install tail")
        expect(v, "Installer ready", timeout=30)
        review(v, 2, 2)
        before = shelf(live)
        require(operations(v, "orig") == 0, "Review modified the original USB drive")
        start = len(v.log())
        v.do("device_del origdev")
        expect(v, "is gone", start, timeout=30)
        start = len(v.log())
        v.do("device_add " + stick("spare"))
        expect(v, "usb: ", start, timeout=30)
        confirm(v, 2, "Installer stopped. The disk changed")
        require(operations(v, "spare") == operations(v, "nv") == 0,
                "A stale confirmation wrote to a different disk")
        print("Stale consent rejected after same-port USB replacement", flush=True)

        refresh(v)
        expect(v, "disk 3: ", start, timeout=30)
        review(v, 3, 2)
        confirm(v, 3, "Installer stopped. This disk contains data")
        require(operations(v, "spare") == operations(v, "nv") == 0,
                "Installer wrote before checking the whole disk")
        print("One interior byte prevented installation, with zero writes", flush=True)

        refresh(v)
        review(v, 1, 1)
        confirm(v, 1, "Installer verified disk 1")
        require(operations(v, "nv") > 0 and operations(v, "spare") == 0,
                "Only NVMe may change after the final confirmation")
    require(boot_hash(live) == boot, "Live boot files or partition tables changed")
    for path, digest in ((original, empty), (replacement, marked)):
        require(sha(path) == digest, f"Unexpected change to {path.name}")
        print(path.name, "SHA-256 unchanged", digest, flush=True)
    judge.check(nvme, efi)
    print("NVMe EFI and partition tables verified", flush=True)
    check_journal(before, shelf(live))
    # A new VM with fresh firmware variables and only the installed disk.
    with machine(disk(nvme, "nvme", keep=True), base.name + "-cold") as v:
        require(v.until("Account setup ready|ready after", 180), "No cold boot on NVMe")
        if setup:
            expect(v, "Account setup ready", timeout=15)
            expect(v, "Account prompt 0", timeout=15)
            require("ready after" not in v.log(), "Desktop opened before enrollment")
        shot(v, "boot")
        print("NVMe boot reached", "setup" if "Account setup ready" in v.log() else "desktop")
        if "stay in memory only" in v.log():
            print("Partial result: temporary storage only. Persistence remains untested.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("iso", type=Path)
    parser.add_argument("--expect-setup", action="store_true")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="media-") as directory:
        require(not re.search(r"[,\s]", directory + OUT), "Use simple temporary and OUT paths")
        print("Evidence prefix", Path(OUT) / Path(directory).name, flush=True)
        start = time.monotonic()
        run(args.iso, Path(directory), args.expect_setup)
        print(f"Completed in {time.monotonic() - start:.1f} seconds")
