#!/usr/bin/env python3
"""Exercise the Terminal EFI update and firmware recovery on a disposable live disk.

Run python3 tests/powercut/maintenance.py BASE.iso [NEW.iso] on an x86-64
Linux host with QEMU, OVMF with an English serial menu,
mtools and dosfstools. Both inputs must be trusted, freshly built images.
Omit NEW.iso for a same-version reinstall. The test never mounts a partition.
"""
import argparse
import hashlib
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

sys.path.insert(1, str(Path(__file__).resolve().parents[1]))
from same_version import catalogue
from guest import boot, require
from run import digest, SECTOR


BOOT = "::/EFI/BOOT/BOOTX64.EFI"
PREVIOUS = "::/EFI/BOOT/BEFORE.EFI"
NOTE = b"three-feathers\n"
PREF = b"plain\n"
UPDATE = "boot /disks/NEW/current.efi\n"


def command(*args, data=None):
    return subprocess.run(args, input=data, stdout=subprocess.PIPE, check=True).stdout


def esp(image):
    return str(image) + "@@1M"


def read(volume, name):
    return command("mtype", "-i", volume, name)


def chain(image, name=BOOT):
    return command("mshowfat", "-i", esp(image), name).decode().strip().split(" ", 1)[1]


def allocation(image):
    # build.txt, fat(): one 512-byte sector per FAT32 cluster, two tables.
    with image.open("rb") as f:
        f.seek(1 << 20)
        record = f.read(SECTOR)
        require(record[11:14] == b"\0\2\1" and record[16] == 2, "Unexpected ESP layout")
        reserved = int.from_bytes(record[14:16], "little")
        sectors = int.from_bytes(record[32:36], "little")
        length = int.from_bytes(record[36:40], "little")
        count = sectors - reserved - 2 * length
        f.seek((1 << 20) + reserved * SECTOR)
        table = f.read(length * SECTOR)
        equal = table == f.read(length * SECTOR)
        # Native integers here are little-endian on the x86-64 test host.
        return f.tell(), memoryview(table).cast("I")[2:2 + count], equal


def clusters(data):
    return (len(data) + SECTOR - 1) // SECTOR


def budget(image, old, new):
    # The active and previous loaders remain allocated until replacement.
    _, table, equal = allocation(image)
    available = table.tolist().count(0) + clusters(old)
    require(equal and available == len(table) - 3, "Expected a fresh live image")
    need = 2 * clusters(old) + clusters(new) + 1  # Allow for BOOT directory expansion.
    print("EFI clusters needed", need, "available", available,
          "same-size ceiling in bytes", (available - 1) // 3 * SECTOR, flush=True)
    require(need <= available, "Insufficient space to stage the selected update")


def verify_cut(system, new):
    # On this fresh image written() begins staging at the first free
    # cluster after the backup. Verify the actual data, not just log size.
    start, table, equal = allocation(system)
    require(equal, "FAT copies disagree after interruption")
    first = table.tolist().index(0)
    with system.open("rb") as f:
        f.seek(start + first * SECTOR)
        partial = f.read(len(new))
    require(partial[:65536] == new[:65536] and partial != new,
            "Did not observe a partially staged replacement")
    print("Verified partial replacement at free cluster", first + 2, flush=True)


def select_previous(guest):
    # Use the highlighted menu item as evidence. A changed language or layout
    # must not silently exercise the ordinary boot path.
    def log():
        return guest.serial.read_text(errors="replace") if guest.serial.exists() else ""

    end = time.monotonic() + 30
    while "UiApp" not in log():
        require(time.monotonic() < end and "The gate is open." not in log(),
                "Did not enter OVMF setup")
        guest.press("esc", .15)
    last = 0
    for label, keys in [
        ("Boot Maintenance Manager", ["down"] * 3),
        ("Boot From File", ["down"] * 3),
        ("TAILORBIRD,", []),
        ("<EFI>", ["up"]),
        ("<BOOT>", ["up"]),
        ("BEFORE.EFI", ["up"]),
    ]:
        end = time.monotonic() + 12
        while label not in log()[last:]:
            require(time.monotonic() < end, "Missing OVMF menu item " + label)
            time.sleep(.1)
        time.sleep(.5)
        for key in keys:
            guest.press(key, .2)
        highlight = r"\x1b\[40m\x1b\[\d+;\d+H" + re.escape(label)
        while not re.search(highlight, log()[last:]):
            require(time.monotonic() < end, "OVMF did not highlight " + label)
            time.sleep(.1)
        last = len(log())
        guest.press("ret")
    print("Selected BEFORE.EFI in OVMF", flush=True)


def witness(old, new):
    """Pick an observable file to distinguish different builds of the same version."""
    if old == new:
        print("Same-image reinstall. Boot selection is checked through the OVMF menu only.")
        return None
    a, b = catalogue(old), catalogue(new)
    if a["lib/version.txt"][0] != b["lib/version.txt"][0]:
        return None  # Every boot already checks this file.
    choices = [k for k in a.keys() & b.keys()
               if re.fullmatch(r"(?:(?:lib|programs)/)?[A-Za-z0-9_-]+\.txt", k)
               and not a[k][1] and not b[k][1] and a[k][0] != b[k][0]]
    require(choices, "Different loaders lack a distinct observable source file")
    name = min(choices, key=lambda k: (len(a[k][0]) + len(b[k][0]), k))
    print("Same version, comparing /system/" + name, flush=True)
    return name


def stage(phase, system, usb, old, new, evidence):
    cut = phase == "cut"
    trace = system.parent / "writes"
    picker = select_previous if phase == "fallback" else None
    if phase == "retry":
        first = int(re.search(r"<(\d+)", chain(system))[1])
    with boot(system, desktop=True, data_usb=usb, before_desktop=picker,
              trace=trace if cut else None) as guest:
        end = time.monotonic() + 30
        while b"disk 1:" not in guest.serial.read_bytes():
            require(time.monotonic() < end, "USB disk missing")
            time.sleep(.1)
        time.sleep(2)
        guest.press("meta_l-t", 2)
        if cut:
            guest.type("write /notes/update.txt three-feathers\n")
            guest.type("write /settings/voice plain\n")
            guest.type(UPDATE.rstrip())
            before = trace.stat().st_size
            guest.press("ret", 0)
            # Stop after the backup should have reached storage, while the
            # replacement is still being written. The trace includes headers.
            end = time.monotonic() + 90
            while trace.stat().st_size - before < len(old) + len(new) // 4:
                status = guest.proc.poll()
                require(status is None, f"VM ended before update staging, status {status}")
                require(time.monotonic() < end, "No update traffic")
                time.sleep(.005)
            return
        for path, suffix in (("/notes/update.txt", "txt"), ("/settings/voice", "cfg"),
                             ("/system/lib/version.txt", "ver")):
            guest.type(f"cp {path} /disks/NEW/{phase}.{suffix}\n")
        if evidence:
            guest.type(f"cp /system/{evidence} /disks/NEW/{phase}.src\n")
        if phase == "retry":
            # Wait for both FAT copies to release the original loader.
            guest.type(UPDATE)
            end = time.monotonic() + 90
            while True:
                _, table, equal = allocation(system)
                if equal and not table[first - 2]:
                    break
                status = guest.proc.poll()
                require(status is None, f"VM ended before update completion, status {status}")
                require(time.monotonic() < end, "Original loader was not retired")
                time.sleep(.2)
        time.sleep(2)
    require(read(usb, f"::{phase}.txt") == NOTE, phase + " note changed")
    require(read(usb, f"::{phase}.cfg") == PREF, phase + " setting changed")
    booted = catalogue(new if phase == "normal" else old)
    if evidence:
        require(read(usb, f"::{phase}.src") == booted[evidence][0],
                phase + " booted a different build of the same version")
    expected = booted["lib/version.txt"][0]
    require(read(usb, f"::{phase}.ver") == expected, phase + " booted a different version")
    version = re.search(rb'OS_VERSION = "([^"]+)"', expected)[1].decode()
    print(phase, version, "note, voice preference and version match", flush=True)


def exercise(folder, base, candidate):
    system, usb = folder / "live.img", folder / "transfer.img"
    command("cp", "--sparse=always", base, system)
    system.chmod(0o600)  # Read-only source ISOs still need a writable test copy.
    old = read(esp(base), BOOT)
    new = read(esp(candidate), BOOT)
    print("EFI", hashlib.sha256(old).hexdigest(), "to", hashlib.sha256(new).hexdigest(),
          "same bytes" if old == new else "different bytes", flush=True)
    budget(system, old, new)
    evidence = witness(old, new)
    with usb.open("xb") as f:
        f.truncate(64 << 20)
    command("mkfs.vfat", "-F", "32", "-n", "NEW", usb)
    command("mcopy", "-i", usb, "-", "::current.efi", data=new)
    original = chain(system)
    stage("cut", system, usb, old, new, evidence)
    trace = folder / "writes"
    print("Stopped guest after", trace.stat().st_size, "trace bytes including headers", flush=True)
    require(trace.stat().st_size < len(old) + len(new), "Missed the requested cut")
    trace.unlink()
    require(chain(system) == original and read(esp(system), BOOT) == old,
            "Interrupted staging changed the active loader")
    require(read(esp(system), PREVIOUS) == old, "No intact previous loader at the cut")
    verify_cut(system, new)
    stage("retry", system, usb, old, new, evidence)
    updated = chain(system)
    require(updated != original, "No replacement was observed")
    require(read(esp(system), BOOT) == new and read(esp(system), PREVIOUS) == old,
            "Unexpected EFI bytes after retry")
    _, table, equal = allocation(system)
    require(equal and len(table) - table.tolist().count(0) == 3 + clusters(old) + clusters(new),
            "Unexpected EFI allocation after retry")
    print("Active chain", original, "to", updated, "previous", chain(system, PREVIOUS), flush=True)
    stage("normal", system, usb, old, new, evidence)
    stage("fallback", system, usb, old, new, evidence)
    require(chain(system) == updated and read(esp(system), BOOT) == new,
            "One-time boot changed the default loader")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("candidate", type=Path, nargs="?")
    args = parser.parse_args()
    candidate = args.candidate or args.base
    inputs = {path.resolve() for path in (args.base, candidate)}
    require(all(p.is_file() for p in inputs), "Expected ordinary image files")
    before = {p: digest(p) for p in inputs}
    print("Base", before[args.base.resolve()], "candidate", before[candidate.resolve()], flush=True)
    try:
        with tempfile.TemporaryDirectory(prefix="d09-") as temporary:
            exercise(Path(temporary), args.base.resolve(), candidate.resolve())
    finally:
        require(all(digest(p) == h for p, h in before.items()), "Input changed")
        print("Source image hashes unchanged", flush=True)
    print("Verified one interrupted staging, retry, normal boot and manual fallback on live media")


if __name__ == "__main__":
    main()
