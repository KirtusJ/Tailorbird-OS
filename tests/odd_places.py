#!/usr/bin/env python3
"""Orders for a disk whose data begins in the middle of a page of memory, and orders that make no sense. Each sector of the disk has its number in it.

odd_places.py IMAGE [nvme|ahci|virtio|usb], with IMAGE from: image_with.sh HUMBOLDT KERNEL.canary tests/programs/odd_places.txt IMAGE"""
import re, struct, sys
from vm import VM, OUT, disk
image = sys.argv[1]; kind = sys.argv[2] if len(sys.argv) > 2 else 'nvme'; f = OUT + f'odd.{kind}.disk'; bad = []
with open(f, 'wb') as o:
    for i in range(65536): o.write(struct.pack('<Q', i) * 64)
device = {'nvme': ' -device nvme,serial=2,drive=d1', 'ahci': ' -device ahci,id=a1 -device ide-hd,bus=a1.0,drive=d1', 'virtio': ' -device virtio-blk-pci,drive=d1', 'usb': ' -device qemu-xhci,id=x1 -device usb-storage,bus=x1.0,drive=d1'}[kind]
v = VM(disk(image) + f' -drive format=raw,file={f},if=none,id=d1' + device, name='odd' + kind); over = v.until('ODD: end', 100); log = v.log().replace('\r', ''); v.end()
l = re.findall(r'^ODD: (.*)', log, re.M); want = ['the longest one: wrong 0', 'written 1', 'refused 6 of 6', 'after that wrong 0', 'end after 81']
if l != want: bad += [x for x in l if x not in want][:12] + ['not said: ' + x for x in want if x not in l]
bad += [x for x in log.split('\n') if ' stopped: ' in x]
d = open(f, 'rb').read()
for i in range(65536):
    x = struct.unpack_from('<Q', d, i * 512)[0]
    if x != (777000 + i - 40000 if 40000 <= i < 40020 else i): bad.append(f'sector {i} of the disk has {x}')
for b in bad[:20]: print('WRONG:', b)
print(f'{kind}: {len(bad)} wrong'); sys.exit(bool(bad))
