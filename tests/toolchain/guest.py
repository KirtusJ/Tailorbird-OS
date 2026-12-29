#!/usr/bin/env python3
"""Exercise the guest terminal and compare its exports with the pinned host Canary.

After tools/make.sh, run this from the repository root with a fresh model-free ISO.
    python3 tests/toolchain/guest.py made.iso

Requires QEMU, OVMF, Pillow, dosfstools and mtools. OUT holds serial logs and
screenshots. Only fresh temporary regular files are attached to this offline VM.
The host and guest share Canary tool sources. Agreement checks integration and
file transport, while the known answers independently check the small examples.
"""
import argparse
import hashlib
from pathlib import Path
import re
from struct import unpack_from
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tests"))
from vm import OUT, VM, disk


PROBE = "/disks/PROBE"
MODULE = PROBE + "/double.canary"
INPUTS = {
    "bad.canary": b"A plain text file, not a module.\n",
    "bad.txt": b"fn incomplete(\n",
    "keep.txt": b"Keep the existing output.\n",
}
RESULT = re.compile(r"\bCanary (?:make|check|show|call|demo|page) (?:OK|refused)\b")
STOP = re.compile(r"gate is shut|does not answer|\bfault\b| mistake \d+ touched | stopped: (?!0\b|43\b)\d+ ")
# HB03 stop() uses reason 42 to report a source error. Permit it only once,
# in the bad-source command's own output, immediately before its refusal.
SYNTAX_STOP = re.compile(r"^made stopped: 42 at \d+\r?\n(?=Canary make refused\b)", re.M)


def require(ok, message):
    if not ok:
        raise AssertionError(message)


def run(*args, data=None):
    return subprocess.run(args, input=data, stdout=subprocess.PIPE,
                          check=True, timeout=90).stdout


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def fresh_image(path):
    # The second GPT entry in a model-free ISO is the unused 32 MiB shelf.
    # Do not capture screenshots from a previous user's persisted session.
    with path.open("rb") as stream:
        stream.seek(2 * 512 + 128)
        entry = stream.read(128)
        require(entry[:16] == b"TAILORBIRD FILES", "Expected a model-free Tailorbird ISO")
        first, last = unpack_from("<QQ", entry, 32)
        require(first + 65535 == last and (last + 41) * 512 == path.stat().st_size,
                "Expected a standard live image")
        stream.seek(first * 512)
        zero = bytes(1 << 20)
        for _ in range(32):
            require(stream.read(len(zero)) == zero, "Use a freshly built, unbooted ISO")


def copy_live(source, live):
    # Avoid allocating empty space on hosts with a RAM-backed temporary folder.
    with source.open("rb") as src, live.open("xb") as dst:
        zero = bytes(1 << 20)
        for block in iter(lambda: src.read(len(zero)), b""):
            if block == zero:
                dst.seek(len(block), 1)
            else:
                dst.write(block)
        dst.truncate()


def prepare(probe):
    with probe.open("xb") as stream:
        stream.truncate(16 << 20)
    run("mkfs.vfat", "-F", "16", "-n", "PROBE", probe)
    for name, body in INPUTS.items():
        run("mcopy", "-i", probe, "-", "::/" + name, data=body)


def capture(v, shot):
    v.picture().save(v.name + "-" + shot + ".png")
    Path(v.name + ".ppm").unlink(missing_ok=True)


def command(v, text, shot, status="OK"):
    """Only a fresh completion marker for this command counts."""
    wanted = "Canary " + text.split()[1] + " " + status
    start = len(v.log())
    v.type(text + "\n")
    until = time.monotonic() + 120
    waiting = True
    found = None
    while v.on() and time.monotonic() < until:
        log = v.log()[start:]
        found = RESULT.search(log)
        if found or (shot != "bad-source" and STOP.search(log)):
            break
        if waiting and time.monotonic() > until - 90:
            capture(v, shot + "-waiting")
            print("Still waiting for", shot, flush=True)
            waiting = False
        time.sleep(.1)
    if v.on():
        time.sleep(.4)
        capture(v, shot)
    require(found and found.group() == wanted,
            f"{text!r} expected {wanted!r}, see {v.serial}\n{v.log()[-900:]}")
    print(wanted, shot, flush=True)


def shutdown(v):
    # Keep an abnormal exit as a failure, but allow an independent check
    # of the exported bytes after QEMU has completely stopped.
    try:
        v.type("off\n")
        status = v.p.wait(timeout=60)
    except (BrokenPipeError, EOFError, subprocess.TimeoutExpired) as error:
        return f"Could not finish guest shutdown ({v.p.poll()}): {error}"
    if status != 0:
        return f"QEMU exited with status {status} at shutdown"


def guest(live, probe, prefix):
    disks = (disk(live, keep=True)
             + f" -drive format=raw,file={probe},if=none,id=probe"
               " -device virtio-blk-pci,drive=probe")
    v = VM(disks, more="-nic none", memory=512, name=prefix)
    try:
        require(v.until("ready after", 180), "No desktop in " + v.serial)
        require("stay in memory only" not in v.log(), "Live disk was unavailable")
        v.open("terminal")
        command(v, f"canary make /system/tools/twice.txt -o {MODULE}", "make")
        command(v, f"canary check {MODULE} -o {PROBE}/check.txt", "check")
        command(v, f"canary show {MODULE} -o {PROBE}/show.txt", "show")
        command(v, f"canary call {MODULE} twice 21 -o {PROBE}/value.txt", "call")
        command(v, f"canary call {MODULE} twice 18446744073709551615 -o {PROBE}/wrap.txt",
                "unsigned-wrap")
        command(v, f"canary page -o {PROBE}/page.txt", "page")
        # Display the actual output as well as reading the exported bytes later.
        command(v, f"canary check {MODULE}", "check-terminal")
        command(v, f"canary show {MODULE}", "show-terminal")
        command(v, f"canary call {MODULE} twice 21", "call-terminal")
        command(v, "canary demo", "demo")
        command(v, f"canary check {PROBE}/bad.canary", "bad-module", "refused")
        bad_start = len(v.log())
        command(v, f"canary make {PROBE}/bad.txt -o {PROBE}/no.canary",
                "bad-source", "refused")
        bad_end = len(v.log())
        command(v, f"canary call {MODULE} twice 21 -o {PROBE}/keep.txt",
                "keep-output", "refused")
        v.type(f"run /system/tools/hello.txt =Tailorbird --output {PROBE}/hello.txt\n")
        # The terminal queues keystrokes until compilation and execution end.
        v.type(f"cat {PROBE}/hello.txt\n")
        command(v, f"canary call {MODULE} twice 21", "after-refusal")
        problem = shutdown(v)
    except (BrokenPipeError, EOFError) as error:
        if not v.on():
            raise RuntimeError(f"QEMU exited ({v.p.returncode}), see {v.serial}") from error
        raise
    finally:
        v.end()
        v.p.wait(timeout=10)
    log = v.log()
    bad = SYNTAX_STOP.sub("", log[bad_start:bad_end], count=1)
    require("The gate is open." in Path(v.serial).read_text(errors="replace"), "Missing UEFI entry")
    require(not STOP.search(log[:bad_start] + bad + log[bad_end:]),
            "Unexpected process stop in " + v.serial)
    return problem


def verify(base, probe, canary):
    # Never inspect a still-mounted FAT volume. Require the exact directory so
    # an unreadable file, an unexpected name or a zero-byte partial cannot pass.
    run("fsck.vfat", "-n", probe)
    entries = run("mdir", "-b", "-i", probe, "::/").decode().splitlines()
    names = [e.rsplit("/", 1)[-1].lower() for e in entries]
    expected = set(INPUTS) | {"double.canary", "check.txt", "show.txt", "value.txt",
                              "wrap.txt", "page.txt", "hello.txt"}
    require(len(names) == len(expected) and set(names) == expected,
            f"Unexpected FAT contents: {entries}")
    files = {name: run("mcopy", "-i", probe, "::/" + name, "-") for name in names}
    for name, body in INPUTS.items():
        require(files[name] == body, f"Changed existing file {name}")
    require(files["hello.txt"] == b"Hello, Tailorbird!\n", "Wrong Humboldt output")
    require(files["check.txt"] == b"accepted\n", "Missing guest checker verdict")
    require(b"twice" in files["show.txt"], "Missing guest contract for twice")
    require(files["value.txt"] == b"42\n", "Wrong guest result for twice(21)")
    require(files["wrap.txt"] == b"18446744073709551614\n", "Wrong unsigned wraparound")
    require(files["page.txt"] == run(canary, "page"), "Guest and host references differ")
    reference = base / "host.canary"
    run(canary, "make", ROOT / "tools/twice.txt", "-o", reference)
    require(files["double.canary"] == reference.read_bytes(), "Host and guest CN02 differ")
    require(files["double.canary"].startswith(b"CN02\x01"), "Expected x86-64 CN02")
    for action in ("check", "show"):
        answer = run(canary, action, reference)
        require(files[action + ".txt"] == answer, f"Guest {action} differs from host")
    for number, name in (("21", "value.txt"), ("18446744073709551615", "wrap.txt")):
        require(run(canary, "call", reference, "twice", number) == files[name],
                f"Host and guest call results differ for twice({number})")
    print("Matching CN02 SHA-256", digest(reference))
    print("Guest and host check, show, page and both calls agree. Humboldt greeting matched.")
    print("Both invalid inputs were refused. No partial module or replacement output.")


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("iso", type=Path)
    parser.add_argument("--canary", type=Path, default=ROOT / "canary.made")
    args = parser.parse_args()
    require(args.iso.is_file() and 0 < args.iso.stat().st_size <= 257 << 20,
            "Use a regular, model-free Tailorbird ISO")
    require(args.canary.is_file() and (ROOT / "tools/twice.txt").is_file(),
            "Build canary.made and use the corresponding checkout")
    before = digest(args.iso)
    with tempfile.TemporaryDirectory(prefix="toolchain-") as folder:
        base = Path(folder)
        require(not re.search(r"[,\s]", folder + OUT), "Use simple temporary and OUT paths")
        live, probe = base / "live.img", base / "probe.img"
        copy_live(args.iso, live)
        require(digest(live) == before, "Initial ISO copy differs")
        fresh_image(live)
        print("ISO SHA-256", before, flush=True)
        print("Evidence prefix", Path(OUT) / base.name, flush=True)
        prepare(probe)
        problem = guest(live, probe, base.name)
        if problem:
            print(problem, "Checking the exports independently.", flush=True)
        require(digest(args.iso) == before, "Source ISO changed")
        verify(base, probe, args.canary.resolve())
        require(not problem, problem)
        print("Guest shut down cleanly.")


if __name__ == "__main__":
    main()
