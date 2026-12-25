#!/usr/bin/env python3
"""A disk that becomes so slow that the driver gives up. What it says about the orders after that has to be true: a read that is done brought
the right sector, and a write that is done and made safe lies on the disk.

slow_disk.py IMAGE [nvme|ahci|virtio|usb], with IMAGE from: image_with.sh HUMBOLDT KERNEL.canary tests/programs/slow_disk.txt IMAGE"""
import os, re, struct, sys, time
from vm import VM, OUT, disk
image = sys.argv[1]; kind = sys.argv[2] if len(sys.argv) > 2 else 'nvme'; f = OUT + 'slow.disk'; bad = []
with open(f, 'wb') as o:
    for i in range(65536): o.write(struct.pack('<Q', i) * 64)
def sector(i):
    with open(f, 'rb') as o: o.seek(i * 512); return struct.unpack('<Q', o.read(8))[0]
device = {'nvme': ' -device nvme,serial=2,drive=d1', 'ahci': ' -device ahci,id=a1 -device ide-hd,bus=a1.0,drive=d1', 'virtio': ' -device virtio-blk-pci,drive=d1', 'usb': ' -device qemu-xhci,id=x1 -device usb-storage,bus=x1.0,drive=d1'}[kind]
v = VM(disk(image) + f' -drive format=raw,file={f},if=none,id=d1,cache=none' + device, name='slow'); n = 0; end = time.time() + 150; over = refused = written = False
while time.time() < end and not over:
    lines = [l[l.index('SLOW: ') + 6:] for l in v.log().replace('\r', '').split('\n')[:-1] if 'SLOW: ' in l]
    for l in lines[n:]:
        print(l, flush=True)
        if l == 'slow please': v.do('block_set_io_throttle d1 ' + ('15000' if kind == 'usb' else '40000') + ' 0 0 0 0 0')      # a stick is asked twice. 13 seconds for 512 KiB: more than the 10 of the driver. While a reset waits for it, this emulator stands still
        if l == 'fast please': v.do('block_set_io_throttle d1 0 0 0 0 0 0')
        m = re.match(r'(read|write) (\d+): (\w+) after \d+ ms, there is (\d+)', l)
        if m and m[3] == 'refused' or int((re.search(r'after (\d+) ms', l) or [0, 0])[1]) > 10000: refused = True      # past the patience of the driver
        if m and m[1] == 'read' and m[3] == 'done' and m[2] != m[4]: bad.append(f'sector {m[2]} was asked for, "done" was said, and it is not there')
        if m and m[1] == 'write': written = m[3] == 'done'
        if l == 'look now' and written and sector(400) != 777: bad.append('a write is "done" and made safe, and the disk still has what was there before')
        over = l == 'end'
    n = len(lines); time.sleep(.05)
time.sleep(1); x = sector(400); v.end()
if x not in (400, 777): bad.append(f'a write was refused, and later {x} came to its place, which was in the buffer by then and never meant for it')
if not over: bad.append('it did not come to its end')
if not refused: bad.append('the disk was never too slow, so nothing was tried')
for b in bad: print('WRONG:', b)
print(f'{len(bad)} wrong'); sys.exit(bool(bad))
