#!/usr/bin/env python3
"""Boot a disposable Shop test disk four times without a network card.

After tools/make.sh, run python3 tests/shop.py ../humboldt/humboldt.
Needs qemu-system-x86_64 and OVMF. Set OVMF_DIR for a custom installation.
The observer fills the guest disk to test refusal both at zero free bytes and
when only the package files fit. Never boot this fixture for work.
"""
from pathlib import Path
import argparse
import hashlib
import os
import re
import shutil
import subprocess
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]


def build(humboldt, disk):
    manifest = (ROOT / "system.txt").read_text()
    start = "program start programs/start.txt\n"
    if manifest.count(start) != 1:
        raise ValueError("Unexpected startup manifest")
    test = "program start tests/programs/shop_try.txt\nprogram start_ programs/start.txt\n"
    cmd = [humboldt, "run", "build.txt", "-", "--read", ".", "--allow", "programs",
           "--allow", "log", "--memory", "1800000000", "--steps", "1000000000000",
           "--output", disk]
    run = subprocess.run(cmd, cwd=ROOT, input=manifest.replace(start, test).encode(), capture_output=True)
    if run.returncode:
        raise RuntimeError((run.stdout + run.stderr)[-2000:].decode(errors="replace"))
    print("Test image", hashlib.sha256(disk.read_bytes()).hexdigest(), flush=True)


def guest_options(disk, nvram, log, memory=1536):
    """Start with clean UEFI variables, a writable test disk and no network."""
    fw = Path(os.environ.get("OVMF_DIR", "/usr/share/OVMF"))
    shutil.copy(fw / "OVMF_VARS_4M.fd", nvram)
    return ["qemu-system-x86_64", "-machine", "q35", "-m", str(memory), "-cpu", "max",
           "-smp", "2", "-accel", "tcg,thread=multi", "-nic", "none", "-display", "none",
           "-drive", f"if=pflash,format=raw,readonly=on,file={fw / 'OVMF_CODE_4M.fd'}",
           "-drive", f"if=pflash,format=raw,file={nvram}",
           "-drive", f"if=none,format=raw,file={disk},id=d0",
           "-device", "virtio-blk-pci,drive=d0,bootindex=0",
           "-serial", f"file:{log}", "-monitor", "stdio", "-no-reboot"]


def boot(disk, number):
    log = disk.with_suffix(f".{number}.log")
    cmd = guest_options(disk, disk.with_suffix(".vars"), log)
    with subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL) as vm:
        sent = False
        end = time.monotonic() + 180
        try:
            while vm.poll() is None and time.monotonic() < end:
                time.sleep(.15)
                serial = log.read_bytes().decode(errors="replace") if log.exists() else ""
                if re.search(r"SHOPTEST FAIL|stopped: (?!0\b)| is started again|fault in ", serial):
                    break
                if not sent and "SHOPTEST SPACE\n" in serial:
                    vm.stdin.write(b"sendkey spc 80\n")
                    vm.stdin.flush()
                    sent = True
                if f"SHOPTEST DONE {number}\n" in serial:
                    if number in (1, 3) and not sent:
                        break
                    print(f"Boot {number}\n" + serial.split("The gate is open.")[-1].strip(), flush=True)
                    return
            detail = log.read_text(errors="replace") if log.exists() else "no log"
            raise RuntimeError(f"Boot {number} failed\n" + detail)
        finally:
            if vm.poll() is None:
                try:
                    vm.communicate(b"quit\n", timeout=10)
                except subprocess.TimeoutExpired:
                    vm.kill()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("humboldt", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "shop.img"
        build(args.humboldt.resolve(), path)
        for phase in (1, 2, 3, 4):
            boot(path, phase)
    print("PASS Shop offline install, isolated windows, repair, removal and data across four boots")
