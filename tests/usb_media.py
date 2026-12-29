#!/usr/bin/env python3
"""Cold boot a test image with three disposable 16 MiB USB disks.

Build with tests/image_with.sh HUMBOLDT KERNEL tests/programs/usb_media.txt IMAGE.
Run python3 tests/usb_media.py IMAGE. Never run a test image on hardware.
"""
import re
import sys
import tempfile
from pathlib import Path

from vm import VM, disk

offset = 400 * 512
with tempfile.TemporaryDirectory() as directory:
    expected = {}
    more = "-device qemu-xhci,id=media"
    for tag in range(3):
        path = Path(directory) / f"fixture-{tag}.raw"
        data = bytearray(16 << 20)
        data[offset:offset + 19] = b"TEST-ONLY-USB-2026" + bytes([tag])
        path.write_bytes(data)
        if tag == 0:
            data[offset + 19] = 77
        expected[path] = data
        more += f" -drive if=none,file={path},format=raw,id=u{tag}"
        if tag == 1:
            more += ",readonly=on"
        more += f" -device usb-storage,bus=media.0,drive=u{tag}"
        if tag == 2:
            more += ",logical_block_size=4096,physical_block_size=4096"
    vm = VM(disk(sys.argv[1]), more=more, name="usb-media", memory=768)
    try:
        vm.until("MEDIA: (done|wrong)", 120)
        retired = "RETIRE: blocked while reserved, released and retired" in vm.log()
        observed = sorted(re.findall(r"MEDIA: (\d+ \d+ \d+)", vm.log()))
    finally:
        vm.end()
    for path, data in expected.items():
        if path.read_bytes() != data:
            sys.exit(f"Wrong final bytes on {path.name}, guest reports {observed}")
    if observed != ["0 0 1", "1 1 0", "2 2 0"]:
        sys.exit(f"Wrong media status or write result: {observed}")
    if not retired:
        sys.exit("Reservation, ejection or retirement was not observed")
    print("Reserved disk stayed mounted. Ejected disk refused a new reservation.")
    print("USB writer changed exactly one byte. Protected and 4096-byte disks stayed identical.")
