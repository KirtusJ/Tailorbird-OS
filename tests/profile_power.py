"""Power before sign-in on a disposable profile. Requires QEMU, OVMF and Pillow."""
import mmap
from pathlib import Path
import sys
import tempfile
import time

from accounts import OWNER, boot, demand, leave, login, reached, shot
from profile_interrupt import digest, replace
from profile_media import prepare, _image, _layout


def power_off(v):
    v.key("f12")
    time.sleep(.4)
    demand(v.on(), "first press shut down without confirmation")
    v.key("f12")
    v.p.wait(timeout=20)
    log = v.log()
    demand(v.p.returncode == 0 and "Confirmed power off before sign-in." in log,
           "guest did not confirm the intended power path")
    demand(not any(w in log for w in ("stopped:", "mistake ", "Ending this session", "ready after")),
           "unexpected service exit or startup")


def run(image):
    before = digest(image)
    with boot(image, "power-setup") as v:
        reached(v, "Account prompt 0")
        time.sleep(.5)
        v.key("caps_lock")
        time.sleep(.3)
        shot(v, "power-setup")
        v.key("caps_lock")
        v.key("f12")
        time.sleep(.4)
        shot(v, "power-confirm")
        v.key("esc")
        time.sleep(.3)
        power_off(v)
    demand(digest(image) == before, "power at setup changed the disk")
    print("PASS confirmed shutdown before first user left the test disk unchanged", flush=True)
    with boot(image, "power-lock") as v:
        login(v, 0, f"Robin\n{OWNER}\n{OWNER}\n")
        v.key("ctrl-alt-l")
        reached(v, "Desktop locked")
        time.sleep(.3)
        v.key("f12")
        v.key("f12")
        time.sleep(.3)
        demand(v.on(), "F12 shut down a running session")
        v.type(OWNER + "\n")
        reached(v, "Desktop unlocked", 2)
        leave(v)
    with boot(image, "power-sign-in") as v:
        reached(v, "Account prompt 1")
        time.sleep(.5)
        v.type("partial")
        v.click(582, 184)
        time.sleep(.4)
        shot(v, "power-click")
        v.click(640, 612)
        time.sleep(.4)
        shot(v, "power-cancel")
        v.type(OWNER + "\n")
        reached(v, "ready after")
        time.sleep(1.2)
        leave(v)
    print("PASS Power hidden on lock, pointer cancel returned to a cleared prompt", flush=True)
    before = digest(image)
    with boot(image, "power-off") as v:
        reached(v, "Account prompt 1")
        time.sleep(.5)
        power_off(v)
    demand(digest(image) == before, "power at sign-in changed the disk")
    print("PASS confirmed shutdown at sign-in left the test disk unchanged", flush=True)
    with _image(image, mmap.ACCESS_READ) as raw:
        first = _layout(raw)[0]
    replace(image, first, bytes(4096))
    before = digest(image)
    with boot(image, "power-unavailable") as v:
        reached(v, "Private storage unavailable")
        time.sleep(.5)
        shot(v, "power-unavailable")
        power_off(v)
    demand(digest(image) == before, "power at a storage error changed the disk")
    print("PASS shutdown on unreadable profile directory without modifying it", flush=True)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        run(prepare(Path(sys.argv[1]), Path(tmp) / "private.img"))
