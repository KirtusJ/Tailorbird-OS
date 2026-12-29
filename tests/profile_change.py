"""Password change and a refused header write, on a disposable installed profile.

Usage: python3 tests/profile_change.py made.iso (requires QEMU blkdebug).
The credentials are fixed, synthetic data. No production account is involved.
"""
import mmap
from pathlib import Path
import sys
import tempfile
import time

from accounts import OWNER, WRONG, demand, leave, lines, login, reached, shot
import profile_media as media
from profile_interrupt import boot

FIRST = "peregrine spring 29"
SECOND = "winter finch on pine"
MARKERS = [b"kept593.txt", b"bluewing632"]


def records(image):
    with media._image(image, mmap.ACCESS_READ) as raw:
        start, _, size, *_ = media._layout(raw)
        return (start // 512, size, raw[start:start + 512], raw[start + 2048:start + 2560])


def change(v, current, new, test_previous=False):
    reached(v, "Account prompt 1")
    time.sleep(.4)
    v.key("f3")
    reached(v, "Account prompt 9")
    if test_previous:
        v.type(WRONG + "\n")
        reached(v, "Account prompt 9", 2)
        demand("Account prompt 8" not in v.log(), "wrong current password accepted")
    v.type(current + "\n")
    reached(v, "Account prompt 8")
    demand("Private files opened" not in v.log(), "credential change opened the desktop early")
    shot(v, "new-password")
    v.type(new + "\n" + new + "\n")


def run(image):
    with boot(image) as v:
        login(v, 0, f"Raven\n{OWNER}\n{OWNER}\n")
        v.open("term")
        lines(v, "write /notes/kept593.txt bluewing632")
        leave(v)
    sector, size, original, backup = records(image)
    demand(original == backup, "original wrappers disagree")
    original_key = media._unwrap(original, 0, size, OWNER.encode())
    media.check(image, 0, OWNER.encode(), MARKERS)

    with boot(image, sector) as v:
        change(v, OWNER, FIRST, test_previous=True)
        reached(v, "Private storage unavailable")
        demand("ready after" not in v.log() and "Account password changed" not in v.log(),
               "failed primary update reported success")
    _, _, old, committed = records(image)
    demand(old == original and committed != old, "write refusal did not leave a committed mirror")
    demand(media._unwrap(committed, 0, size, FIRST.encode()) == original_key,
           "mirror does not open the existing profile")
    print("PASS old credential checked. Refused primary update did not report success.", flush=True)

    with boot(image) as v:
        reached(v, "Account prompt 1")
        time.sleep(.4)
        v.type(OWNER + "\n")
        reached(v, "Account prompt 2")
        demand(records(image)[2] == original, "unauthenticated primary repair")
        login(v, 2, FIRST + "\n")
        leave(v)
    media.check(image, 0, FIRST.encode(), MARKERS)
    print("PASS committed new credential required after interruption. Live file and mirror recovered.", flush=True)

    with boot(image) as v:
        change(v, FIRST, SECOND)
        reached(v, "Account password changed")
        reached(v, "ready after")
        time.sleep(1.2)
        v.key("ctrl-alt-l")
        reached(v, "Desktop locked")
        v.type(FIRST + "\n")
        time.sleep(2)
        demand(v.log().count("Desktop unlocked") == 1, "old credential unlocked new session")
        v.type(SECOND + "\n")
        reached(v, "Desktop unlocked", 2)
        leave(v)
    _, _, current, mirror = records(image)
    demand(current == mirror and media._unwrap(current, 0, size, SECOND.encode()) == original_key,
           "change did not preserve the shelf key")
    with boot(image) as v:
        login(v, 1, SECOND + "\n")
        v.open("term")
        lines(v, "cat /notes/kept593.txt")
        shot(v, "after-change")
        leave(v)
    media.check(image, 0, SECOND.encode(), MARKERS, (OWNER.encode(), FIRST.encode()))
    print("PASS second change, lock, cold login and independent decrypted file readback.", flush=True)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        run(media.prepare(Path(sys.argv[1]), Path(tmp) / "private.img"))
