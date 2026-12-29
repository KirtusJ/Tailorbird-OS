"""Print a note in a disposable offline desktop and read it after a cold boot.

Run python3 tests/printpdf/guest.py made.iso on the integrated image.
Requires qemu-system-x86_64, UEFI firmware, Pillow, pdfinfo and pdftotext. Set OVMF_CODE
and OVMF_VARS for a private firmware install. OUT receives serial logs and
screenshots. --private exercises a fresh synthetic profile and needs cryptography.
"""
import argparse
from contextlib import contextmanager
import hashlib
import json
import mmap
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from vm import ACCEL, OUT, VM, firmware
import profile_media as shelf


NOTE = b"jar row 5174"
TARGET = b"/notes/jnote.pdf"
REOPEN = b"/notes/reopen.pdf"
CANCEL = b"/notes/cancelled.pdf"
KEEP = b"/notes/keep.pdf"


def require(test, reason):
    if not test:
        raise AssertionError(reason)


class Guest(VM):
    """Use the normal keyboard and screenshot helpers over QMP stdio."""
    def __init__(self, image, name):
        self.name = str(name)
        self.serial = str(name) + ".log"
        code, var = os.getenv("OVMF_CODE"), os.getenv("OVMF_VARS")
        if not code or not var:
            code, var = firmware()
        local = shutil.copy(var, image.parent / "vars.fd")
        self.p = subprocess.Popen([
            "qemu-system-x86_64", "-machine", "q35", "-m", "768", "-smp", "2",
            "-accel", ACCEL, "-cpu", "max", "-nic", "none", "-no-reboot",
            "-display", "none", "-serial", "file:" + self.serial, "-qmp", "stdio",
            "-drive", f"if=pflash,format=raw,readonly=on,file={code}",
            "-drive", f"if=pflash,format=raw,file={local}",
            "-drive", f"file={image},format=raw,if=virtio",
        ], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)

    def qmp(self, command, **args):
        print(json.dumps({"execute": command, "arguments": args}), file=self.p.stdin, flush=True)
        for line in self.p.stdout:
            reply = json.loads(line)
            if "error" in reply:
                raise RuntimeError(reply["error"])
            if "return" in reply:
                return reply["return"]
        raise RuntimeError("Guest exited")

    def do(self, cmd):
        error = self.qmp("human-monitor-command", **{"command-line": cmd})
        if error:
            raise RuntimeError(error)

    def expect(self, marker, count=1):
        limit = time.monotonic() + 120
        while self.on() and time.monotonic() < limit:
            log = self.log()
            if log.count(marker) >= count:
                print(marker, count, flush=True)
                return
            if re.search(r" stopped: (?!0\b|43\b)|gate is shut", log):
                break
            time.sleep(.1)
        raise AssertionError(f"Missing {marker!r} occurrence {count}\n{self.log()[-1200:]}")

    def shot(self, stage):
        time.sleep(.6)
        self.picture().save(self.name + "-" + stage + ".png")

    def press(self, key):
        self.key(key)
        time.sleep(.8)


@contextmanager
def boot(image, name, password, setup):
    v = Guest(image, name)
    try:
        require(v.p.stdout.readline(), "Missing QMP greeting")
        v.qmp("qmp_capabilities")
        if password:
            v.expect("Account prompt 0" if setup else "Account prompt 1")
            time.sleep(.6)
            if setup:
                v.type(f"Robin\n{password}\n")
            v.type(password + "\n")
            v.expect("Private files opened")
        v.expect("ready after")
        time.sleep(3)
        yield v
        v.type("off\n")
        require(v.p.wait(timeout=45) == 0, "Unexpected shutdown")
        require(not re.search(r" stopped: (?!0\b|43\b)|does not answer", v.log()), v.serial)
    except Exception:
        if v.on():
            v.shot("failure")
        raise
    finally:
        if v.on():
            v.p.terminate()
            v.p.wait(timeout=10)


def save_as(v, name):
    v.press("ctrl-p")
    v.press("ctrl-a")
    v.type(name)


def export(v):
    v.open("term")
    v.type(f"write /notes/jnote.txt {NOTE.decode()}\n")
    time.sleep(.8)
    v.type("write /notes/keep.pdf sentinel\n")
    time.sleep(.8)
    v.press("alt-f4")
    v.open("print to pdf")
    v.press("ctrl-o")
    v.press("j")
    v.press("ret")
    v.expect("PDF preview ready")
    v.shot("preview")
    save_as(v, "cancelled.pdf")
    v.press("esc")
    v.expect("PDF save cancelled")
    v.press("ctrl-p")
    v.press("ret")  # the suggested jnote.pdf
    v.expect("PDF saved")
    v.shot("saved")
    save_as(v, "keep.pdf")
    v.press("ret")
    v.expect("New name required")
    v.shot("refused")
    v.press("esc")
    v.expect("PDF save cancelled", 2)
    save_as(v, "newfolder/child.pdf")
    v.press("ret")
    v.press("esc")  # still in the picker
    v.expect("PDF save cancelled", 3)
    v.press("ctrl-a")  # A4
    save_as(v, "a4.pdf")
    v.press("ret")
    v.expect("PDF saved", 2)
    v.shot("a4")
    v.press("alt-f4")
    v.open("term")


def files(image, password):
    """Replay the current shelf after shutdown. Ignore stale bytes on disk."""
    with shelf._image(image, mmap.ACCESS_READ) as raw:
        first, length, blocks, attrs, _, _ = shelf._layout(raw)
        require(bool(attrs & shelf.PRIVATE) == bool(password), "Unexpected profile mode")
        if password:
            key = shelf._unwrap(raw[first:first + shelf.SECTOR], 0, blocks, password.encode())
            read, _ = shelf._reader(raw, first + shelf.BLOCK, blocks, key)
        else:
            blocks = length // shelf.BLOCK

            def read(index):
                require(0 <= index < blocks, "Outside shelf")
                start = first + index * shelf.BLOCK
                return raw[start:start + shelf.BLOCK]

        entries, data, _, _ = shelf._directory(read, blocks)
        require(b"/notes/newfolder" not in entries and b"/notes/newfolder/child.pdf" not in entries,
                "Save created an unexpected folder or file")
        return dict(shelf._files(entries, data, blocks, read))


def verify(image, password, previous=None):
    if password:
        shelf.check(image, 0, password.encode(), (TARGET, NOTE), (CANCEL,))
    current = files(image, password)
    require(current[b"/notes/jnote.txt"] == NOTE + b"\n", "Source changed")
    require(current[KEEP] == b"sentinel\n", "Existing file replaced")
    require(CANCEL not in current, "Cancelled export created a file")
    for path, paper in ((TARGET, "612 x 792"), (b"/notes/a4.pdf", "595 x 842")):
        pdf = current[path]
        meta = subprocess.check_output(["pdfinfo", "-"], input=pdf, env=dict(os.environ, LC_ALL="C"))
        require(re.search(rf"^Page size:\s+{paper} pts", meta.decode(), re.M),
                f"Wrong paper size for {path!r}")
        text = subprocess.check_output(["pdftotext", "-", "-"], input=pdf)
        require(text.strip() == NOTE, f"Wrong PDF text in {path!r}")
    if previous is not None:
        require(previous == current[TARGET] == current[REOPEN], "Cold copy differs")
    return current[TARGET]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    parser.add_argument("--private", action="store_true")
    args = parser.parse_args()
    out = Path(tempfile.mkdtemp(prefix="printpdf-", dir=OUT)).resolve()
    print("Image", hashlib.sha256(args.image.read_bytes()).hexdigest(), "Evidence", out, flush=True)
    with tempfile.TemporaryDirectory() as tmp:
        disk = Path(tmp) / "guest.img"
        password = None
        if args.private:
            password = "profile" + secrets.token_hex(9)
            shelf.prepare(args.image, disk)
        else:
            shutil.copyfile(args.image, disk)
        with boot(disk, out / "first", password, True) as guest:
            export(guest)
        before = verify(disk, password)
        with boot(disk, out / "cold", password, False) as guest:
            guest.open("term")
            guest.type("cp /notes/jnote.pdf /notes/reopen.pdf\n")
            time.sleep(1)
        verify(disk, password, before)
        print("Passed preview, cancel, Letter and A4 exports, name collision and cold copy.")
