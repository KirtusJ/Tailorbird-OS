#!/usr/bin/env python3
"""A disk on which sector 700 cannot be read and sector 800 cannot be written. Orders for those have to be refused, and the ones after them have to be right.

bad_sector.py IMAGE [nvme|ahci|virtio|usb], with IMAGE from: image_with.sh HUMBOLDT KERNEL.canary tests/programs/bad_sector.txt IMAGE"""
import re, struct, sys, time
from vm import VM, OUT, disk
image = sys.argv[1]; kind = sys.argv[2] if len(sys.argv) > 2 else 'nvme'; f = OUT + 'bad.disk'; bad = []
with open(f, 'wb') as o:
    for i in range(65536): o.write(struct.pack('<Q', i) * 64)
device = {'nvme': ' -device nvme,serial=2,drive=d1', 'ahci': ' -device ahci,id=a1 -device ide-hd,bus=a1.0,drive=d1,rerror=report,werror=report', 'virtio': ' -device virtio-blk-pci,drive=d1,rerror=report,werror=report', 'usb': ' -device qemu-xhci,id=x1 -device usb-storage,bus=x1.0,drive=d1,rerror=report,werror=report'}[kind]
fault = lambda n, t, s: f'file.inject-error.{n}.event=none,file.inject-error.{n}.iotype={t},file.inject-error.{n}.sector={s},file.inject-error.{n}.errno=5,file.inject-error.{n}.once=off,file.inject-error.{n}.immediately=off'
v = VM(disk(image) + f' -drive driver=raw,file.driver=blkdebug,file.image.driver=file,file.image.filename={f},{fault(0, "read", 700)},{fault(1, "write", 800)},if=none,id=d1' + device, name='bad')
over = v.until('BAD: end', 200); l = re.findall(r'BAD: (read|write) (\d+): (refused|done, (\d+))', v.log()); v.end()
if not over: bad.append('it did not come to its end')
if len(l) != 35: bad.append(f'{len(l)} of 35 orders were tried')
for w, at, r, x in l:
    if (r == 'refused') != ((w, at) in (('read', '700'), ('read', '690'), ('write', '800'))): bad.append(f'{w} {at}: {r}')
    elif w == 'read' and r != 'refused' and x != ('777' if 810 <= int(at) < 815 else at): bad.append(f'read {at}: there is {x}')
d = open(f, 'rb').read()
for i in range(65536):
    x = struct.unpack_from('<Q', d, i * 512)[0]
    if x != (777 if 810 <= i < 815 else i): bad.append(f'sector {i} of the disk has {x}')
for b in bad[:20]: print('WRONG:', b)
print(f'{kind}: {len(bad)} wrong'); sys.exit(bool(bad))
