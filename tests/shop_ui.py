#!/usr/bin/env python3
"""Black-box offline Shop smoke on a copy of the actual boot image.

    python3 tests/shop_ui.py made.iso --out /tmp/shop-review

Needs QEMU, OVMF (OVMF_DIR), Pillow and English Tesseract. Uses the default
desktop layout. The guest disk and firmware state are disposable. No injected
programs, test catalogs or guest log markers for successful application actions.
Use --profile on a fresh integrated image to exercise two private accounts.
This uses the installer handoff fixture and requires the Python cryptography
package. Use --installed with an unused test disk from the real installer to
exercise those same checks without modifying the handoff.
OCR is a smoke check. Inspect the saved screens to judge layout or failed text.
"""
import argparse
from contextlib import contextmanager
import hashlib
import os
from pathlib import Path
import re
import select
import secrets
import shutil
import subprocess
import tempfile
import time

from shop import guest_options
from vm import VM


class Desktop(VM):
    """Use the common input and screen controls with a local stdio monitor."""

    def __init__(self, disk, out):
        self.name = str(disk.with_suffix(""))
        self.serial = self.name + ".log"
        self.out = out
        cmd = guest_options(disk, disk.with_suffix(".vars"), self.serial, memory=896)
        self.p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        self.x, self.y = 640, 400

    def response(self):
        b = bytearray()
        until = time.monotonic() + 30
        while not b.endswith(b"(qemu) "):
            if not select.select([self.p.stdout], [], [], max(0, until - time.monotonic()))[0]:
                raise TimeoutError("QEMU monitor did not answer")
            part = os.read(self.p.stdout.fileno(), 65536)
            if not part:
                raise RuntimeError("QEMU exited while processing input")
            b.extend(part)

    def do(self, command):
        self.p.stdin.write((command + "\n").encode())
        self.p.stdin.flush()
        self.response()

    def end(self):
        try:
            self.p.communicate(b"quit\n", timeout=12)
        except subprocess.TimeoutExpired:
            self.p.kill()
            self.p.communicate()

    def expect(self, name, *phrases, absent=(), layout="11"):
        deadline = time.monotonic() + 22
        while True:
            time.sleep(.6)
            picture = self.picture()
            if picture is None:
                raise RuntimeError("Missing display")
            file = self.out / (name + ".png")
            picture.save(file)
            result = subprocess.run(["tesseract", file, "stdout", "-l", "eng", "--psm", layout],
                                    env=dict(os.environ, OMP_THREAD_LIMIT="1"), check=True,
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=25)
            text = result.stdout.decode(errors="replace")
            norm = lambda t: re.sub("[^a-z0-9]", "", t.lower())
            seen = norm(text)
            if all(norm(term) in seen for term in phrases) and all(norm(term) not in seen for term in absent):
                print("PASS", name, *phrases, flush=True)
                return
            if time.monotonic() > deadline:
                raise RuntimeError(f"{file.name} expected {phrases}, excluding {absent}\n{text[-1200:]}")

    def write_words(self, text):
        for letter in text:
            self.type(letter)
            time.sleep(.045)

    def task(self, title):
        self.key("meta_l")
        time.sleep(1)
        self.write_words(title)
        time.sleep(.45)
        self.key("ret")
        time.sleep(2)


def exercise(v, password=None):
    if password:
        if not v.until("Account prompt 0", 150) or "ready after" in v.log():
            raise RuntimeError("Expected first-run setup before Shop")
        for item in ("wren", password, password):
            v.write_words(item + "\n")
            time.sleep(.6)
    if not v.until("ready after", 150):
        raise RuntimeError("Desktop did not become ready")
    time.sleep(3)
    v.move(1100, 740)
    v.task("shop")
    v.expect("01-catalog", "Available offline", "Focus", "Convert", "Tally")
    v.write_words("tally")
    v.expect("02-access", "Keep count", "own data", "network", "16 KiB for a fresh install")
    v.key("ret")
    v.expect("03-install", "Install Tally", "documents")
    v.key("esc")
    v.expect("04-cancel", "Available offline", "Keep count", "Install")
    v.key("ret")
    time.sleep(.7)
    v.key("ret")
    v.expect("05-installed", "Tally 1.0 is installed", "Repair", "Remove")
    v.key("ctrl-d")
    v.expect("06-remove", "Remove Tally", "keep its data")
    v.key("esc")
    time.sleep(.6)
    v.key("ret")
    v.expect("07-open", "Current count", "Subtract", "Add")
    v.key("spc")
    time.sleep(1)
    v.key("alt-f4")
    time.sleep(1)
    v.key("ctrl-d")
    v.expect("08-keep", "Remove Tally", "keep its data")
    v.key("ret")
    v.expect("09-removed", "Tally was removed", "data kept")
    # Leave a pending GUI decision while Terminal changes the installation.
    v.key("ret")
    v.expect("09-pending", "Install Tally", "Cancel")
    time.sleep(1)
    v.task("terminal")
    v.expect("10-terminal", "Type help")
    v.write_words("shop install tally\n")
    v.expect("11-reinstall", "Tally 1.0 is installed")
    v.write_words("shop list\n")
    v.expect("12-list", "Bundled apps", "tally Installed", "Keep count", layout="6")
    v.key("alt-f4")
    time.sleep(1)
    v.expect("12-refresh", "Installed", "Open", "Repair", "Remove", absent=("Cancel",))
    v.key("alt-f4")
    time.sleep(1)
    v.task("tally")
    v.expect("13-launcher", "Current count 1", "Reset")
    v.key("alt-f4")
    time.sleep(1)
    v.task("tailorbird")
    v.expect("14-taylor", "Taylor", "models", "Activity log")
    v.write_words("open shop\n")
    v.expect("15-shop", "Available offline", "Focus", "Convert", "Tally", "Installed")
    # Destructive removal is a second choice. Enter alone must not confirm it.
    v.write_words("tally")
    time.sleep(.6)
    v.key("ctrl-d")
    time.sleep(.6)
    v.key("ctrl-e")
    v.expect("16-erase", "Delete app data too", "cannot be undone")
    v.key("ret")
    time.sleep(.7)
    v.expect("17-no-default", "Delete app data too", "cannot be undone")
    v.key("esc")
    time.sleep(.6)
    v.key("ctrl-r")
    v.expect("18-repair", "Repair Tally", "Saved app data")
    v.key("ret")
    v.expect("19-intact", "Tally is installed and needs no repair", "Open", "Repair")


@contextmanager
def boot(path, out, label):
    v = Desktop(path, out)
    try:
        v.response()
        yield v
        if re.search(r"stopped: (?!0\b)| is started again|fault in |does not answer", v.log()):
            raise RuntimeError("A component stopped unexpectedly")
    finally:
        if v.on():
            v.end()
        (out / (label + ".log")).write_text(v.log())


def sign_out(v):
    # The default 1280 x 800 layout. Sign out confirms with a second click,
    # reboots and ends this QEMU process because -no-reboot is set.
    for i in range(2):
        v.key("meta_l")
        time.sleep(1)
        v.click(360, 595)
        time.sleep(1)
        if i == 0 and not v.on():
            raise RuntimeError("Sign out did not ask for confirmation")
    if v.p.wait(timeout=35) != 0:
        raise RuntimeError("Abnormal exit during sign out")


def prompt(v, number):
    if not v.until(f"Account prompt {number}", 150) or "ready after" in v.log():
        raise RuntimeError(f"Expected account prompt {number} before the desktop")
    time.sleep(.6)


def unlock(v, *items):
    for item in items:
        v.write_words(item + "\n")
        time.sleep(.6)
    if not v.until("ready after", 150) or "Private files opened" not in v.log():
        raise RuntimeError("Could not open private account")
    time.sleep(2)
    v.move(1100, 740)


def profiles(path, out, owner):
    from profile_media import check
    other = "shop" + secrets.token_hex(9)
    # Read current file names inside each stopped synthetic account, using
    # the separate filesystem reader. No credential or profile data is saved.
    a = (b"/packages/tally/files/count.txt", b"/packages/tally/1.0/main.txt")
    b = (b"/packages/focus/1.0/main.txt",)
    print("Owner after sign out", check(path, 0, owner.encode(), a, b), flush=True)
    with boot(path, out, "second") as v:
        prompt(v, 1)
        v.key("f2")
        prompt(v, 5)
        v.write_words(owner + "\n")
        prompt(v, 4)
        unlock(v, "robin", other, other)
        v.task("terminal")
        v.write_words("shop list\n")
        v.expect("20-separate", "Bundled apps", "tally Available", "focus Available", layout="6")
        v.write_words("shop install focus\n")
        v.expect("21-second", "Focus 1.0 is installed")
        v.write_words("open shop\n")
        v.expect("21-shop", "Focus", "Disk space", "Open", "Repair", "Remove")
        v.key("alt-f4")
        time.sleep(1)
        v.key("alt-f4")
        time.sleep(1)
        sign_out(v)
    print("Other after sign out", check(path, 1, other.encode(), b, a), flush=True)
    print("Owner still intact", check(path, 0, owner.encode(), a, b), flush=True)
    with boot(path, out, "return") as v:
        prompt(v, 1)
        unlock(v, owner)
        v.task("terminal")
        v.write_words("shop list\n")
        v.expect("22-return", "tally Installed", "focus Available", layout="6")
        v.key("alt-f4")
        time.sleep(1)
        v.task("tally")
        v.expect("23-reopen", "Current count 1", "Reset")
    print("PASS two profiles, separate installations and owner cold sign-in", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    parser.add_argument("--out", required=True, type=Path, help="New directory for the screenshots and log")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--installed", action="store_true", help="Use a copy of a freshly installed test disk before first boot")
    mode.add_argument("--profile", action="store_true", help="Use the installed-profile fixture from tests/profile_media.py")
    args = parser.parse_args()
    if not args.image.is_file():
        parser.error("Expected a regular, disposable test image")
    args.out.mkdir(parents=True, exist_ok=False)
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "desktop.img"
        digest = hashlib.sha256()
        with args.image.open("rb") as image:
            for block in iter(lambda: image.read(1 << 20), b""):
                digest.update(block)
        print("Input SHA-256", digest.hexdigest(), flush=True)
        password = "shop" + secrets.token_hex(9) if args.profile or args.installed else None
        if args.profile:
            from profile_media import prepare
            prepare(args.image, path)
        else:
            shutil.copyfile(args.image, path)
        with boot(path, args.out, "first") as v:
            exercise(v, password)
            if password:
                v.key("alt-f4")
                time.sleep(1)
                v.key("alt-f4")
                time.sleep(1)
                sign_out(v)
        if password:
            profiles(path, args.out, password)
    print("PASS production-image Shop keyboard, Terminal, launcher and Taylor smoke")


if __name__ == "__main__":
    main()
