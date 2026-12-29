"""D04 space exhaustion in an unmodified Tailorbird guest on a disposable disk.

Run beside tests/accounts.py with python3 tests/profile_space.py unused.iso.
Requires QEMU, OVMF, Pillow and cryptography. Only the prepared temporary image
receives writes. Set OUT to a fresh folder for the two terminal screenshots.
"""
import hashlib
import mmap
from pathlib import Path
import sys
import tempfile
import time

import accounts as qa
import profile_media as media

# Enter through Terminal with the normal program interface and only /notes access.
# Write bounded chunks down to one block. Create the zero-byte success marker only
# if the overwrite is refused and reading the existing file still returns its bytes.
FILL = ("fn main(a,b,c,d){old=read(b) n=128 i=0 while n>0 and i<100{"
        "if kind(write(join(a,decimal(i)),bytes(n*4096)))==0{n=n/2}else{i+=1}}"
        "if n==0 and kind(write(b,d))==0 and read(b)==old and kind(write(c,bytes(0)))==1"
        " and len(read(c))==0{put(c)}}")
FILE = b"/notes/nest619.txt"
EMPTY = b"/notes/empty701.txt"
SECOND = b"/notes/other197.txt"
NOTES = b"/notes/kept812.txt"
OLD = b"quietwind519\n"
NEW = b"brightsky420\n"


def inspect(image, full):
    with media._image(image, mmap.ACCESS_READ) as raw:
        offset, _, blocks, flags, *_ = media._layout(raw)
        qa.demand(flags & media.PRIVATE, "Not a private disk")
        for marker in (FILE, EMPTY, NOTES, OLD, NEW, b"rejected254", qa.OWNER.encode()):
            qa.demand(raw.find(marker) == -1, "Found private text in the raw image")
        key = media._unwrap(raw[offset:offset + 512], 0, blocks, qa.OWNER.encode())
        read, seen = media._reader(raw, offset + media.BLOCK, blocks, key)
        entries, start, generation, applied = media._directory(read, blocks)
        files = dict(media._files(entries, start, blocks, read))
        left = blocks - start - sum((len(value) + 4095) // 4096 for value in files.values())
    print(f"Verified {len(seen)} records, {len(files)} files, {left} free blocks,"
          f" generation {generation}, {applied} journal entries", flush=True)
    qa.demand(files.get(NOTES) == b"original169\n", "Unrelated file changed")
    qa.demand(files.get(FILE) == (OLD if full else NEW), "Wrong version of the saved file")
    qa.demand(files.get(EMPTY) == b"", "No empty success marker")
    if full:
        qa.demand(left == 0 and SECOND not in files, "Failed to reach the full-disk condition")
        qa.demand(files.get(b"/notes/pad0") == bytes(128 * 4096), "Wrong first filler")
    else:
        qa.demand(left > 0 and b"/notes/pad0" not in files, "Deleted file still occupies storage")
        qa.demand(files.get(SECOND) == b"reopened932\n", "New file missing after making space")


def run(image):
    with qa.boot(image, "full") as v:
        qa.login(v, 0, f"Robin\n{qa.OWNER}\n{qa.OWNER}\n")
        v.open("term")
        qa.lines(v, "write /notes/nest619.txt quietwind519",
                 "write /notes/kept812.txt original169", f'write /notes/probe "{FILL}"',
                 "run /notes/probe =pad =nest619.txt =empty701.txt =rejected254 --read /notes --write /notes")
        time.sleep(8)
        qa.lines(v, "space", "write /notes/nest619.txt rejected254",
                 "write /notes/other197.txt rejected254", "cat /notes/nest619.txt")
        qa.shot(v, "full")
        qa.leave(v)
    inspect(image, True)
    print("PASS saved bytes retained, new data refused and empty file present at zero free blocks", flush=True)

    with qa.boot(image, "space") as v:
        qa.login(v, 1, qa.OWNER + "\n")
        v.open("term")
        qa.lines(v, "space", "cat /notes/nest619.txt", "rm /notes/pad0",
                 "write /notes/nest619.txt brightsky420", "write /notes/other197.txt reopened932",
                 "cat /notes/nest619.txt", "cat /notes/other197.txt", "space")
        qa.shot(v, "space")
        qa.leave(v)
    inspect(image, False)
    print("PASS cold boot, delete, replace and save after reclaiming space", flush=True)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    source = Path(sys.argv[1]).resolve()
    with source.open("rb") as f:
        print("Guest SHA-256", hashlib.file_digest(f, "sha256").hexdigest(), flush=True)
    with tempfile.TemporaryDirectory(prefix="profile-space-") as temp:
        run(media.prepare(source, Path(temp) / "test.img"))
