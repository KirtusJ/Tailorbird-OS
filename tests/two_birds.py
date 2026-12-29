#!/usr/bin/env python3
"""Two disks with Tailorbird in one computer. The one that it was not started from may not change by one byte, and what is saved lies on the other.
If nobody can tell which is which, neither changes. two_birds.py NEW.iso [OLD.iso]. The judges: checksums, a search in the raw disks, and what UEFI
was told to start."""
from concurrent.futures import ThreadPoolExecutor
import hashlib, os, shutil, subprocess, sys, time
from vm import *
new = os.path.abspath(sys.argv[1]); old = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else new; bad = []
def say(ok, t): bad.extend([] if ok else [t]); print(('good  ' if ok else 'WRONG ') + t, flush=True)
def total(f): return hashlib.sha256(open(f, 'rb').read()).digest()
PLUG = {'nvme': '-device nvme,serial={0},drive={0}{1}', 'sata': '-device ide-hd,bus=ide.{2},drive={0}{1}', 'usb': '-device usb-storage,bus=x.0,drive={0}{1}', 'virtio': '-device virtio-blk-pci,drive={0}{1}'}
def both(n, own, other):
    d = OUT + f'birds{n}'; os.makedirs(d, exist_ok=True); word = b'saved in case %d, by the new one' % n; f = []
    for i, x in enumerate((new, old)): p = f'{d}/{i}'; shutil.copy(x, p); os.truncate(p, 200 << 20); f.append(p)
    # the other one was used before, in a computer of its own
    def run(more, name, t):
        v = VM('-device qemu-xhci,id=x ' + more, more='-nic none', name=f'birds{n}{name}', memory=700); ok = v.until('ready after', 150); time.sleep(3); v.open('term')
        v.type(t); time.sleep(1.5); v.picture().save(f'{d}/{name}.png'); v.type('off\n'); end = time.time() + 15
        while v.on() and time.time() < end: time.sleep(.2)
        l = v.log(); v.end(); return ok, l
    part = lambda i, how, first: f'-drive if=none,id=d{i},file={f[i]},format=raw ' + PLUG[how].format(f'd{i}', first, i)
    run(part(1, other, ',bootindex=0'), 'before', 'write /notes/old.txt this was here before\n'); was = [total(x) for x in f]
    ok, l = run(part(1, other, '') + ' ' + part(0, own, ',bootindex=0'), 'both', f'write /notes/new.txt {word.decode()}\n'); t = f'started from {own}, the other on {other}: '
    raw = [open(x, 'rb').read() for x in f]
    say(ok and hashlib.sha256(raw[1]).digest() == was[1], t + 'the other one is as it was'); say(b'this was here before' in raw[1], t + 'and it was in use')
    if own != other: say(word in raw[0], t + 'what was saved lies on the own one')
    else: say(hashlib.sha256(raw[0]).digest() == was[0] and 'nobody can tell' in l, t + 'nobody can tell, so neither is changed, and it says so')
c = [('usb', 'nvme'), ('nvme', 'usb'), ('usb', 'usb')] + ([('sata', 'nvme')] if len(sys.argv) > 3 else [])
# Every case must finish. An exception in a bare thread only writes to stderr.
with ThreadPoolExecutor(max_workers=len(c)) as pool:
    results = [pool.submit(both, i, *x) for i, x in enumerate(c)]
    for result in results:
        result.result()
print(len(bad), 'wrong'); sys.exit(bool(bad))
