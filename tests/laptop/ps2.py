#!/usr/bin/env python3
"""Exercise programs/keys.txt with a scripted 8042, no device access.

Run python3 tests/laptop/ps2.py [HUMBOLDT]. The script supplies reads and
checks each write in order. A second test bounds memory for synthetic IRQs.
Protocol references at github.com/torvalds/linux/tree/v6.12
  include/linux/i8042.h, drivers/input/serio/{i8042,libps2}.c,
  drivers/input/mouse/psmouse-base.c
"""
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
H = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("HUMBOLDT", ROOT.parent / "humboldt/humboldt")
KEYS = (ROOT / "programs/keys.txt").read_text()
# Extra argument for the simulated controller. No process, system or driver libraries.
BODY = KEYS[KEYS.index("const K"):KEYS.index("fn main")] + KEYS[KEYS.index("fn slow"):]
BODY = re.sub(r"\b(ready|activate|gather|rate|slow|order_|data_|drain|hear|mouse|port_in|port_out|now)\(",
              r"\1(fixture, ", BODY).replace("(fixture, )", "(fixture)")
DRIVER = r"""
const SCREEN = 2
fn now(f) { f[2] = f[2] + 25000000 return f[2] }
fn take(f, port) {
    i = f[1]
    if i + 2 > len(f[0]) { put("extra request") return 0 }
    if f[0][i] != port { put("wrong port") }
    f[1] = i + 2
    return f[0][i + 1]
}
fn port_in(f, port) { return take(f, port) }
fn port_out(f, port, v) { if take(f, port + 128) != v { put("wrong write") } }
fn ask(to, what, value, arg) {
    if to != (SCREEN | 13 << 8) { put("wrong server") }
    if what == 1 { put(" K", decimal(value)) }
    else { put(" M", decimal(value)) }
}
fn main(trace) {
    f = list(3)
    f[0] = trace
    f[1] = 0
    f[2] = 0
    r = ready(f)
    put(decimal(r))
    if r > 0 {
        if not activate(f, r) { put(" activation failed") }
        else {
            s = bytes(128)
            if r >= 3 { set8(s, WHEEL, r) }
            if gather(f, s) { put(" pending") gather(f, s) }
        }
    }
    if f[1] != len(trace) { put(" unused requests") }
}
"""


def status(value=0):
    return bytes((0x64, value))


def write(port, value):
    return status() + bytes((port + 128, value))


def command(value):
    return write(0x64, value)


def incoming(value, flags=0x21):
    return status(flags) + bytes((0x60, value))


def mouse(value, reply=0xfa):
    data = command(0xd4) + write(0x60, value)
    return data + (incoming(reply) if isinstance(reply, int) else reply)


def run_tests(folder):
    source = folder / "keyboard.txt"
    source.write_text(BODY + DRIVER)
    checks = 0

    def check(trace, wanted):
        nonlocal checks
        result = subprocess.run([H, "run", source, "-"], input=trace, timeout=10, capture_output=True)
        if result.returncode or result.stdout != wanted.encode():
            sys.exit(f"PS/2 expected {wanted!r}, observed {result.stdout[:240]!r} {result.stderr[:400]!r}")
        checks += 1

    halt = status() + command(0xad) + command(0xa7)
    check(status(0xff), "0")
    check(status() + status(2) * 50000, "0")
    check(halt + incoming(0) * 64 + status(1), "0")
    start = halt + status() + command(0x60) + write(0x60, 0x74) + command(0xa8)
    keyboard = command(0xa7) + status() + command(0x60) + write(0x60, 0x65) + command(0xae)
    both = command(0xa7) + status() + command(0x60) + write(0x60, 0x47) + command(0xae)
    end = status() * 2
    absent = start + mouse(0xf6, status() * 3)
    press = incoming(30, 1) + incoming(158, 1)
    check(absent + keyboard + press + end, "1 K30 K286")
    check(absent + status(2) * 50000, "1 activation failed")
    check(start + mouse(0xf6, 0xfe) * 3 + keyboard + end, "1")
    check(start + mouse(0xf6, incoming(0xfa, 0xa1)) + keyboard + end, "1")
    # A stray keyboard ACK does not identify a pointing device.
    check(start + mouse(0xf6, incoming(0xfa, 1) + status() * 2) + keyboard + end, "1")
    rates = b"".join(mouse(n) for n in (0xf3, 200, 0xf3, 100, 0xf3, 80))
    probe = start + mouse(0xf6) + rates
    finish = mouse(0xf3) + mouse(100) + mouse(0xf4) + both
    check(probe + mouse(0xf2) + incoming(12) + keyboard + end, "1")
    basic = start + mouse(0xf6) + mouse(0xf3, 0xfe) * 3 + mouse(0xf6)
    check(basic + mouse(0xf2, 0) + mouse(0xf4) + both + press + end, "2 K30 K286")
    explorer = probe + mouse(0xf2, 4) + finish
    check(explorer + end, "4")
    check(probe + mouse(0xf2) + incoming(0) + finish + press + end, "2 K30 K286")
    resend = start + mouse(0xf6, 0xfe) + mouse(0xf6, incoming(30, 1) + incoming(0xfa))
    wheel = resend + rates + mouse(0xf2) + incoming(3) + finish
    # Positive X, negative Y on the screen, one wheel tick up.
    packet = b"".join(incoming(n) for n in [8, 9, 13, 255])
    motion = 32777 | (32755 << 16) | (32767 << 32)
    check(wheel + packet + end, f"3 M{motion}")
    origin = 32768 | 32768 << 16 | 32768 << 32
    for stream, device, value, ticks in [
        (wheel, 3, 9, 9), (wheel, 3, 247, -9),
        (explorer, 4, 0x1f, -1), (explorer, 4, 0x8a, 10),
    ]:
        scroll = b"".join(incoming(n) for n in [8, 0, 0, value])
        check(stream + scroll + end, f"{device} M{origin + (ticks << 32)}")
    horizontal = b"".join(incoming(n) for n in [8, 0, 0, 0x43])
    check(explorer + horizontal + end, "4")
    check(wheel + incoming(8) + incoming(19, 0x61) + packet + end, f"3 M{motion}")
    check(wheel + incoming(224, 1) + incoming(75, 0x81) + press + end, "3 K30 K286")
    check(wheel + incoming(224, 1) + incoming(75, 1) + end, "3 K203")
    check(wheel + incoming(250, 1) * 96 + status(1) + press + end, "3 pending K30 K286")
    print(f"PS/2 scripted controller passed {checks} traces")


def lifetime(folder):
    # Kernel notice() allocates a fresh HEAD (96 bytes) per wait. Simulate that
    # return under the service's 16 MiB cap and check that the former in-loop wait fails.
    source = folder / "interrupts.txt"
    turn = KEYS[KEYS.index("fn turn"):KEYS.index("fn slow")]
    if "loop { pending = turn(s, pending) }" not in KEYS:
        sys.exit("Check the event loop against the lifetime test")
    prelude = """
fn now() { return 0 }
fn wait(until) { return bytes(96) }
fn gather(s) { set8(s, 0, get8(s, 0) + 1) return 0 }
fn main() {
    pending = 0
    s = bytes(8)
    for i in 0 .. 200000 { ACTION }
    put(decimal(get8(s, 0)))
}
"""
    for broken in [False, True]:
        action = "m = wait(-1) gather(s)" if broken else "pending = turn(s, pending)"
        source.write_text(turn + prelude.replace("ACTION", action))
        r = subprocess.run([H, "run", source, "--memory", "16777216"], timeout=20, capture_output=True)
        if broken:
            if r.returncode != 1 or b"memory" not in r.stderr.lower():
                sys.exit(f"Expected control to exhaust memory, got {r}")
        elif r.returncode or r.stdout != b"200000":
            sys.exit(f"Expected 200000 messages, got {r}")
    print("PS/2 memory passed 200000 simulated notices, retained-message control rejected")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        run_tests(Path(tmp))
        lifetime(Path(tmp))
