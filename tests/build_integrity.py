#!/usr/bin/env python3
"""Exercise the unmodified image builder on trusted inputs and isolated negative controls.

Run after tools/make.sh. Requires iced-x86==1.21.0 for the independent instruction check.
No altered code is executed.
"""
from hashlib import sha256
import mmap
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile

from same_version import catalogue

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import approve_modules as modules
from approve_modules import HALL, KERNEL, ROOT, require

COPY = "file kernel.canary kernel.canary\n"
BOTH = "hall hall hall.humboldt\n" + COPY
PENDING = b"fn pending(x) -> u64\n  link again\n    if x != 0 -> again\n    return 0\n"


def countercheck(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError(f"{fn.__name__} accepted a negative control")


def check_wrappers(args, work):
    """A failed reporter must not leave stale modules or reach the linker."""
    sh = shutil.which("sh")
    if not sh:
        print("SKIP shell wrapper controls (run with POSIX sh in PATH)")
        return
    for name in ("kernel/make.sh", "kernel/check.sh", "hall/make.sh"):
        (work / name).parent.mkdir(exist_ok=True)
        shutil.copyfile(ROOT / name, work / name)
    stub = work / "reporter"
    stub.write_bytes(b"""#!/bin/sh
case "$1" in
    make) for out do :; done; cp ../kernel.canary "$out" ;;
    check) test ! -f ../check-fails ;;
    show) cat ../report; test ! -f ../show-fails ;;
    *) touch ../link-attempted; exit 1 ;;
esac
""")
    stub.chmod(0o700)
    report = modules.run([args.canary, "show", KERNEL], work)
    (work / "report").write_bytes(report)
    modules.run([sh, "kernel/make.sh", "../reporter", "../out"], work)
    require((work / "out").read_bytes() == (work / KERNEL).read_bytes(), "wrapper rejected valid report")
    for cause in ("check-fails", "show-fails", "incomplete"):
        if cause == "incomplete":
            (work / "report").write_bytes(report[:len(report) // 2])
        else:
            (work / cause).touch()
        for group, extra in (("kernel", []), ("hall", ["unused"])):
            cmd = [sh, group + "/make.sh", "../reporter", *extra, "../out"]
            (work / "out").write_bytes(b"stale")
            if group == "hall":
                (work / "out.canary").write_bytes(b"stale")
            result = subprocess.run(cmd, cwd=work, capture_output=True)
            require(result.returncode and not any(work.glob("out*")) and not (work / "link-attempted").exists(),
                    f"{group} wrapper failed to stop on {cause}")
        (work / cause).unlink(missing_ok=True)
    print("PASS shell wrappers discard stale outputs and stop on failed check, show or incomplete report")


def image_evidence(path, kernel, gate, raw):
    """Check the actual ISO file pointed to by the generated CD record, including executable bytes."""
    with path.open("rb") as fd, mmap.mmap(fd.fileno(), 0, access=mmap.ACCESS_READ) as iso:
        record = iso.find(b"\rBOOTX64.EFI;1", 16 * 2048, 512 * 2048) - 32
        require(record >= 16 * 2048 and iso[record] == 46, "missing ISO boot file record")
        block, = struct.unpack_from("<I", iso, record + 2)
        length, = struct.unpack_from("<I", iso, record + 10)
        start = block * 2048
        require(512 <= length <= len(iso) - start, "invalid ISO boot extent")
        efi = iso[start:start + length]
        require(efi[:2] == b"MZ" and efi[408:414] == b".rdata", "unexpected PE layout")
        room, at = struct.unpack_from("<II", efi, 424)
        end, = struct.unpack_from("<I", gate, 24)
        require(4096 <= end <= len(gate) and 512 + end <= at and at + room <= len(efi), "bad gate bounds")
        require(efi[512:512 + end] == gate[:end], "EFI gate mismatch")
        # Compare the code and constants executed by the gate, independently of the self-build copy.
        a, n, c, p, code, rest = struct.unpack_from("<6I", kernel, 8)
        offset = (64 + 4 * a + 16 * n + 24 * c + 8 * p + 63) & -64
        size = ((code + 63) & -64) + rest
        require(4096 + size <= end and efi[4608:4608 + size] == kernel[offset:offset + size],
                "executable kernel differs from checked bytes")
        parcel = efi[at:at + room]
        require(parcel.startswith(b"TAIRBOS1"), "missing boot catalogue")
        items = catalogue(parcel)
        for name, data in [(KERNEL, kernel), ("hall", raw), ("build.txt", (ROOT / "build.txt").read_bytes())]:
            require(items.get(name) == (data, 0), "image content mismatch for " + name)
        print(f"PASS ISO gate, {size} executable kernel bytes, kernel copy, mapped hall and builder, "
              f"sha256 {sha256(iso).hexdigest()}")


def exercise(args, work):
    digest = modules.review(args, work)
    check_wrappers(args, work)

    def build(text, error=None, mode="efi"):
        out = work / "result"
        out.unlink(missing_ok=True)
        (work / "minimal").write_bytes(text.encode())
        cmd = modules.builder_args(args.humboldt, "minimal", mode, out.name)
        proc = subprocess.run(cmd, cwd=work, capture_output=True)
        log = (proc.stdout + proc.stderr).decode("utf8", "replace")
        if error:
            require(proc.returncode != 0 and error in log, f"expected '{error}', got {proc.returncode}: {log[-400:]}")
            require(not out.exists() or out.stat().st_size == 0, "partial image after refusal")
            return None
        require(proc.returncode == 0, log[-400:])
        return out.read_bytes()

    kernel = (work / KERNEL).read_bytes()
    linked = (work / HALL).read_bytes()
    efi = build(BOTH)
    items = catalogue(efi)
    raw = items["hall"][0]
    require(items[KERNEL] == (kernel, 0) and sha256(raw).digest() == digest, "wrong embedded parts")
    gate = build(COPY, mode="gate")
    image_evidence(args.image, kernel, gate, raw)
    countercheck(image_evidence, args.image, kernel, b"x" + gate[1:], raw)
    countercheck(image_evidence, args.image, kernel, gate, raw[:-1])
    require(catalogue(build(COPY))[KERNEL] == (kernel, 0), "minimal image needs no hall")
    # Exercise the real fallback to the catalogue name, without a host command.
    (work / "hall").rename(work / "hall-src")
    (work / HALL).rename(work / "linked")
    (work / "hall").write_bytes(raw)
    require(build(BOTH) == efi, "guest self-build did not reproduce the host bytes")
    (work / "hall").unlink()
    (work / "hall-src").rename(work / "hall")
    (work / "linked").rename(work / HALL)
    (work / "raw").write_bytes(raw)
    raw_manifest = "hall hall raw\n" + COPY
    require(build(raw_manifest) == efi, "host and self-build formats disagree")
    print(f"PASS host ELF, raw hall, gate and minimal image, hall sha256 {digest.hex()}")

    (work / "raw").write_bytes(raw[:-1] + bytes([raw[-1] ^ 1]))
    build(raw_manifest, "hall differs from reviewed build")
    (work / HALL).write_bytes(b"\x7fELF")
    build(BOTH, "short humboldt command")
    # Alter the first byte of the final archive member, the part actually used.
    start, = struct.unpack_from("<Q", linked, 184)
    at = start + 4
    for _ in range(10):
        at += 4 + struct.unpack_from("<I", linked, at)[0]
    changed = bytearray(linked)
    changed[at + 4] ^= 1
    (work / HALL).write_bytes(changed)
    build(BOTH, "hall differs from reviewed build")
    (work / HALL).write_bytes(linked[:at + 5])
    build(BOTH, "truncated functions")
    (work / HALL).write_bytes(linked)
    build(BOTH + BOTH, "duplicate hall entry")
    build("file hall raw\n", "invalid or duplicate hall entry")
    build("hall other raw\n", "invalid or duplicate hall entry")
    build("file hall\0x raw\n", "invalid part name")
    build(COPY + COPY, "duplicate kernel entry")
    build("file kernel.canary raw\n", "invalid or duplicate kernel entry")
    print("PASS modified ELF member and raw hall, truncation, aliases and duplicate entries refused")

    (work / KERNEL).unlink()
    build(COPY, "this file is missing", "gate")
    (work / KERNEL).write_bytes(b"CN")
    build(COPY, "file is too short", "gate")
    changed = bytearray(kernel)
    changed[-33] ^= 1
    (work / KERNEL).write_bytes(changed)
    build(COPY, "checksum does not fit", "gate")
    changed[-32:] = sha256(changed[:-32]).digest()
    (work / KERNEL).write_bytes(changed)
    modules.run([args.canary, "check", KERNEL], work)
    build(COPY, "kernel differs from reviewed build", "gate")
    print("PASS missing, short, stale and changed kernel with a new valid trailer refused")

    # Compile one extra, unused function. No boot or execution of this fixture.
    probe = work / "pending.txt"
    probe.write_bytes(PENDING)
    modules.run([args.canary, "make", *modules.sources("kernel"), probe, "-o", work / KERNEL], ROOT)
    report = modules.run([args.canary, "show", KERNEL], work).decode("utf8")
    require("may never end" in report, "negative fixture no longer exercises nontermination")
    countercheck(modules.check_module, args.canary, work / KERNEL)
    build(COPY, "kernel differs from reviewed build", "gate")
    countercheck(modules.check_report, "", 1)
    countercheck(modules.check_report, "fn f()\n  # 3 bytes, always ends\n", 2)
    countercheck(modules.scalar_code, bytes.fromhex("66 0f ef c0"), [0])  # pxor xmm0,xmm0
    countercheck(modules.scalar_code, bytes.fromhex("c5 f8 77"), [0])     # vzeroupper
    countercheck(modules.scalar_code, b"\x0f", [0])                        # truncated
    print("PASS potential nontermination, missing reports, SIMD and incomplete instructions refused")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        exercise(modules.arguments(image=True), Path(d))
    print("G5 builder and counterchecks passed.")
