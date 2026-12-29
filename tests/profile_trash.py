"""Move a document to Trash and restore it through Files on a private test disk.

Usage: python3 tests/profile_trash.py made.iso
Default QEMU 1280 x 800 guest. Only synthetic credentials and test data.
"""
import hashlib
import mmap
from pathlib import Path
import sys
import tempfile
import time

from accounts import OWNER, boot, demand, leave, lines, login, shot
import profile_media as media

NAME = b"orchard832.txt"
BODY = b"recoveredwind673"
COPY = b"orchardbackup914.txt"


def check(image, trashed):
    print(media.check(image, 0, OWNER.encode(), [NAME, BODY, COPY]), flush=True)
    with media._image(image, mmap.ACCESS_READ) as raw:
        first, _, blocks, *_ = media._layout(raw)
        key = media._unwrap(raw[first:first + 512], 0, blocks, OWNER.encode())
        read, _ = media._reader(raw, first + media.BLOCK, blocks, key)
        entries, start, *_ = media._directory(read, blocks)
        files = dict(media._files(entries, start, blocks, read))
    original = b"/notes/" + NAME
    saved = b"/trash/1/" + NAME
    path, absent = (saved, original) if trashed else (original, saved)
    demand(path in files and absent not in files, "unexpected path after moving the file")
    demand(files[path].rstrip(b"\n") == BODY == files[b"/notes/" + COPY].rstrip(b"\n"),
           "original and copy differ")
    demand((original in files.get(b"/trash/list", b"")) == trashed, "stale Trash list")
    print("PASS offline Trash and copy" if trashed else "PASS restored original and copy", flush=True)


def run(image):
    with boot(image, "trash") as v:
        login(v, 0, f"Raven\n{OWNER}\n{OWNER}\n")
        v.open("term")
        lines(v, f"write /notes/{NAME.decode()} {BODY.decode()}",
              f"cp /notes/{NAME.decode()} /notes/{COPY.decode()}",
              f"open files_ /notes/{NAME.decode()}")
        time.sleep(2)
        shot(v, "selected")
        v.key("delete")
        time.sleep(2)
        shot(v, "trashed")
        leave(v)
    check(image, True)
    with boot(image, "restore") as v:
        login(v, 1, OWNER + "\n")
        v.open("term")
        lines(v, "open files_ /trash")
        time.sleep(2)
        v.key("down")
        time.sleep(.6)
        shot(v, "put-back")
        v.click(430, 222)
        time.sleep(2)
        shot(v, "restored")
        leave(v)
    check(image, False)
    with boot(image, "restored") as v:
        login(v, 1, OWNER + "\n")
        v.open("term")
        lines(v, "cat /notes/" + NAME.decode())
        shot(v, "restored-cold")
        leave(v)
    check(image, False)


if __name__ == "__main__":
    iso = Path(sys.argv[1])
    print("Guest image", hashlib.sha256(iso.read_bytes()).hexdigest(), flush=True)
    with tempfile.TemporaryDirectory() as tmp:
        run(media.prepare(iso, Path(tmp) / "private.img"))
