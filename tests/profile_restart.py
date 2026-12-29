"""Check the private session supervisor in an isolated, instrumented guest.

Run python3 tests/profile_restart.py HUMBOLDT after building the hall and kernel.
The only instrumented program is the temporary desktop. The two services and
their supervisor are the normal ones. A forced termination exercises the kernel
exit notification. This does not simulate a hung service or loss of power.
"""
import mmap
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import time
from zlib import crc32

import vm
from profile_media import PRIVATE, _layout

ROOT = Path(__file__).resolve().parents[1]
STOP = "The screen or file service stopped. Ending this session."
# The first session writes a durable sentinel. The second must read it from
# the same account before ending the other service. There is no test channel
# on either of the services. The kernel supplies both process tokens.
DESK = r"""
fn stop_fixture() {
    if read("/settings/start") != "console\n" { stop("missing startup preference") }
    log("D03 private desk sees console preference\n")
    target = "files"
    if kind(read("/notes/stop-phase")) == 2 {
        if read("/notes/stop-phase") != "second round" { stop("bad phase") }
        target = "screen"
    } else {
        if not is_saved("/notes/stop-phase", "second round") { stop("phase did not save") }
    }
    if ask(SCREEN | LOCK_SCREEN << 8, nil, nil, nil) != 1 { stop("no lock") }
    sleep(SECOND / 2)
    t = listing()
    for i in 1 .. 128 {
        r = row_in(t, i)
        if called(r) == target and lives(get8(r, L_TOKEN)) {
            log(join("D03 ending ", target, "\n"))
            host(5, 8, get8(r, L_TOKEN))
            return 0
        }
    }
    stop("missing test service")
}
"""


def require(ok, message):
    if not ok:
        raise AssertionError(message)


def build(compiler, directory):
    tree = directory / "tree"
    shutil.copytree(ROOT, tree, ignore=shutil.ignore_patterns(
        ".git", "*.iso", "*.img", "__pycache__", "canary.made"))
    source = tree / "programs/desk.txt"
    text = source.read_text()
    anchor = '    log("ready after ") log(decimal(now() / 1000000)) log(" ms\\n")\n'
    require(text.count(anchor) == 1, "check desk test insertion point")
    source.write_text(text.replace(anchor, anchor + "    stop_fixture()\n") + DESK)
    manifest = tree / "system.txt"
    require("file new/settings/start " not in manifest.read_text(), "duplicate startup preference")
    with manifest.open("a") as f:
        f.write("\nfile new/settings/start tests/console/start\n")
    image = directory / "test.img"
    result = subprocess.run([compiler, "run", "build.txt", "system.txt", "--read", ".",
                             "--allow", "programs", "--allow", "log", "--memory", "1800000000",
                             "--steps", "1000000000000", "--output", str(image)],
                            cwd=tree, capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(f"build returned {result.returncode}\n{result.stdout}\n{result.stderr}")
    shutil.rmtree(tree)
    return image


def handoff(image):
    # This is our own fresh build after a throwaway live snapshot. Reuse this
    # single temporary image for both private boots, keeping the 32 MiB shelf.
    with image.open("r+b") as f, mmap.mmap(f.fileno(), 0) as raw:
        first, length, _, attrs, entry, tables = _layout(raw)
        require(not attrs & PRIVATE, "expected live test media")
        zeros = bytes(1 << 20)
        for i in range(0, length, len(zeros)):
            n = min(length - i, len(zeros))
            require(raw[first + i:first + i + n] == zeros[:n], "live snapshot changed its source")
        for offset, header, at, table in tables:
            struct.pack_into("<Q", table, entry + 48, attrs | PRIVATE)
            struct.pack_into("<I", header, 88, crc32(table))
            struct.pack_into("<I", header, 16, crc32(header))
            raw[at:at + len(table)] = table
            raw[offset:offset + len(header)] = header
        raw[first:first + 8] = b"TBSETUP2"
        raw.flush()
        _layout(raw)


def expect(v, marker, timeout=180):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if marker in v.log():
            return
        if not v.on() or "Private storage unavailable" in v.log():
            break
        time.sleep(.1)
    raise AssertionError(f"missing {marker!r}\n{v.log()[-1000:]}")


def live(image):
    v = vm.VM(vm.disk(image), "-nic none", name="live")
    try:
        expect(v, "console ready after ")
        v.line("version")
        expect(v, "without a desk", 15)
        require("Account prompt" not in v.log(), "live-media account prompt")
        print("PASS live console answered the version command", flush=True)
    finally:
        v.end()


def private(image, service):
    first = service == "files"
    password = "green test pinecone"
    v = vm.VM(vm.disk(image, keep=True), "-nic none", name=service)
    try:
        expect(v, "Account prompt " + ("0" if first else "1"))
        require("ready after" not in v.log(), "startup before account acceptance")
        time.sleep(.5)
        text = ("Pinion\n" + password + "\n" if first else "") + password + "\n"
        v.type(text)
        expect(v, "Private files opened")
        expect(v, "D03 private desk sees console preference")
        expect(v, "D03 ending " + service)
        expect(v, STOP, 30)
        require(v.p.wait(timeout=30) == 0, "expected clean VM exit on shutdown")
        log = v.log()
        require(log.count("Desktop locked") == 1 and log.count("Desktop unlocked") == 1,
                "expected one unlocked session, then a lock before the service ended")
        ended = service + " stopped: 43"
        require(ended in log and log.index("Desktop locked") < log.index(ended) < log.index(STOP),
                "missing forced service termination before shutdown")
        require(log.count("ready after ") == 1 and "console ready" not in log,
                "unexpected desktop or console")
        require("files is started again" not in log and "screen is started again" not in log,
                "unexpected service restart")
        require(("Account saved" in log) == first, "unexpected account enrollment")
        require(password not in log, "test password in serial output")
        print(f"PASS private {service} stopped while locked, no console or restart, guest exited",
              flush=True)
    finally:
        v.end()


def after_shutdown(image):
    v = vm.VM(vm.disk(image), "-nic none", name="again")
    try:
        expect(v, "Account prompt 1")
        time.sleep(2)
        require(v.on() and not any(m in v.log() for m in (
            "Account prompt 0", "Private files opened", "ready after", "Desktop unlocked")),
            "expected a fresh sign-in after the screen service stopped")
        print("PASS next boot waits for the existing user to sign in", flush=True)
    finally:
        v.end()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="profile-restart-") as temp:
        vm.OUT = temp + "/"
        test_image = build(str(Path(sys.argv[1]).resolve()), Path(temp))
        live(test_image)
        handoff(test_image)
        private(test_image, "files")
        private(test_image, "screen")
        after_shutdown(test_image)
