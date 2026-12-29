#!/usr/bin/env python3
"""Boot a disposable guest with two isolated DHCP servers. No host traffic.

python3 tests/net_failover.py made.iso [virtio-net-pci|e1000|e1000e|none]
Set OVMF_CODE and OVMF_VARS for a private firmware install. QMP uses stdio.
The different subnets identify which device actually exchanged DHCP packets.
"""
import argparse
import os
import json
from pathlib import Path
import shutil
import subprocess
import time
import tempfile
from vm import firmware


class Guest:
    def __init__(self, folder, image, card, wire=None, usb_wire=None, usb_boot=False):
        code, var = os.getenv("OVMF_CODE"), os.getenv("OVMF_VARS")
        if not code or not var:
            code, var = firmware()
        local_vars = shutil.copy(var, folder / "vars.fd")
        self.serial = folder / "serial.log"
        self.cursor = 0
        if card == "none":
            network = ["-device", "qemu-xhci,id=x",
                       "-netdev", "user,id=phone,net=10.8.0.0/24,restrict=on"]
        elif wire is None:
            network = [
                "-netdev", "user,id=cable,net=10.7.0.0/24,restrict=on",
                "-device", f"{card},netdev=cable,id=wired,romfile=",
                "-device", "qemu-xhci,id=x",
                "-netdev", "user,id=phone,net=10.8.0.0/24,restrict=on",
            ]
        else:
            network = ["-netdev", f"socket,id=n0,fd={wire.fileno()}",
                       "-device", f"{card},netdev=n0,id=wired,romfile="]
        if usb_wire is not None:
            if wire is None:
                raise ValueError("a USB test peer needs a private wired peer")
            network += ["-device", "qemu-xhci,id=x",
                        "-netdev", f"socket,id=phone,fd={usb_wire.fileno()}",
                        "-device", "usb-net,netdev=phone,bus=x.0,mac=52:54:00:02:03:04"]
        drive = ["-drive", f"file={image},format=raw,if=virtio,snapshot=on"]
        if usb_boot:
            if "qemu-xhci,id=x" not in network:
                raise ValueError("USB boot requires the test xHCI controller")
            drive = ["-drive", f"file={image},format=raw,if=none,id=osdisk,snapshot=on",
                     "-device", "usb-storage,bus=x.0,drive=osdisk,bootindex=0"]
        self.p = subprocess.Popen([
            "qemu-system-x86_64", "-machine", "q35", "-m", "1024", "-smp", "2",
            "-accel", os.getenv("ACCEL", "tcg,thread=multi"), "-cpu", "max",
            "-display", "none", "-serial", f"file:{self.serial}", "-qmp", "stdio", "-no-reboot",
            "-drive", f"if=pflash,format=raw,readonly=on,file={code}",
            "-drive", f"if=pflash,format=raw,file={local_vars}",
            *network, *drive,
        ], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
           pass_fds=tuple(w.fileno() for w in (wire, usb_wire) if w is not None))
        if not self.p.stdout.readline():
            raise RuntimeError("QEMU did not start")
        self.qmp("qmp_capabilities")

    def qmp(self, command, **args):
        print(json.dumps({"execute": command, "arguments": args}), file=self.p.stdin, flush=True)
        for line in self.p.stdout:
            data = json.loads(line)
            if "error" in data:
                raise RuntimeError(data["error"])
            if "return" in data:
                return data["return"]
        raise RuntimeError("guest exited")

    def log(self):
        return self.serial.read_text(errors="replace")

    def wait(self, message, timeout=35):
        start = time.monotonic()
        while self.p.poll() is None and time.monotonic() - start < timeout:
            text = self.log()
            found = text.find(message, self.cursor)
            if found >= 0:
                self.cursor = found + len(message)
                print(f"good  {message} ({time.monotonic()-start:.1f}s)", flush=True)
                return
            time.sleep(.1)
        raise AssertionError(f"missing {message!r}\n{self.log()[-1400:]}")

    def plug(self):
        self.qmp("device_add", driver="usb-net", bus="x.0", netdev="phone", id="tether",
                 mac="52:54:00:02:03:04")

    def cable(self, up):
        self.qmp("set_link", name="wired", up=up)

    def close(self):
        if self.p.poll() is None:
            self.p.terminate()
            self.p.wait(timeout=10)


WIRED = "network address 10.7.0.15"
USB = "network address 10.8.0.15"


def check(g, cycles):
    g.wait(WIRED, 150)
    g.plug()
    time.sleep(5)
    if USB in g.log():
        raise AssertionError("phone took precedence while Ethernet was up")
    for i in range(cycles):
        g.cable(False)
        g.wait(USB)
        g.cable(True)
        g.wait(WIRED)
        g.cable(False)
        g.wait(USB)
        g.qmp("device_del", id="tether")
        g.wait("network: Not connected. The cable is out")
        g.plug()
        g.wait(USB)
        g.cable(True)
        g.wait(WIRED)
        if " stopped:" in g.log():
            raise AssertionError(g.log()[-1400:])
        print(f"good  cycle {i + 1} wired preference, failover, removal and same-MAC replug", flush=True)


def usb_only(g, cycles):
    absent = "network: Not connected. No supported network adapter was found."
    g.wait(absent, 150)
    for i in range(cycles):
        g.plug()
        g.wait(USB)
        g.wait("network: No internet.")
        g.qmp("device_del", id="tether")
        g.wait(absent)
    if "network: Connected." in g.log() or " stopped:" in g.log():
        raise AssertionError(g.log()[-1400:])
    print("good  no adapter, USB-only DHCP without internet, device removed")


def controls(g):
    """Use real desktop shortcuts. Requires an image that opens an unlocked desk."""
    def key(k):
        error = g.qmp("human-monitor-command", **{"command-line": f"sendkey {k} 80"})
        if error:
            raise RuntimeError(error)
        time.sleep(.5)

    g.wait("ready after", 150)
    time.sleep(4)
    key("meta_l-n")
    time.sleep(3)
    key("ctrl-4")
    g.wait("network: Not connected. Networking is off")
    key("ctrl-3")
    g.wait("network: Not connected. Waiting for a USB")
    g.plug()
    g.wait(USB)
    key("ctrl-2")
    g.wait(WIRED)
    g.cable(False)
    g.wait("network: Not connected. The cable is out")
    time.sleep(3)
    if USB in g.log()[g.cursor:]:
        raise AssertionError("forced wired mode fell back to USB")
    key("ctrl-1")
    g.wait(USB)
    g.cable(True)
    g.wait(WIRED)
    if " stopped:" in g.log():
        raise AssertionError(g.log()[-1400:])
    print("good  Super+N and all four keyboard choices")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image")
    parser.add_argument("card", nargs="?", default="virtio-net-pci", choices=["virtio-net-pci", "e1000", "e1000e", "none"])
    parser.add_argument("--controls", action="store_true", help="use Super+N on an unlocked desktop")
    parser.add_argument("--usb-boot", action="store_true", help="boot via the same xHCI controller as the phone")
    parser.add_argument("--cycles", type=int, default=1)
    args = parser.parse_args()
    if args.cycles < 1 or (args.controls and (args.cycles != 1 or args.card == "none")):
        parser.error("choose at least one cycle, or use --controls alone")
    with tempfile.TemporaryDirectory() as d:
        guest = Guest(Path(d), args.image, args.card, usb_boot=args.usb_boot)
        try:
            if args.controls:
                controls(guest)
            elif args.card == "none":
                usb_only(guest, args.cycles)
            else:
                check(guest, args.cycles)
        finally:
            guest.close()
