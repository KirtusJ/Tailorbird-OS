#!/usr/bin/env python3
"""Review Canary build outputs. --propose rebuilds and prints pins, never installs them.

Run in a trusted source checkout with a reviewed Canary and Humboldt. The normal
path checks the outputs of tools/make.sh. A proposal builds isolated replacements.
"""
import argparse
from hashlib import sha256
from pathlib import Path
import re
import shutil
import struct
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
BUILD_FILES = ("build.txt", "gate/gate.s", "gate/gate.ld", "hall/hall.s", "hall/hall.ld", "tools/as.hb")
KERNEL = "kernel.canary"
HALL = "hall.humboldt"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def arguments(proposals=False, image=False):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--canary", required=True, type=Path)
    parser.add_argument("--humboldt", required=True, type=Path, help="native, unextended Humboldt")
    parser.add_argument("--elf", type=Path, help="Linux Humboldt for linking when the host uses an .exe")
    parser.add_argument("--hall-module", type=Path, default=ROOT / (HALL + ".canary"))
    if image:
        parser.add_argument("--image", type=Path, default=ROOT / "made.iso", help="fresh ISO from tools/make.sh")
    if proposals:
        parser.add_argument("--propose", action="store_true", help="rebuild and print candidate pins for review")
    args = parser.parse_args()
    h = args.humboldt.resolve(strict=True)
    args.canary = args.canary.resolve(strict=True)
    args.humboldt = h
    args.elf = (args.elf or (h.with_suffix("") if h.suffix.lower() == ".exe" else h)).resolve(strict=True)
    return args


def run(cmd, cwd):
    result = subprocess.run(cmd, cwd=cwd, capture_output=True)
    if result.returncode:
        detail = (result.stdout + result.stderr).decode("utf8", "replace")
        raise ValueError(f"{Path(cmd[0]).name} {cmd[1]} failed\n{detail[-1500:]}")
    return result.stdout


def sources(group):
    """Follow the actual ordered for-loop in make.sh, including its C-locale globs."""
    folder = ROOT / group
    script = (folder / "make.sh").read_text("utf8")
    patterns, = re.findall(r"for f in ([^;]+); do", script)
    ordered = []
    for token in patterns.split():
        files = sorted(folder.glob(token + ".txt" if group == "kernel" else token))
        require(files, f"missing {group} inputs for {token}")
        ordered.extend(p.resolve().relative_to(ROOT).as_posix() for p in files)
    return ordered


def check_report(text, count):
    require(count > 0 and "may never end" not in text, "empty module or function may never end")
    sections = re.split(r"^fn ", text, flags=re.M)[1:]
    require(len(sections) == count, "incomplete function report")
    for fn in sections:
        verdicts = re.findall(r"^  # [0-9]+ bytes, (.*)$", fn, re.M)
        require(len(verdicts) == 1 and verdicts[0].split(",")[0] == "always ends",
                "no termination proof for " + fn.splitlines()[0])


def check_module(canary, path):
    data = path.read_bytes()
    require(len(data) >= 96 and data[:5] == b"CN02\x01", "expected an x86-64 Canary module")
    require(sha256(data[:-32]).digest() == data[-32:], "invalid Canary trailer")
    count, = struct.unpack_from("<I", data, 12)
    run([canary, "check", path.name], path.parent)
    report = run([canary, "show", path.name], path.parent).decode("utf8")
    check_report(report.replace("\r\n", "\n"), count)
    print(f"{path.name}: {count} functions always end, sha256 {sha256(data).hexdigest()}")
    return data


def scalar_code(code, entries):
    """Decode complete instructions, including alignment padding, without running them."""
    from iced_x86 import Decoder, EncodingKind, InstructionInfoFactory, Mnemonic, RegisterExt
    admitted = """ADD AND BSWAP CALL CMOVA CMOVAE CMOVB CMOVBE CMOVE CMOVNE CMP DIV IMUL INT3
                  JA JAE JB JBE JE JMP JNE LEA MOV MOVZX OR POP PUSH RET ROR SHL SHR SUB TEST TZCNT XOR"""
    allowed = {getattr(Mnemonic, op) for op in admitted.split()}
    info = InstructionInfoFactory()
    starts = set()
    for ins in Decoder(64, code):
        require(not ins.is_invalid and ins.encoding == EncodingKind.LEGACY and ins.mnemonic in allowed
                and all(RegisterExt.is_gpr(r.register) for r in info.info(ins).used_registers()),
                f"unapproved kernel instruction at {ins.ip:#x}: {ins}")
        starts.add(ins.ip)
    require(starts and set(entries) <= starts, "invalid kernel function boundary")
    return len(starts)


def check_kernel(data):
    args, count, constants, plans, length = struct.unpack_from("<5I", data, 8)
    table = 64 + 4 * args
    offset = (table + 16 * count + 24 * constants + 8 * plans + 63) & -64
    require(offset + length <= len(data) - 32, "truncated kernel code")
    entries = [struct.unpack_from("<I", data, table + 16 * i)[0] for i in range(count)]
    total = scalar_code(data[offset:offset + length], entries)
    print(f"kernel: {length} code bytes, {total} decoded scalar instructions including padding")


def stage(work):
    for name in BUILD_FILES:
        (work / name).parent.mkdir(exist_ok=True)
        shutil.copyfile(ROOT / name, work / name)


def builder_args(humboldt, manifest, mode, output):
    return [humboldt, "run", "build.txt", manifest, "=" + mode, "--read", ".",
            "--allow", "programs", "--allow", "log", "--memory", "1800000000",
            "--steps", "1000000000000", "--output", output]


def review(args, work, propose=False):
    stage(work)
    for label, path in (("Canary", args.canary), ("Humboldt", args.humboldt), ("link ELF", args.elf)):
        print(f"{label} sha256 {sha256(path.read_bytes()).hexdigest()}")
    if propose:
        for group, out in (("kernel", KERNEL), ("hall", HALL + ".canary")):
            run([args.canary, "make", *sources(group), "-o", work / out], ROOT)
    else:
        shutil.copyfile(ROOT / KERNEL, work / KERNEL)
        shutil.copyfile(args.hall_module, work / (HALL + ".canary"))
    kernel = check_module(args.canary, work / KERNEL)
    check_kernel(kernel)
    check_module(args.canary, work / (HALL + ".canary"))
    run([args.canary, "humboldt", HALL + ".canary", args.elf, "-o", HALL, "--needs", "avx2"], work)
    linked = (work / HALL).read_bytes()
    if not propose:
        require(linked == (ROOT / HALL).read_bytes(), "hall command disagrees with checked module and linker")
    print(f"linked hall command sha256 {sha256(linked).hexdigest()}")
    run(builder_args(args.humboldt, "=", "hall-sum", "digest"), work)
    digest = (work / "digest").read_bytes()
    require(len(digest) == 32, "expected one SHA-256 for assembled hall")
    lines = (work / "build.txt").read_text("utf8").splitlines()
    for label, value in (("KERNEL", sha256(kernel).digest()), ("HALL", digest)):
        pin = f"data APPROVED_{label} = {value.hex(' ')}"
        if propose:
            print(pin)
        else:
            require(lines.count(pin) == 1, "reviewed pin mismatch for " + label)
    return digest


if __name__ == "__main__":
    options = arguments(proposals=True)
    with tempfile.TemporaryDirectory() as d:
        review(options, Path(d), options.propose)
    print("Candidate only. Review both sources and pins." if options.propose else "Both reviewed pins match.")
