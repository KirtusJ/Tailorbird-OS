"""D02–04. Boot unmodified guest code on a simulated clean installer handoff.

Usage: python3 tests/accounts.py made.iso [--install]
With --install, run the integrated installer on a disposable 192 MiB disk
beside an equally sized decoy. Otherwise, simulate the first-boot marker.
Needs QEMU, OVMF, Pillow and cryptography. Each run uses a new disk in a
temporary folder. Evidence in OUT includes images of synthetic test data.
"""
from contextlib import contextmanager
import argparse
import hashlib
import shutil
from pathlib import Path
import sys
import tempfile
import time

import profile_media
from vm import VM, OUT, disk

OWNER, OTHER, WRONG = "April7@thewoods!", "Maple shingle 41", "Wrong entry 743"
A = (b"songbird443.txt", b"cloudbird990gold", b"springmock480")
B = (b"sandpiper431.txt", b"reedbird432rain")
PAST = (b"oldriveritem764", b"removed343test", b"sundry453.txt")


def demand(condition, message):
    if not condition:
        raise RuntimeError(message)


def reached(v, text, count=1, seconds=100):
    limit = time.monotonic() + seconds
    while v.on() and time.monotonic() < limit:
        log = v.log()
        if log.count(text) >= count:
            return
        if "Private storage unavailable" in log or "session stopped" in log:
            break
        time.sleep(.1)
    raise RuntimeError(f"Did not observe {text!r} occurrence {count}")


def shot(v, name):
    v.picture().save(Path(OUT) / f"accounts-{name}.png")


@contextmanager
def boot(image, name):
    v = VM(disk(image, keep=True), " -nic none", name="accounts-" + name)
    try:
        yield v
    except BaseException:
        if v.on():
            shot(v, name + "-failure")
        raise
    finally:
        v.end()
        demand(not any(p in v.log() for p in (OWNER, OTHER, WRONG)), "credential in serial output")


def login(v, prompt, text):
    reached(v, "Account prompt " + str(prompt))
    demand("ready after" not in v.log(), "desktop appeared early")
    time.sleep(.4)
    v.type(text)
    reached(v, "Private files opened")
    reached(v, "ready after")
    time.sleep(1.2)


def lines(v, *commands):
    for command in commands:
        v.type(command + "\n")
        time.sleep(.45)


def leave(v):
    # Sign out confirms the restart and asks each open app to close.
    for i in range(2):
        v.key("meta_l")
        time.sleep(.9)
        v.click(360, 595)
        time.sleep(.8)
        if i == 0:
            demand(v.on(), "sign-out did not ask first")
    v.p.wait(timeout=20)  # vm.py starts QEMU with -no-reboot
    demand(v.p.returncode == 0, "abnormal end")


def verify(image, slot, password, expected, absent):
    print(profile_media.check(image, slot, password.encode(), expected, absent), flush=True)


def run(image):
    with boot(image, "owner") as v:
        reached(v, "Account setup ready")
        reached(v, "Account prompt 0")
        shot(v, "welcome")
        login(v, 0, f"Raven\n{OWNER}\n{OWNER}\n")
        v.open("term")
        lines(v, "write /notes/songbird443.txt oldriveritem764",
              "write /notes/songbird443.txt cloudbird990gold",
              "write /notes/sundry453.txt removed343test", "rm /notes/sundry453.txt",
              "write /settings/model-check springmock480", "cat /notes/songbird443.txt")
        shot(v, "written")
        v.key("ctrl-alt-l")
        reached(v, "Desktop locked")
        time.sleep(.4)
        shot(v, "locked")
        v.type(WRONG + "\n")
        time.sleep(2)
        demand(v.log().count("Desktop unlocked") == 1, "wrong unlock accepted")
        v.type(OWNER + "\n")
        reached(v, "Desktop unlocked", 2)
        time.sleep(.4)
        shot(v, "resumed")
        leave(v)
    verify(image, 0, OWNER, A, PAST + B)
    print("Owner enrolled, locked, resumed, signed out. Saved data present. Superseded and deleted items absent.", flush=True)

    with boot(image, "add") as v:
        reached(v, "Account prompt 1")
        time.sleep(.4)
        v.type(WRONG + "\n")
        reached(v, "Account prompt 2")
        demand("Private files opened" not in v.log(), "incorrect login opened files")
        shot(v, "retry")
        v.key("f2")
        reached(v, "Account prompt 5")
        v.type(WRONG + "\n")
        reached(v, "Account prompt 5", 2)
        demand("Account prompt 4" not in v.log(), "user added without owner authorization")
        v.type(OWNER + "\n")
        login(v, 4, f"Finch\n{OTHER}\n{OTHER}\n")
        v.open("term")
        lines(v, "cat /notes/songbird443.txt", "write /notes/sandpiper431.txt reedbird432rain",
              "cat /notes/sandpiper431.txt")
        shot(v, "second")
        leave(v)
    verify(image, 0, OWNER, A, PAST + B)
    verify(image, 1, OTHER, B, A + PAST)
    print("Failed login and owner check stayed closed. Second profile has a separate disk area.", flush=True)

    for slot, password, filename in ((1, OTHER, "sandpiper431"), (0, OWNER, "songbird443")):
        with boot(image, "cold" + str(slot)) as v:
            reached(v, "Account prompt 1")
            time.sleep(.4)
            if slot:
                v.key("down")
            login(v, 1, password + "\n")
            v.open("term")
            lines(v, "cat /notes/" + filename + ".txt")
            shot(v, "cold" + str(slot))
            leave(v)
    verify(image, 0, OWNER, A, PAST + B)
    verify(image, 1, OTHER, B, A + PAST)
    print("Both accounts reopened after separate cold boots. Check screenshots for display contents.", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("iso", type=Path)
    parser.add_argument("--install", action="store_true")
    args = parser.parse_args()
    src = args.iso.resolve()
    print("Guest image", hashlib.sha256(src.read_bytes()).hexdigest(), flush=True)
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / "private.img"
        if args.install:
            sys.path.insert(0, str(Path(__file__).resolve().parent / "installer"))
            from boot import install
            source = Path(tmp) / "source.iso"
            shutil.copyfile(src, source)
            install(source, Path(tmp) / "other.img", target, "accounts-install")
            source.unlink()
        else:
            profile_media.prepare(src, target)
        run(target)
