"""Exercise account prompts and screen locking with QEMU keyboard and pointer events.

Run python3 tests/session.py HUMBOLDT [--short] after building the kernel and hall.
--short changes the two-minute account timer to 30 seconds in the test copy.
Only a disposable build receives the synthetic file-service conversation below.
It tests the actual compositor, launcher and physical input paths, independently
of encryption, installation and the on-disk account format.
"""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

from vm import VM, OUT, disk

ROOT = Path(__file__).resolve().parents[1]
# A test client inside files asks for credentials
# and verifies the exact wire bytes. Credentials below belong to this fixture.
CLIENT = r"""
fn expect_prompt(names, mode, wanted) {
    r = ask(SCREEN | 22 << 8, names, mode, nil)
    if kind(r) != 2 or r != wanted { stop("unexpected account response") }
}
fn session_fixture() {
    while not host(5, 26, SCREEN) { sleep(50000000) }
    if kind(ask(SCREEN | 23 << 8, nil, nil, nil)) != 0 { stop("early acceptance") }
    first = "\x05RavenApril7@thewoods!"
    second = "\x05FinchMaple shingle 41"
    expect_prompt("", 0, first)
    expect_prompt("Raven", 1, first)
    expect_prompt("Raven", 1, "\x00")
    expect_prompt("Raven", 5, "\x00")
    expect_prompt("Raven", 1, "\x00")
    expect_prompt("Raven", 5, first)
    if kind(ask(SCREEN | 23 << 8, nil, nil, nil)) != 0 { stop("owner approval opened the desktop") }
    expect_prompt("Raven", 4, "\x00")
    expect_prompt("Raven", 1, "\x00")
    expect_prompt("Raven", 5, first)
    expect_prompt("Raven", 4, second)
    expect_prompt("Raven\nFinch", 1, "\x05FinchInvalid phrase 1")
    expect_prompt("Raven\nFinch", 2, second)
    names = "Raven\nFinch"
    change = "\x00Finch"
    expect_prompt(names, 1, change)
    expect_prompt("Finch", 9, "\x00")
    expect_prompt(names, 1, change)
    expect_prompt("Finch", 9, "\x05FinchInvalid phrase 1")
    if kind(ask(SCREEN | 23 << 8, nil, nil, nil)) != 0 { stop("current password opened the desktop") }
    expect_prompt("Finch", 9, second)
    expect_prompt("Finch", 8, "\x00")
    expect_prompt(names, 1, change)
    expect_prompt("Finch", 9, second)
    expect_prompt("Finch", 8, "\x00")
    expect_prompt("Raven\nFinch\nGull\nWren", 1, change)
    expect_prompt("Finch", 9, second)
    expect_prompt("Finch", 8, "\x05FinchBirch shingle 28")
    if ask(SCREEN | 23 << 8, nil, nil, nil) != 1 { stop("sign in failed") }
    log("Session fixture accepted\n")
}
"""


def build(compiler, tmp):
    tree = tmp / "tree"
    shutil.copytree(ROOT, tree, ignore=shutil.ignore_patterns(
        ".git", "*.iso", "*.img", "canary.made", "__pycache__"))
    client = tree / "programs" / "files.txt"
    source = client.read_text()
    if source.count("    look(s)\n") != 1:
        raise RuntimeError("Check the test insertion point before mounting files")
    client.write_text(source.replace("    look(s)\n", "    session_fixture()\n    look(s)\n") + CLIENT)
    if "--short" in sys.argv:
        timer = tree / "lib" / "session.txt"
        source = timer.read_text()
        if source.count("const LOGIN_SECONDS = 120") != 1:
            raise AssertionError("unexpected release account timeout")
        timer.write_text(source.replace("const LOGIN_SECONDS = 120", "const LOGIN_SECONDS = 30"))
    image = tmp / "account-session.img"
    subprocess.run([compiler, "run", "build.txt", "system.txt", "--read", ".", "--allow",
                    "programs", "--allow", "log", "--memory", "1800000000", "--steps",
                    "1000000000000", "--output", str(image)], cwd=tree, check=True)
    return image


def require(ok, message):
    if not ok:
        raise AssertionError(message)
    print("pass", message, flush=True)


def wait_for(v, message, count=1, timeout=20):
    end = time.monotonic() + timeout
    while v.on() and time.monotonic() < end:
        if v.log().count(message) >= count:
            return
        time.sleep(.1)
    raise AssertionError(f"{message} was not observed {count} time(s)")


def shot(v, name):
    time.sleep(.75)
    picture = v.picture().convert("RGB")
    picture.save(OUT + "session-" + name + ".png")
    return picture


def action(v, x):
    v.key("meta_l")
    time.sleep(.8)
    v.click(x, 595)
    time.sleep(.6)


def run(v):
    owner = "April7@thewoods!"
    user = "Maple shingle 41"
    wrong = "Invalid phrase 1"
    wait_for(v, "Account prompt 0", timeout=120)
    initial = shot(v, "setup")
    require(initial.size == (1280, 800), "default screen size for pointer checks")
    v.type("Raven\n" + owner + "\n" + wrong + "\n")
    time.sleep(1)
    require("Account prompt 1" not in v.log(), "mismatched passwords cannot enroll")
    v.type(owner + "\n" + owner + "\n")
    wait_for(v, "Account prompt 1")
    v.type(owner[:5])
    for key in ("tab", "up", "down"):
        v.key(key)
    v.type(owner[5:] + "\n")
    wait_for(v, "Account prompt 1", 2)
    require("Desktop unlocked" not in v.log(), "navigation keys retain the only user's password")
    v.key("f2")
    wait_for(v, "Account prompt 5")
    v.key("esc")
    wait_for(v, "Account prompt 1", 3)
    v.key("f2")
    wait_for(v, "Account prompt 5", 2)
    v.type(owner + "\n")
    wait_for(v, "Account prompt 4")
    v.type("Other\tPartial password")
    wait_for(v, "Account prompt 1", 4, timeout=190)
    require("Desktop unlocked" not in v.log(), "an unused authorization expires without enrollment")
    v.key("f2")
    wait_for(v, "Account prompt 5", 3)
    v.type(owner + "\n")
    wait_for(v, "Account prompt 4", 2)
    v.type("Finch\n" + user + "\n" + user + "\n")
    wait_for(v, "Account prompt 1", 5)
    v.key("down")
    shot(v, "users")
    v.type(wrong + "\n")
    wait_for(v, "Account prompt 2")
    require("ready after" not in v.log(), "sign-in, cancellation, owner and retry stay off the desktop")
    shot(v, "retry")
    v.type(user + "\n")
    wait_for(v, "Account prompt 1", 6)
    v.key("down")
    v.key("f3")
    wait_for(v, "Account prompt 9")
    v.key("esc")
    wait_for(v, "Account prompt 1", 7)
    v.key("down")
    v.click(757, 613)
    wait_for(v, "Account prompt 9", 2)
    v.type(wrong + "\n")
    wait_for(v, "Account prompt 9", 3)
    shot(v, "current-retry")
    v.type(user + "\n")
    wait_for(v, "Account prompt 8")
    v.type("Partial password")
    v.key("esc")
    wait_for(v, "Account prompt 1", 8)
    v.key("down")
    v.key("f3")
    wait_for(v, "Account prompt 9", 4)
    v.type(user + "\n")
    wait_for(v, "Account prompt 8", 2)
    v.type("Partial password")
    wait_for(v, "Account prompt 1", 9, timeout=190)
    require("Desktop unlocked" not in v.log(), "canceled and expired changes keep the desktop closed")
    v.key("down")
    v.key("f2")
    shot(v, "full")
    v.click(640, 613)
    wait_for(v, "Account prompt 9", 5)
    v.type(user + "\n")
    wait_for(v, "Account prompt 8", 3)
    shot(v, "change")
    previous, user = user, "Birch shingle 28"
    v.click(565, 319)  # The user is fixed. Clicking it must leave focus on the new password.
    v.type(user + "\n" + wrong + "\n")
    time.sleep(1)
    require("Desktop unlocked" not in v.log(), "mismatched new passwords cannot replace a credential")
    v.type(user + "\t" + user + "\n")
    wait_for(v, "Session fixture accepted")
    wait_for(v, "ready after", timeout=60)
    time.sleep(4)
    v.open("Calculator")
    v.type("123")
    before = shot(v, "before")
    v.key("ctrl-alt-l")
    wait_for(v, "Desktop locked")
    locked = shot(v, "lock")
    field = (408, 437, 872, 475)
    # Calculator title, expression and result. Buttons below change when the pointer moves.
    app = (472, 167, 760, 318)
    require(locked.crop(app).tobytes() != before.crop(app).tobytes(), "the prompt covers the foreground app")
    v.type("Not finished")
    filled = shot(v, "partial").crop(field).tobytes()
    empty = locked.crop(field).tobytes()
    end = time.monotonic() + 190
    while time.monotonic() < end and v.picture().crop(field).tobytes() != empty:
        time.sleep(1)
    require(filled != empty and v.picture().crop(field).tobytes() == empty,
            "an idle lock prompt clears a partially typed password")
    for key in ("alt-tab", "alt-f4", "meta_l-t", "meta_l", "esc", "ctrl-v", "f2"):
        v.key(key)
    v.click(52, 15)
    v.type(previous)
    bad = shot(v, "wrong")
    v.key("ret")
    time.sleep(1.6)
    require(v.log().count("Desktop unlocked") == 1, "the previous password leaves the desktop locked")
    v.type(user)
    good = shot(v, "masked")
    require(bad.crop(field).tobytes() == good.crop(field).tobytes() != locked.crop(field).tobytes(),
            "two differently spelled passwords of the same length render as identical masks")
    v.key("ret")
    wait_for(v, "Desktop unlocked", 2)
    resumed = shot(v, "resumed")
    require(resumed.crop(app).tobytes() == before.crop(app).tobytes(),
            "the open calculator survives and does not receive lock-screen input")
    v.key("alt-f4")
    time.sleep(.8)
    action(v, 275)
    wait_for(v, "Desktop locked", 2)
    v.type(user)
    v.click(640, 565)
    wait_for(v, "Desktop unlocked", 3)
    require(all(s not in v.log() for s in (owner, user, previous, wrong)), "test passwords stay out of the serial log")
    require("stopped:" not in v.log(), "no process stopped unexpectedly")
    action(v, 360)
    require(v.on(), "the first sign-out request waits for confirmation")
    action(v, 360)
    end = time.monotonic() + 12
    while v.on() and time.monotonic() < end:
        time.sleep(.1)
    require(not v.on() and v.p.returncode == 0, "confirmed sign-out closes this VM configured with -no-reboot")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="session-") as d:
        image = build(str(Path(sys.argv[1]).resolve()), Path(d))
        v = VM(disk(image), " -nic none", name="session")
        try:
            run(v)
        finally:
            v.end()
