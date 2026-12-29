#!/usr/bin/env python3
"""Exercise Guide and Task Manager on an unmodified, fresh desktop image.

python3 tests/guide/guest.py made.iso [--size 1024x768] [--term network]
Needs Pillow, QEMU and OVMF. Set OVMF_CODE and OVMF_VARS for private firmware,
OUT for pictures and the serial log. The guest has no NIC and uses a snapshot.
Inspect the PNGs for wording and clipping. Pixel changes alone cannot prove either.
"""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time

from PIL import ImageChops

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from vm import ACCEL, VM, firmware


class Desktop(VM):
    """Use vm.py's launcher, keyboard and pictures with a socket-free monitor."""

    def __init__(self, folder, image, size):
        code, nvram = os.getenv("OVMF_CODE"), os.getenv("OVMF_VARS")
        if not code or not nvram:
            code, nvram = firmware()
        self.name = str(folder / "desk")
        self.serial = self.name + ".log"
        local = shutil.copy(nvram, folder / "vars.fd")
        width, height = size
        self.p = subprocess.Popen([
            "qemu-system-x86_64", "-machine", "q35", "-m", "576", "-smp", "2",
            "-accel", ACCEL, "-cpu", "max", "-nic", "none", "-display", "none",
            "-vga", "none", "-device", f"VGA,xres={width},yres={height},vgamem_mb=64",
            "-drive", f"if=pflash,format=raw,readonly=on,file={code}",
            "-drive", f"if=pflash,format=raw,file={local}",
            "-drive", f"file={image},format=raw,if=virtio,snapshot=on",
            "-serial", "file:" + self.serial, "-qmp", "stdio", "-no-reboot",
        ], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)

    def qmp(self, command, **kwargs):
        print(json.dumps({"execute": command, "arguments": kwargs}),
              file=self.p.stdin, flush=True)
        for line in self.p.stdout:
            response = json.loads(line)
            if "error" in response:
                raise RuntimeError(response["error"])
            if "return" in response:
                return response["return"]
        raise RuntimeError("QEMU exited")

    def do(self, command):
        message = self.qmp("human-monitor-command", **{"command-line": command})
        if message:
            raise RuntimeError(f"{command}: {message}")

    def end(self):
        if self.on():
            self.p.terminate()
            try:
                self.p.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.p.kill()
                self.p.wait()


def delta(before, after, box):
    # Ignore antialiasing noise and the desktop's changing clock.
    diff = ImageChops.difference(before.crop(box), after.crop(box)).convert("L")
    return sum(diff.histogram()[8:])


def exercise(v, out, size, term):
    if not v.p.stdout.readline():
        raise RuntimeError("QEMU did not start")
    v.qmp("qmp_capabilities")
    if not v.until("ready after", 150):
        raise AssertionError("No desktop\n" + v.log()[-800:])
    time.sleep(3)
    w, h = size
    body = (10, 100, w - 10, h - 10)
    footer = (5, h - 65, w // 2 - 5, h - 5)

    def shot(name, *keys, before=None, minimum=2000, area=body):
        for key in keys:
            v.key(key)
            time.sleep(.12)
        time.sleep(.5)
        image = v.picture().convert("RGB")
        image.save(out / (name + ".png"))
        if image.size != size:
            raise AssertionError(f"Expected {size}, saw {image.size}")
        changed = delta(before, image, area) if before else None
        print(name, "" if changed is None else f"{changed} changed pixels", flush=True)
        if changed is not None and changed < minimum:
            raise AssertionError(f"{name} changed fewer than {minimum} pixels")
        return image

    def check_stops(expected):
        stopped = re.findall(r"(\w+) stopped: (\d+)\b", v.log())
        if stopped != expected:
            raise AssertionError(f"Expected {expected}, kernel reported {stopped}")

    v.open("guide")
    start = shot("guide-start")
    v.key("ctrl-f")
    time.sleep(.4)
    # A repeated miss must be safe, and replacing it must still find a line.
    v.type("zzzzzzz")
    miss = shot("guide-no-match", "ret", "ret", before=start)
    check_stops([])
    v.key("ctrl-a")
    time.sleep(.2)
    v.type(term)
    shot("guide-match", "ret", before=miss)
    found = shot("guide-dismissed", "esc")
    top = shot("guide-top", "home")
    if term == "battery" and delta(found, top, body) < 2000:
        raise AssertionError("Find did not move the page to the battery guidance")
    bottom = shot("guide-end", "end", before=top)
    back = shot("guide-home", "home", before=bottom)
    other = shot("guide-next", "right", before=back)
    first = shot("guide-previous", "left", before=other)
    if max(delta(top, img, body) for img in (back, first)) > 500:
        raise AssertionError("Guide did not return to the first screen")
    half = shot("guide-half", "meta_l-left", before=first)
    shot("guide-half-next", "right", before=half)
    v.key("alt-f4")
    time.sleep(1)
    check_stops([])

    v.open("calculator")
    v.open("task manager")
    processes = shot("monitor-home", "home", "delete")
    # Even confirming a protected row must leave the service running.
    page = shot("monitor-page", "ret", "pgdn", before=processes)
    last = shot("monitor-last", "end", before=page)
    memory = shot("monitor-memory", "tab", before=last)
    log = shot("monitor-log", "tab", before=memory)
    shot("monitor-half", "tab", "meta_l-left", before=log)
    # Only card (if present) and calculator start with C in this fresh guest.
    selected = shot("monitor-calculator", "home", "c", "c")
    prompt = shot("monitor-prompt", "delete", before=selected, minimum=400, area=footer)
    shot("monitor-cancel", "esc", "ret", before=prompt, minimum=400, area=footer)
    repeat = shot("monitor-repeat", "delete", "delete")
    if delta(prompt, repeat, footer) > 100:
        raise AssertionError("Repeated Delete did not leave the same confirmation visible")
    check_stops([])
    v.key("ret")
    if not v.until(r"calculator stopped: 43\b", 10):
        raise AssertionError("No confirmed calculator termination\n" + v.log()[-800:])
    ended = shot("monitor-ended")
    shot("monitor-responsive", "tab", before=ended)
    check_stops([("calculator", "43")])
    print("PASS Guide round trips and screen changes. Only Calculator stopped after Enter.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    parser.add_argument("--size", choices=["1280x800", "1024x768"], default="1280x800")
    parser.add_argument("--term", choices=["battery", "network", "files"], default="battery")
    args = parser.parse_args()
    size = tuple(map(int, args.size.split("x")))
    out = Path(os.getenv("OUT") or tempfile.mkdtemp(prefix="guide-guest-"))
    out.mkdir(parents=True, exist_ok=True)
    print("Screenshots and serial log in", out, flush=True)
    with tempfile.TemporaryDirectory() as directory:
        guest = Desktop(Path(directory), args.image.resolve(), size)
        try:
            exercise(guest, out, size, args.term)
        finally:
            guest.end()
            if Path(guest.serial).exists():
                shutil.copy(guest.serial, out / "guide-guest.log")
