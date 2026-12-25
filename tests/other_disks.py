#!/usr/bin/env python3
"""The system runs from a stick in a computer whose own disks hold something else. Nothing on them may change unless somebody saves something there.
other_disks.py FILE.iso     Four disks: one with Windows' kinds of partitions and noise, an empty one, one with a FAT partition for UEFI, one full of noise"""
import hashlib, os, subprocess, sys, time
from vm import VM, OUT, disk
D = OUT + 'others'; os.makedirs(D, exist_ok=True); f = [f'{D}/{i}' for i in range(4)]; stick = D + '/stick'
subprocess.run(['cp', sys.argv[1], stick], check=True); os.truncate(stick, os.path.getsize(stick) + (512 << 20))
for i, x in enumerate(f):
    with open(x, 'wb') as o: o.write(os.urandom(96 << 20) if i != 1 else b''); o.truncate(96 << 20)
for i, kinds in ((0, ('ef00', '0c01', '0700')), (2, ('ef00',))):
    a = ['sgdisk', '-Z', '-o']; n = 1
    for k in kinds: a += ['-n', f'{n}:0:+{30}M', '-t', f'{n}:{k}']; n += 1
    subprocess.run(a + [f[i]], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
subprocess.run(['mformat', '-i', f[2] + '@@1M', '-F', '-T', str(30 << 11), '-h', '64', '-s', '32', '::'], check=True)
total = lambda: [hashlib.sha256(open(x, 'rb').read()).hexdigest() for x in f]; before = total()
more = f'-drive file={f[0]},format=raw,if=none,id=e0 -device nvme,drive=e0,serial=a -device ahci,id=ah -drive file={f[1]},format=raw,if=none,id=e1 -device ide-hd,bus=ah.0,drive=e1 -drive file={f[2]},format=raw,if=none,id=e2 -device ide-hd,bus=ah.1,drive=e2 -drive file={f[3]},format=raw,if=virtio'
v = VM(disk(stick, 'usb', keep=True), more=more, name='others', memory=1024); ok = v.until('ready after', 200); time.sleep(10)
v.open('term'); v.type('write /notes/kept.txt still here\n'); time.sleep(3); v.type('ls /disks\n'); time.sleep(2); v.picture().save(D + '/look.png'); v.type('off\n'); e = time.time() + 30
while v.on() and time.time() < e: time.sleep(.2)
v.end(); after = total(); print('it started' if ok else 'WRONG it did not start')
for i in range(4): print('good ' if before[i] == after[i] else 'WRONG', ('three partitions of Windows', 'an empty disk', 'a partition for UEFI with FAT', 'noise without partitions')[i], 'is as it was' if before[i] == after[i] else 'was changed')
if '--save' in sys.argv: pass
sys.exit(not ok or before != after)
