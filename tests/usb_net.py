#!/usr/bin/env python3
"""A network that hangs on USB, as with an adapter or a phone: it comes and goes while the system runs, once as CDC-ECM and once as RNDIS (the device of
the emulator speaks both; for RNDIS a second image is made that likes it better). That what comes over it is whole is tried by
NET=usb with talk.py and gallery.py.

usb_net.py HUMBOLDT KERNEL.canary"""
import os, re, subprocess, sys, time
os.chdir(os.path.dirname(os.path.abspath(__file__)) + '/..'); sys.path.insert(0, 'tests')
from vm import VM, OUT, disk
H, K = [os.path.abspath(x) for x in sys.argv[1:3]]; bad = []
def say(ok, w): print('good ' if ok else 'WRONG', w, flush=True); ok or bad.append(w)
usb = open('programs/usb.txt').read(); like = 'if w[W_HOW] == 1 { return w }'; assert usb.count(like) == 1
for how in ('CDC-ECM', 'RNDIS'):
    try:
        if how == 'RNDIS': open('programs/usb.txt', 'w').write(usb.replace(like, 'if w[W_HOW] == 2 { return w }'))
        # the device names RNDIS first, so without this it would be asked for that alone
        r = subprocess.run(['sh', 'tests/console.sh', H, K, OUT + 'usb_net.img'], capture_output=True, text=True)
    finally: open('programs/usb.txt', 'w').write(usb)
    if r.returncode: sys.exit(r.stdout + r.stderr)
    v = VM(disk(OUT + 'usb_net.img', 'usb'), more='-netdev user,id=n0', name='usb_net'); say(v.until('console ready', 120), how + ': it starts'); v.connect()
    def wait(w, t=25):
        a = time.time()
        while time.time() - a < t:
            l = re.findall(r'network: (.*)', v.told())
            if l and l[-1].startswith(w): return time.time() - a
            time.sleep(.1)
        return None
    time.sleep(6); say('network: Not connected' in v.log(), how + ': nothing there, "Not connected"')
    for turn in (1, 2):
        v.do('device_add usb-net,netdev=n0,id=un'); t = wait('Connected'); say(t is not None, f'{how}: plugged in, time {turn}: Connected after {t and round(t, 1)} s')
        v.do('device_del un'); t = wait('Not connected'); say(t is not None, f'{how}: pulled out: Not connected after {t and round(t, 1)} s')
    l = v.log(); say(not re.findall(r'(\w+ stopped: (?!43)\d+)', l), how + ': no part stopped'); v.end()
print(f'{len(bad)} wrong'); sys.exit(bool(bad))
