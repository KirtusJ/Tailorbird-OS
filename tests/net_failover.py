#!/usr/bin/env python3
"""Boot a disposable guest with two isolated DHCP servers. No host traffic.

python3 tests/net_failover.py made.iso [virtio-net-pci|e1000|e1000e]
Set OVMF_CODE and OVMF_VARS for a private firmware install. QMP uses stdio.
The different subnets identify which device actually exchanged DHCP packets.
"""
import os
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time
import tempfile
from vm import firmware


class Guest:
    def __init__(self, folder, image, card):
        code, var = os.getenv("OVMF_CODE"), os.getenv("OVMF_VARS")
        if not code or not var:
            code, var = firmware()
        local_vars = shutil.copy(var, folder / "vars.fd")
        self.serial = folder / "serial.log"
        self.cursor = 0
        self.p = subprocess.Popen([
            "qemu-system-x86_64", "-machine", "q35", "-m", "1024", "-smp", "2",
            "-accel", os.getenv("ACCEL", "tcg,thread=multi"), "-cpu", "max",
            "-display", "none", "-serial", f"file:{self.serial}", "-qmp", "stdio", "-no-reboot",
            "-drive", f"if=pflash,format=raw,readonly=on,file={code}",
            "-drive", f"if=pflash,format=raw,file={local_vars}",
            "-drive", f"file={image},format=raw,if=virtio,snapshot=on",
            "-netdev", "user,id=cable,net=10.7.0.0/24,restrict=on",
            "-device", f"{card},netdev=cable,id=wired,romfile=",
            "-device", "qemu-xhci,id=x",
            "-netdev", "user,id=phone,net=10.8.0.0/24,restrict=on",
        ], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        if not self.p.stdout.readline():
            sys.exit("QEMU did not start")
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


def check(g):
    wired, usb = "network address 10.7.0.15", "network address 10.8.0.15"
    g.wait(wired, 150)
    g.plug()
    time.sleep(5)
    if usb in g.log():
        raise AssertionError("phone took precedence while Ethernet was up")
    g.cable(False)
    g.wait(usb)
    g.cable(True)
    g.wait(wired)
    g.cable(False)
    g.wait(usb)
    g.qmp("device_del", id="tether")
    g.wait("network: Not connected. The cable is out")
    g.plug()
    g.wait(usb)
    g.cable(True)
    g.wait(wired)
    if " stopped:" in g.log():
        raise AssertionError(g.log()[-1400:])
    print("good  wired preference, failover, removal and same-MAC replug")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        guest = Guest(Path(d), sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "virtio-net-pci")
        try:
            check(guest)
        finally:
            guest.close()
