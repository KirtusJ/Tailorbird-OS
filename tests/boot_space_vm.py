#!/usr/bin/env python3
"""D09. Stage two local copies through Terminal on a disposable live image.

Use python3 tests/boot_space_vm.py IMAGE. Needs QEMU, OVMF, Pillow, mtools,
dosfstools and English Tesseract. No real disk is attached. A padded file
tests capacity only. Neither synthetic update is subsequently executed.
"""
import hashlib
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import time

from vm import VM, OUT, disk


def run(*args):
    return subprocess.run(args, check=True, capture_output=True, env=dict(os.environ,LC_ALL="C",OMP_THREAD_LIMIT="1")).stdout


def partition_digest(path, size):
    h = hashlib.sha256()
    with path.open("rb") as f:
        f.seek(1 << 20)
        while size:
            data = f.read(min(1 << 20, size))
            if not data:
                raise ValueError("Truncated startup partition")
            h.update(data)
            size -= len(data)
    return h.digest()


def boot_attempt(system, source, label, expected):
    vm = VM(disk(system, os.environ.get("START_BUS", "usb"), keep=True), name="boot-" + label, memory=int(os.environ.get("MEM", 640)),
            more=f"-drive if=virtio,file={source},format=raw,snapshot=on")
    try:
        if not vm.until("ready after", 150):
            sys.exit(vm.log()[-800:])
        time.sleep(3)
        vm.open("term")
        time.sleep(1)
        vm.type("boot /disks/UPDATE/" + label + ".efi\n")
        picture = Path(OUT) / ("boot-" + label + ".png")
        deadline = time.monotonic() + 90
        while time.monotonic() < deadline:
            time.sleep(5)
            if not vm.on():
                sys.exit(f"VM exited during {label} (status {vm.p.returncode}). {vm.log()[-360:]}")
            vm.picture().save(picture)
            screen = run("tesseract", str(picture), "stdout", "--psm", "6").decode()
            if expected.lower() in " ".join(screen.lower().split()):
                print(label, expected, flush=True)
                return
        sys.exit(f"Check {picture}. Expected {expected!r}. Last screen: {screen[-600:]}")
    finally:
        vm.end()


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    image = root / "live.img"
    shutil.copyfile(sys.argv[1], image)
    partition = str(image) + "@@1M"
    with image.open("rb") as f:
        f.seek(1 << 20)
        bpb = f.read(512)
    size = struct.unpack_from("<I", bpb, 32)[0] * 512
    current, backup = "::EFI/BOOT/BOOTX64.EFI", "::EFI/BOOT/BEFORE.EFI"
    old = run("mtype", "-i", partition, current)
    if not old.startswith(b"MZ"):
        sys.exit("No loader")
    prior = b"MZ" + bytes(4094)
    (root / "prior").write_bytes(prior)
    run("mcopy", "-o", "-i", partition, root / "prior", backup)
    listing = run("mdir", "-i", partition, "::EFI/BOOT")
    free = int(re.search(rb"([0-9 ,]+) bytes free", listing).group(1).replace(b" ", b"").replace(b",", b""))
    unit = bpb[13] * 512
    rounded = lambda n: ((n + unit - 1) // unit) * unit
    # Leave enough for the backup write but one byte too little after its old chain is released.
    excess = free - rounded(len(old)) + rounded(len(prior)) + 1
    if not 1024 < excess < 48 << 20:
        sys.exit(f"Fixture outside supported range ({excess} bytes)")
    source = root / "update.img"
    with source.open("wb") as f:
        f.truncate(96 << 20)
    run("mkfs.vfat", "-F", "32", "-n", "UPDATE", source)
    update = old[:-1] + bytes([old[-1] ^ 1])
    for label, data in (("large", b"MZ" + bytes(excess - 2)), ("fits", update)):
        (root / label).write_bytes(data)
        run("mcopy", "-i", source, root / label, "::" + label + ".efi")
    before = partition_digest(image, size)
    boot_attempt(image, source, "large", "Cannot fit the update")
    if partition_digest(image, size) != before:
        sys.exit("Refusal changed startup partition bytes")
    print("Startup partition identical after refusal", size, "bytes", flush=True)
    if rounded(len(update)) >= excess:
        print("Same-size replacement cannot fit here. No second write attempted.")
    else:
        boot_attempt(image, source, "fits", "The next start uses it")
        if run("mtype", "-i", partition, current) != update or run("mtype", "-i", partition, backup) != old:
            sys.exit("Wrong files after replacement")
        print("New system and previous system matched independently")
