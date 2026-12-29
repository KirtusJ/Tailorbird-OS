#!/usr/bin/env python3
"""Run the production installer against a scripted disk. No device access.

python3 tests/installer/faults.py ../humboldt/humboldt
The separate image judge checks the bytes. Here we check the disk server's
reservation rules, the order of I/O, and stopping on faults.
"""
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
LIB = HERE.parents[1] / "lib"


def plan():
    # op, saved chunk, sector count, LBA. An odd-sized disk and a two-chunk
    # program exercise partial transfers in both the scan and the copy.
    read, flush, write = 4, 6, 10
    events = []
    slot = 0
    for start, count in [(133120, 8), (4132, 2049), (2048, 2084), (262145 - 33, 33),
                         (2, 32), (1, 1), (0, 1)]:
        verify = []
        for offset in range(0, count, 2048):
            chunk = (slot, min(count - offset, 2048), start + offset)
            events.extend([(read, *chunk), (write, *chunk)])
            verify.append((read, *chunk))
            slot += 1
        events.append((flush, 0, 0, 0))
        events.extend(verify)
    return b"".join(struct.pack("<BBHI", *event) for event in events)


def instrument():
    # Humboldt has no globals. Pass the fixture along existing state and
    # pair the operation with that state at the disk service boundary.
    text = (LIB / "installer.txt").read_text()
    text = re.sub(r"^fn (disk_request|install_crc)\(.*$", "", text, flags=re.M)
    text = re.sub(r"fn install_state\(\) \{\s+s = list\((\d+)\)",
                  r"fn install_state(fixture) { s = list(\1 + 1) s[\1] = fixture", text)
    for name in ("disk_read", "disk_matches"):
        text = text.replace(name + "(", name + "(s, ")
    text = re.sub(r"disk_request\((\w+),", r"disk_request(two(s, \1),", text)
    text = re.sub(r"host\(5, 20, 1[345]\)|now\(\)", "0", text)
    # Keep the real dispatcher, process-token checks and buffer lookup.
    # Supply messages directly, replacing kernel calls and hardware only.
    drive = (LIB.parent / "programs/disk.txt").read_text()
    drive = drive.replace("fn main()", "fn driver_main()").replace("loop { turn(s) }", "loop { turn(s, wait(-1)) }")
    drive = drive.replace("fn turn(s) {\n    m = wait(-1)", "fn turn(s, m) {")
    drive = drive.replace("fn run(", "fn hardware_run(").replace("lives(", "client_alive(s, ")
    drive = re.sub(r"\b(ask|reply|lend|piece|physical)\(", r"mock_\1(", drive)
    return "\n".join([drive, text.replace("use os, disk", ""), (HERE / "faults.txt").read_text()])


def main():
    if len(sys.argv) != 2:
        sys.exit("usage: faults.py HUMBOLDT")
    with tempfile.TemporaryDirectory(prefix="faults-") as tmp:
        for name in ("os.txt", "disk.txt", "devices.txt", "usb.txt"):
            shutil.copyfile(LIB / name, Path(tmp, name))
        Path(tmp, "fixture.txt").write_text(instrument())
        Path(tmp, "test.txt").write_text("use fixture\nfn main(plan) { return trials(plan) }\n")
        Path(tmp, "plan").write_bytes(plan())
        command = [str(Path(sys.argv[1]).resolve()), "run", "test.txt", "plan",
                   "--allow", "log", "--steps", "10000000000", "--memory", "128000000"]
        result = subprocess.run(command, cwd=tmp, capture_output=True, text=True, timeout=30)
        if result.returncode or not result.stdout.startswith("OK "):
            sys.exit(result.stderr[-1600:] + result.stdout)
        print(result.stdout.strip())


if __name__ == "__main__":
    main()
