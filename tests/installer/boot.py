#!/usr/bin/env python3
"""Install the default ISO using the keyboard in QEMU. Account setup is required by default.

Needs qemu-system-x86_64, OVMF and Pillow. Only temporary copies go into QEMU.
The serial logs and screenshots stay under OUT. No disk image is accepted as a target.
"""
import argparse
from contextlib import contextmanager
import hashlib
from pathlib import Path
import re
import secrets
import shutil
import struct
import sys
import tempfile
import time

sys.path.append(str(Path(__file__).resolve().parents[1]))
from vm import OUT, VM, disk
import judge


SIZE = 192 << 20
PASS = "setup" + secrets.token_hex(10)   # generated for these temporary guests only
NOTE = "kept" + secrets.token_hex(8)


def require(ok, message):
    if not ok:
        raise AssertionError(message)


def sha(path):
    with path.open("rb") as stream:
        digest = hashlib.sha256()
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
        return digest.hexdigest()


def shot(v, stage):
    v.picture().save(v.name + "-" + stage + ".png")


@contextmanager
def guest(devices, name):
    # VM creates a new copy of the UEFI variables on every invocation.
    v = VM(devices, more="-nic none", name=name, memory=896)
    try:
        yield v
        log = v.log()
        require(b"The gate is open." in Path(v.serial).read_bytes(), "Missing UEFI entry")
        require(not re.search(r"gate is shut| stopped: (?!0\b|43\b)|does not answer", log),
                "Unexpected system stop in " + v.serial)
    finally:
        v.end()


def expect(v, message, after=0, timeout=180):
    """Do not let an earlier review or prompt satisfy a later one."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        log = v.log()[after:]
        if message in log:
            return
        if not v.on() or "gate is shut" in log:
            break
        time.sleep(.1)
    raise AssertionError(f"{message!r} missing in {v.serial}\n{v.log()[-1200:]}")


def extra(path, index):
    return (f" -drive format=raw,file={path},if=none,id=d{index}"
            f" -device virtio-blk-pci,drive=d{index}")


def writes(v):
    # Byte equality alone misses writes of zero to a zero-filled target.
    stats = v.do("info blockstats")
    count = dict(re.findall(r"^(cd|d[01]):.*?\bwr_operations=(\d+)", stats, re.M))
    require(set(count) == {"cd", "d0", "d1"}, "Missing QEMU block counters")
    result = tuple(int(count[key]) for key in ("cd", "d0", "d1"))
    print("QEMU write operations (CD, unrelated, target)", result, flush=True)
    return result


def live_cd(source, other, target):
    return (f"-drive file={source},format=raw,media=cdrom,readonly=on,if=none,id=cd"
            " -device ahci,id=a0 -device ide-cd,bus=a0.0,drive=cd,bootindex=0"
            + extra(other, 0) + extra(target, 1))


def install(source, other, target, prefix):
    with target.open("xb") as out:
        out.truncate(SIZE)
    # Match target size and bus, but give this disk data without a partition table.
    with other.open("xb") as out:
        out.truncate(SIZE)
        for offset in (0, SIZE // 2, SIZE - 512):
            out.seek(offset)
            out.write(b"Leave this disk alone")
    before = {p: sha(p) for p in (source, other, target)}
    with guest(live_cd(source, other, target), prefix + "-live") as v:
        expect(v, "ready after")
        for index in (0, 1):
            require(f"disk {index}: virtio disk, 192 MiB" in v.log(), "Missing virtio disk")
        v.open("install tail")
        expect(v, "Installer ready")
        shot(v, "choices")
        for action in ("wrong disk", "cancel after scan", "commit"):
            start = len(v.log())
            v.key("down")
            v.key("ret")
            expect(v, "Installer review disk 1", start)
            shot(v, "review")
            if action == "wrong disk":
                v.type("install 0\n")
                expect(v, "Installer confirmation mismatch", start)
                v.key("esc")
                expect(v, "Installer cancelled", start)
            if action == "cancel after scan":
                v.type("install 1\n")
                expect(v, "Installer scan complete", start)
                v.key("esc")
                expect(v, "Installer cancelled", start, timeout=15)
            for path in before:
                require(sha(path) == before[path], f"{path.name} changed before consent")
            require(writes(v) == (0, 0, 0), "Write issued before confirmation")
        v.type("install 1\n")
        expect(v, "Installer verified disk 1", start, timeout=360)
        cd, unrelated, installed = writes(v)
        require(cd == unrelated == 0 and installed > 0, "Unexpected disk writes")
        shot(v, "done")
    for path in (source, other):
        require(sha(path) == before[path], f"{path.name} changed during installation")
        print(path.name, "SHA-256 unchanged", before[path], flush=True)
    efi = judge.source_efi(source)
    judge.check(target, efi)
    original = sha(target)
    count = judge.mutations(target, efi)
    require(sha(target) == original, "Mutation test changed the disk")
    print(f"Independent reader rejected {count} damaged copies", flush=True)
    print("Verified the installed EFI and partition layout before first boot", flush=True)


def export_disk(path):
    # Standard 1.44 MiB FAT12 geometry. One empty file for a copy from the second boot.
    data = bytearray(2880 * 512)
    data[:11] = b"\xeb\x3c\x90" + b"TBTEST  "
    struct.pack_into("<HBHBHHBHHH", data, 11, 512, 1, 1, 2, 224, 2880, 240, 9, 18, 2)
    data[38] = 0x29
    data[43:62] = b"REPLAY     FAT12   "
    data[510:512] = b"\x55\xaa"
    for sector in (1, 10):
        data[sector * 512:sector * 512 + 3] = b"\xf0\xff\xff"
    data[19 * 512:19 * 512 + 12] = b"NOTE    TXT\x20"
    path.write_bytes(data)


def check_export(path):
    data = path.read_bytes()
    cluster, size = struct.unpack_from("<HI", data, 19 * 512 + 26)
    expected = (NOTE + "\n").encode()
    require(2 <= cluster < 2849 and size == len(expected), "Missing exported note")
    at = (33 + cluster - 2) * 512
    require(data[at:at + size] == expected, "Note differs after cold boot")


def terminal(v, command):
    v.open("terminal")
    v.type(command + "\n")
    time.sleep(2)
    shot(v, "terminal")
    v.type("off\n")
    v.p.wait(timeout=45)
    require(v.p.returncode == 0, "Guest did not shut down cleanly")


def cold_boot(target, prefix, setup):
    system = disk(target, keep=True)
    with guest(system, prefix + "-cold") as v:
        if not setup:
            expect(v, "ready after")
            shot(v, "desk")
            print("Cold boot without the CD succeeded. Setup and persistence were not tested.")
            if "stay in memory only" in v.log():
                print("Warning: this image fell back to temporary storage.")
            return
        expect(v, "Account setup ready")
        expect(v, "Account prompt 0")
        require("ready after" not in v.log(), "Desktop opened before setup")
        shot(v, "setup")
        # Interrupt setup before the first user is created.
    with guest(system, prefix + "-setup") as v:
        expect(v, "Account setup ready")
        expect(v, "Account prompt 0")
        require("ready after" not in v.log(), "Interrupted setup opened the desktop")
        for line in ("finch", PASS, PASS):
            v.type(line + "\n")
            time.sleep(.5)
        expect(v, "ready after")
        terminal(v, "write /notes/kept.txt " + NOTE)
    # Attach a blank export disk only after the creation VM has exited.
    out = target.with_name("replay.img")
    export_disk(out)
    with guest(system + extra(out, 1), prefix + "-login") as v:
        expect(v, "Account prompt 1")
        require("ready after" not in v.log(), "Desktop opened before sign-in")
        v.type(PASS + "\n")
        expect(v, "ready after")
        terminal(v, "cp /notes/kept.txt /disks/REPLAY/NOTE.TXT")
    check_export(out)
    print("Setup resumed, sign-in worked and the saved note matched after reboot.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("iso", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--expect-setup", dest="expect_setup", action="store_true", default=True,
                      help="require account creation, reboot and note recovery (default)")
    mode.add_argument("--firmware-only", dest="expect_setup", action="store_false",
                      help="development only, boot a pre-account branch with temporary storage")
    args = parser.parse_args()
    require(args.iso.is_file() and args.iso.stat().st_size <= 257 << 20,
            "Use a regular, model-free ISO file")
    with tempfile.TemporaryDirectory(prefix="installer-") as directory:
        base = Path(directory)
        require(not re.search(r"[,\s]", directory + OUT), "Use simple temporary and OUT paths")
        print("Evidence prefix", Path(OUT) / base.name, flush=True)
        source, other, target = (base / n for n in ("source.iso", "other.img", "target.img"))
        shutil.copyfile(args.iso, source)
        install(source, other, target, base.name)
        cold_boot(target, base.name, args.expect_setup)


if __name__ == "__main__":
    main()
