"""Four private users, no fifth slot, retry and change on the fourth.

Usage: python3 tests/profile_four.py made.iso
Uses only synthetic names and passwords in a disposable installer fixture.
"""
import hashlib
from pathlib import Path
import sys
import tempfile
import time

from accounts import OWNER, OTHER, WRONG, boot, demand, leave, lines, login, reached, shot
import profile_media as media

USERS = ["Raven", "Finch", "Jay_2", "Northern-yellow_warbler4"]
PASSWORDS = [OWNER, OTHER, "Westwind 473129", "Autumn skies above 34"]
CHANGED = "White pines east 51"
MARKS = [f"home{i}swift389" for i in range(4)]


def verify(image, passwords):
    for slot, password in enumerate(passwords):
        missing = [m.encode() for j, m in enumerate(MARKS) if j != slot]
        print(media.check(image, slot, password.encode(), [MARKS[slot].encode()], missing), flush=True)


def enroll(image, i):
    with boot(image, "new" + str(i)) as v:
        if i:
            reached(v, "Account prompt 1")
            time.sleep(.5)
            v.key("f2")
            reached(v, "Account prompt 5")
            v.type(OWNER + "\n")
        text = f"{USERS[i]}\n{PASSWORDS[i]}\n{PASSWORDS[i]}\n"
        login(v, 4 if i else 0, text)
        v.open("term")
        lines(v, "write /notes/same.txt " + MARKS[i], "cat /notes/same.txt")
        shot(v, "new" + str(i))
        leave(v)


def last(image, change):
    with boot(image, "four-change" if change else "four-retry") as v:
        reached(v, "Account prompt 1")
        time.sleep(.5)
        v.key("f2")
        v.key("up")
        time.sleep(.5)
        demand("Account prompt 5" not in v.log(), "fifth slot offered")
        if change:
            v.key("f3")
            reached(v, "Account prompt 9")
            v.type(PASSWORDS[-1] + "\n")
            login(v, 8, CHANGED + "\n" + CHANGED + "\n")
            demand("Account password changed" in v.log(), "change not committed")
        else:
            # After a wrong password the keyboard focus stays with this account.
            v.type(WRONG + "\n")
            reached(v, "Account prompt 2")
            time.sleep(.5)
            shot(v, "four-retry")
            login(v, 2, CHANGED + "\n")
        v.open("term")
        lines(v, "cat /notes/same.txt")
        shot(v, "four-changed" if change else "four-cold")
        leave(v)


if __name__ == "__main__":
    iso = Path(sys.argv[1])
    print("Guest image", hashlib.sha256(iso.read_bytes()).hexdigest(), flush=True)
    with tempfile.TemporaryDirectory() as tmp:
        image = media.prepare(iso, Path(tmp) / "private.img")
        for i in range(4):
            enroll(image, i)
        verify(image, PASSWORDS)
        last(image, True)
        last(image, False)
        verify(image, PASSWORDS[:3] + [CHANGED])
        print("PASS four distinct files at one path, no fifth slot, password change and retry for user four.")
