"""D16. Taylor approvals and private account boundaries in an unmodified guest.

Run OUT=/tmp/taylor-check python3 tests/profile_taylor.py made.iso from the OS
root. Requires the accounts.py prerequisites and Tesseract (English). Like
accounts.py without --install, this creates a disposable installer handoff.
The guest has no network adapter. Screenshots use the default 1280x800 layout.
"""
from contextlib import contextmanager
import hashlib
import io
import mmap
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

import accounts
import profile_media as media
import vm

OUT = Path(vm.OUT)
DECLINED = b"/apps/bluejay941-timer"
APP = b"/apps/merlin617-counter"
MEMORY = b"/notes/What Taylor should remember.txt"
OWNER_NOTE = b"orchid246wood"
OTHER_NOTE = b"azure174finch"
RAM = 512


def require(ok, why):
    if not ok:
        raise AssertionError(why)


def picture(v, name):
    im = v.picture().convert("RGB")
    require(im.size == (1280, 800), "expected default 1280x800 desktop")
    im.save(OUT / ("d16-" + name + ".png"))
    return im


def text(im, box, wanted, mode=6):
    # Read the actual compositor output. Refuse to click if the question is
    # different from the one this test expects. Save the full frame beforehand.
    part = im.crop(box)
    buf = io.BytesIO()
    part.resize((2 * part.width, 2 * part.height)).save(buf, format="PNG")
    r = subprocess.run(["tesseract", "stdin", "stdout", "-l", "eng", "--psm", str(mode)],
                       input=buf.getvalue(), capture_output=True, timeout=20, check=True,
                       env=dict(os.environ, OMP_THREAD_LIMIT="1"))
    actual = " ".join(r.stdout.decode().lower().split())
    require(wanted.lower() in actual, f"expected {wanted!r}, saw {actual!r}")


@contextmanager
def boot(image, label):
    v = vm.VM(vm.disk(image, keep=True), "-nic none", memory=RAM, name="d16-" + label)
    try:
        yield v
    except BaseException:
        if v.on():
            picture(v, label + "-unexpected")
        print("Guest exit", v.p.poll(), flush=True)
        raise
    finally:
        v.end()
        require(all(p not in v.log() for p in (accounts.OWNER, accounts.OTHER)),
                "synthetic password in serial output")


def open_taylor(v, label):
    v.open("Tailorbird")
    time.sleep(1.25)
    home = picture(v, label + "-home")
    text(home, (726, 679, 866, 721), "Templates only", 7)


def request(v, words):
    v.click(400, 700)
    v.type(words + "\n")


def proposal(v, name, title, agree):
    request(v, "a " + title.lower())
    v.move(1090, 704)
    limit = time.monotonic() + 50
    while time.monotonic() < limit:
        time.sleep(.55)
        p = v.picture().convert("RGB")
        if p.getpixel((355, 186)) == (250, 247, 240) and p.getpixel((820, 644)) == (23, 97, 122):
            break
    else:
        raise AssertionError("No ready proposal for " + title)
    time.sleep(.6)
    p = picture(v, name + "-proposal")
    text(p, (418, 173, 935, 210), 'Put "' + title + '" into your system?', 7)
    text(p, (338, 244, 946, 609), "it compiles")
    text(p, (338, 244, 946, 609), "use the network, or ask a model")
    require(v.on(), "guest exited before a decision")
    v.click(866 if agree else 390, 645)
    time.sleep(2)
    picture(v, name + "-response")
    v.click(880, 110)  # Made
    time.sleep(1)
    made = picture(v, name + "-made")
    if agree:
        text(made, (135, 148, 490, 202), "Merlin617 counter")
    else:
        text(made, (130, 149, 1056, 250), "Made by Taylor")
        v.click(716, 110)
        time.sleep(.7)
    print("PASS visible proposal", title, "approved" if agree else "declined", flush=True)


def show_counter(v, name, advance):
    v.click(834, 177)  # Open from Made
    time.sleep(3)
    if advance:
        v.key("up")
        time.sleep(.8)
    running = picture(v, name + "-counter")
    text(running, (565, 286, 758, 340), "Merlin617 counter", 7)
    text(running, (575, 338, 720, 450), "1", 10)
    v.key("alt-f4")
    time.sleep(.8)


def sign_out(v):
    v.key("alt-f4")  # Close Tailorbird.
    time.sleep(.9)
    accounts.leave(v)  # Confirmation plus guest reboot, observed via -no-reboot.


def read_files(image, slot, password):
    with media._image(image, mmap.ACCESS_READ) as raw:
        first, _, blocks, *_ = media._layout(raw)
        pos = first + 512 * slot
        key = media._unwrap(raw[pos:pos + 512], slot, blocks, password.encode())
        read, _ = media._reader(raw, first + 4096 + slot * blocks * media.RECORD, blocks, key)
        entries, data, *_ = media._directory(read, blocks)
        return dict(media._files(entries, data, blocks, read))


def verify_owner(image):
    print("Owner shelf", media.check(image, 0, accounts.OWNER.encode(),
          (OWNER_NOTE, APP), (OTHER_NOTE, DECLINED)), flush=True)
    files = read_files(image, 0, accounts.OWNER)
    require(files[MEMORY] == OWNER_NOTE + b"\n", "owner's explicit Taylor memory")
    require(files[b"/settings/made"] == APP + b"|app|Merlin617 counter\n", "unexpected Made list")
    require(not any(k.startswith(DECLINED + b"/") for k in files), "declined timer installed")
    require(files[APP + b"/files/count.txt"] == b"1", "counter state missing")
    require(files[APP + b"/sum"] == hashlib.sha256(files[APP + b"/program"]).hexdigest().encode(),
            "counter program checksum")
    require(files[APP + b"/app"].splitlines()[2] ==
            hashlib.sha256(files[APP + b"/source.txt"]).hexdigest().encode(), "counter source checksum")
    retained = sum(k.startswith(b"/stalls/a-bluejay941-timer/") for k in files)
    print("PASS owner install and count. Declined trial files still in private stall:", retained,
          flush=True)


def run(image):
    with boot(image, "owner") as v:
        accounts.login(v, 0, "Raven\n" + accounts.OWNER + "\n" + accounts.OWNER + "\n")
        open_taylor(v, "owner")
        request(v, "remember that " + OWNER_NOTE.decode())
        time.sleep(1)
        proposal(v, "timer", "Bluejay941 timer", False)
        proposal(v, "counter", "Merlin617 counter", True)
        show_counter(v, "owner", True)
        sign_out(v)
    verify_owner(image)
    with boot(image, "other") as v:
        accounts.reached(v, "Account prompt 1")
        time.sleep(.5)
        v.key("f2")
        accounts.reached(v, "Account prompt 5")
        time.sleep(.5)
        v.type(accounts.OWNER + "\n")
        accounts.login(v, 4, "Finch\n" + accounts.OTHER + "\n" + accounts.OTHER + "\n")
        open_taylor(v, "other")
        request(v, "what do you remember")
        time.sleep(1)
        empty = picture(v, "other-memory")
        text(empty, (135, 470, 435, 660), "Nothing so far")
        v.click(880, 110)
        time.sleep(.9)
        text(picture(v, "other-made"), (130, 149, 1056, 250), "Made by Taylor")
        v.click(716, 110)
        time.sleep(.8)
        request(v, "remember that " + OTHER_NOTE.decode())
        time.sleep(1.5)
        sign_out(v)
    print("Other shelf", media.check(image, 1, accounts.OTHER.encode(),
          (OTHER_NOTE,), (OWNER_NOTE, b"bluejay941", b"merlin617", APP)), flush=True)
    other = read_files(image, 1, accounts.OTHER)
    require(other[MEMORY] == OTHER_NOTE + b"\n", "other user's explicit memory")
    require(not other.get(b"/settings/made") and not any(k.startswith(b"/apps/") for k in other),
            "unexpected user apps")
    print("PASS second profile had empty Taylor memory and Made view, then saved its own note",
          flush=True)
    with boot(image, "return") as v:
        accounts.login(v, 1, accounts.OWNER + "\n")
        open_taylor(v, "return")
        v.click(880, 110)
        time.sleep(.9)
        text(picture(v, "return-made"), (135, 148, 490, 202), "Merlin617 counter")
        show_counter(v, "return", False)
        sign_out(v)
    verify_owner(image)
    print("PASS owner reopened the approved app at its saved count after changing users", flush=True)


if __name__ == "__main__":
    require(shutil.which("tesseract"), "install Tesseract with English recognition")
    source = Path(sys.argv[1]).resolve()
    with source.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    print("Source", digest, "RAM", RAM, "MiB, no NIC", flush=True)
    with tempfile.TemporaryDirectory(prefix="taylor-") as d:
        run(media.prepare(source, Path(d) / "profiles.img"))
    with source.open("rb") as f:
        require(hashlib.file_digest(f, "sha256").hexdigest() == digest, "source changed")
    print("PASS source image unchanged")
