"""Private profile interruptions and refusal checks on one disposable QEMU disk.

Run python3 tests/profile_interrupt.py unused.iso with OVMF, QEMU and cryptography.
The first interruption kills QEMU during actual enrollment. On the retry,
blkdebug refuses the primary header write. Other cases model corruption on
the stopped disk. No physical power-cut guarantee follows.
"""
from contextlib import contextmanager
import hashlib
import mmap
from pathlib import Path
import struct
import sys
import tempfile
import time

import profile_media as media
import vm

# Public test data for an account created by this test only.
PASSWORD = "April7@thewoods!"
MARKERS = (b"songbird443.txt", b"cloudbird990gold")
EMPTY = b"TBSETUP2" + bytes(504)
OPENED = ("Desktop unlocked", "Private files opened", "ready after", "console ready")
STOPPED = "Private storage unavailable"


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def wait(v, message):
    require(v.until(message + "|stopped:|Ending this session|ready after|" + STOPPED, 100)
            and message in v.log(), "Expected " + message + "\n" + v.log()[-700:])


@contextmanager
def boot(image, fail_primary=None):
    drive = vm.disk(image, keep=True)
    if fail_primary is not None:
        drive = (f"-drive driver=raw,file.driver=blkdebug,file.image.driver=file,file.image.filename={image},"
                 "file.inject-error.0.event=none,file.inject-error.0.iotype=write,"
                 f"file.inject-error.0.sector={fail_primary},file.inject-error.0.errno=5,"
                 "file.inject-error.0.once=off,file.inject-error.0.immediately=off,if=none,id=d0 "
                 "-device virtio-blk-pci,drive=d0,bootindex=0,rerror=report,werror=report")
    v = vm.VM(drive, more="-nic none", name="interrupt")
    try:
        yield v
    finally:
        v.end()
    require(PASSWORD not in v.log(), "Synthetic password was logged")


def digest(image):
    with image.open("rb") as f:
        return hashlib.file_digest(f, "sha256").digest()


def replace(image, at, data):
    with image.open("r+b") as f:
        f.seek(at)
        old = f.read(len(data))
        require(len(old) == len(data), "Edit outside test image")
        f.seek(at)
        require(f.write(data) == len(data), "Incomplete edit")
    return old


def enroll(v):
    wait(v, "Account prompt 0")
    time.sleep(.5)
    v.type("Raven\n" + PASSWORD + "\n" + PASSWORD + "\n")


def interrupted(image, first, blocks):
    with boot(image) as v:
        enroll(v)
        wait(v, "Preparing private files")
        v.p.kill()
        v.p.wait(timeout=10)
    pending = bytearray(512)
    pending[:8] = b"TBMAKE02"
    struct.pack_into("<Q", pending, 16, blocks)
    pending[480:] = hashlib.sha256(pending[:480]).digest()
    with media._image(image, mmap.ACCESS_READ) as raw:
        require(raw[first:first + 512] == EMPTY and raw[first + 2048:first + 2560] == pending,
                "Missed pending enrollment interruption")
    print("PASS interrupted enrollment after the pending record reached disk", flush=True)
    with boot(image, first // media.SECTOR) as v:
        enroll(v)
        wait(v, STOPPED)
        require(not any(message in v.log() for message in OPENED + ("Account saved",)), "Failed write accepted")
    with media._image(image, mmap.ACCESS_READ) as raw:
        header = raw[first + 2048:first + 2560]
        media._unwrap(header, 0, blocks, PASSWORD.encode())
        require(raw[first:first + 512] == EMPTY, "Expected only the mirror to be committed")
    print("PASS retry committed only the mirror, failed primary write kept desktop closed", flush=True)

    before = digest(image)
    with boot(image) as v:
        wait(v, "Account prompt 1")
        require(digest(image) == before, "Premature repair before sign-in")
        v.type(PASSWORD + "\n")
        wait(v, "ready after")
        require("Private files opened" in v.log() and "Account saved" not in v.log(), "Owner not recovered")
        time.sleep(1.3)
        v.open("term")
        v.type("write /notes/songbird443.txt cloudbird990gold\n")
        time.sleep(.75)
    with media._image(image, mmap.ACCESS_READ) as raw:
        require(raw[first:first + 512] == header, "Original owner header was not restored")
    print("PASS recovered committed mirror and stored live markers", verify(image), flush=True)


def verify(image):
    return media.check(image, 0, PASSWORD.encode(), MARKERS)


def refuse(image, label, at, changed, login):
    old = replace(image, at, changed)
    require(old != changed, "No change in " + label)
    before = digest(image)
    with boot(image) as v:
        if login:
            wait(v, "Account prompt 1")
            time.sleep(.5)
            v.type(PASSWORD + "\n")
        wait(v, STOPPED)
        time.sleep(1)
        forbidden = OPENED + ("Account prompt 0", "Preparing private files", "Account saved")
        require(v.on() and not any(message in v.log() for message in forbidden), label + " opened a session")
    require(before == digest(image), label + " changed the disk")
    replace(image, at, old)
    print("PASS refused without a desktop or writes:", label, flush=True)


def run(image):
    with media._image(image, mmap.ACCESS_READ) as raw:
        first, _, blocks, *_ = media._layout(raw)
    interrupted(image, first, blocks)
    with media._image(image, mmap.ACCESS_READ) as raw:
        header = raw[first:first + 512]
        key = media._unwrap(header, 0, blocks, PASSWORD.encode())
        start = first + media.BLOCK
        read, _ = media._reader(raw, start, blocks, key)
        entries, _, _, applied = media._directory(read, blocks)
        # The last log entry is validated against its contents at mount.
        # A background journal file may have landed after the marker file.
        tail = read(1 + applied)
        path = tail[152:152 + struct.unpack_from("<H", tail, 28)[0]]
        require(media._u32(tail, 16) == 1 and media._u32(entries[path], 28) > 0, "Expected file data at log tail")
        data = media._u32(entries[path], 32)
    original = digest(image)
    refuse(image, "missing owner", first, bytes(4096), False)
    bad = bytearray(4096)
    bad[:512] = bad[2048:2560] = header[:-1] + bytes([header[-1] ^ 1])
    refuse(image, "bad digest in both owner headers", first, bad, False)
    refuse(image, "erased journal entry", start + (1 + applied) * media.RECORD, bytes(media.RECORD), True)
    refuse(image, "erased last-write data", start + data * media.RECORD, bytes(media.RECORD), True)
    require(original == digest(image), "Fixture changed during refusal tests")

    print("PASS original data still present after undoing fixture edits", verify(image), flush=True)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    with tempfile.TemporaryDirectory(prefix="private-interrupt-") as folder:
        vm.OUT = folder + "/"
        run(media.prepare(sys.argv[1], Path(folder) / "fixture.img"))
