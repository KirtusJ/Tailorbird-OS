#!/usr/bin/env python3
"""Disks that come and go. Nothing may ever be written to one that was not meant, and what was meant has to be whole afterwards.

plugged.py FILE.iso [grow] [swap] [own] [boot]     without a word: all four

grow  started once, made larger, started again: the files are there and have the new room
swap  a stick is pulled out and another one with the same name takes its place, while files are written under that name
own   the stick with the system is pulled out while it runs, another one comes, then the right one again
boot  `boot FILE` in a computer that has a loader of its own inside. From a stick, and from a CD, where nothing may be written
The judges are mtools, fsck.vfat, sgdisk, and checksums taken from outside."""
import hashlib, os, re, subprocess, sys, time
from vm import VM, OUT, disk
iso = os.path.abspath(sys.argv[1]); which = sys.argv[2:] or ['grow', 'swap', 'own', 'boot']; D = OUT + 'plugged/'; os.makedirs(D, exist_ok=True); bad = []
def say(ok, w): print('good ' if ok else 'WRONG', w, flush=True); ok or bad.append(w); return ok
def sh(*a, **k): return subprocess.run(a, capture_output=True, text=True, **k)
def total(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
def fat(f, name, photos=0, mib=100):
    open(f, 'wb').truncate(mib << 20); sh('mkfs.vfat', '-F', '32', '-n', name, f); got = {}
    for i in range(photos): d = os.urandom(20000 + i * 1777); open(D + 'p', 'wb').write(d); sh('mcopy', '-i', f, D + 'p', f'::photo{i}.jpg'); got[f'photo{i}.jpg'] = d
    return got
def whole(f, got):
    r = sh('fsck.vfat', '-n', f); lost = 0
    for n, d in got.items(): x = subprocess.run(['mtype', '-i', f, '::' + n], capture_output=True).stdout; lost += x != d
    return r.returncode == 0 and lost == 0, f'fsck says {r.returncode}, {lost} of {len(got)} photos damaged' + ('' if r.returncode == 0 else ': ' + r.stdout[-300:].replace('\n', ' | '))
def start(img, how='virtio', more='', name='plugged', **k):
    v = VM(disk(img, how, keep=True), more=more, name=name, memory=1200, **k); say(v.until('ready after', 150), f'it starts from {how}'); time.sleep(3); v.open('term'); return v
def cmd(v, t, w=1.2): v.type(t + '\n'); time.sleep(w)
def off(v):
    cmd(v, 'off'); e = time.time() + 30
    while v.on() and time.time() < e: time.sleep(.2)
    v.end(); return v.log()
def stick(v, n, f): v.do(f'drive_add 0 if=none,id=s{n},file={f},format=raw,cache=writethrough'); v.do(f'device_add usb-storage,bus=x.0,drive=s{n},id=u{n}'); time.sleep(3)
def pull(v, n): v.do(f'device_del u{n}'); time.sleep(1.5)

if 'grow' in which:
    f = D + 'grow'; sh('cp', iso, f); v = start(f); cmd(v, 'write /notes/first.txt I was here before'); off(v)
    a = os.path.getsize(f)
    for size in (2 << 30, 6 << 30):
        os.truncate(f, size); v = start(f); cmd(v, 'cp /notes/first.txt /notes/again.txt'); cmd(v, f'write /notes/at{size >> 30}.txt more'); l = off(v)
        m = re.search(r'The part for files has (\d+) MiB now', l); say(m and int(m[1]) > (size >> 20) - 100, f'made larger, to {size >> 20} MiB: it has {m and m[1]} MiB for files')
        r = sh('sgdisk', '-v', f); say('No problems found' in r.stdout, 'sgdisk: the list of partitions is whole')
    v = start(f); cmd(v, 'cp /notes/first.txt /notes/x.txt'); cmd(v, 'space', .5); v.picture().save(D + 'grow.png'); l = off(v); say('part for files has' not in l and 'new shelf' not in l, 'after that it stays as it is')
    fat(D + 'out', 'OUT'); v = start(f, 'virtio', '-device qemu-xhci,id=x'); stick(v, 1, D + 'out'); cmd(v, 'cp /notes /disks/OUT/notes', 3); off(v)
    for n, t in (('first.txt', 'I was here before'), ('again.txt', 'I was here before'), ('at2.txt', 'more'), ('at6.txt', 'more'), ('x.txt', 'I was here before')):
        x = sh('mtype', '-i', D + 'out', '::notes/' + n).stdout.strip(); say(x == t, f'{n} is there, whole: {x!r}')
if 'swap' in which:
    f = D + 'sys'; sh('cp', iso, f); a, b = D + 'a', D + 'b'; fat(a, 'BACKUP'); got = fat(b, 'BACKUP', 60); v = start(f, 'virtio', '-device qemu-xhci,id=x')
    stick(v, 1, a); cmd(v, 'cp /system/pages /disks/BACKUP/pages', 4); sa = total(a); pull(v, 1); stick(v, 2, b)
    cmd(v, 'cp /system/lib /disks/BACKUP/lib', 8); cmd(v, 'cp /system/pages /disks/BACKUP/pages', 5); v.picture().save(D + 'swap.png'); pull(v, 2); off(v)
    ok, w = whole(b, got); say(ok, 'swapped, then written: the second stick is whole. ' + w); say(total(a) == sa, 'the first one, which was pulled out, is as it was')
    ok, w = whole(a, {}); say(ok, 'and whole. ' + w)
if 'own' in which:
    f, c = D + 'own', D + 'c'; sh('cp', iso, f); os.truncate(f, 1 << 30); got = fat(c, 'PHOTOS', 40, 300); sc = total(c)
    v = VM(f'-device qemu-xhci,id=x -drive if=none,id=s0,file={f},format=raw,cache=writethrough -device usb-storage,bus=x.0,drive=s0,id=u0,bootindex=0', more='', name='own', memory=1200)
    say(v.until('ready after', 200), 'it starts from a stick'); time.sleep(3); v.open('term'); cmd(v, 'write /notes/one.txt first'); v.do('device_del u0'); time.sleep(2)
    say('is gone' in v.log(), 'the stick was pulled out'); stick(v, 1, c); cmd(v, 'write /notes/two.txt second', 2); cmd(v, 'cp /system/lib /notes/lib', 3); v.picture().save(D + 'own_gone.png'); say('The disk with the files is gone' in v.log(), 'the system knows it')
    say(total(c) == sc, 'the other stick, which came instead, was not written to'); v.do(f'drive_add 0 if=none,id=s9,file={f},format=raw,cache=writethrough'); v.do('device_add usb-storage,bus=x.0,drive=s9,id=u9'); time.sleep(5)
    say('The disk with the files is back' in v.log(), 'the right one came back, and it was recognised'); cmd(v, 'write /notes/three.txt third', 2); cmd(v, 'cp /notes/one.txt /disks/PHOTOS/one.txt', 2); cmd(v, 'cp /notes/three.txt /disks/PHOTOS/three.txt', 2); v.picture().save(D + 'own_back.png'); off(v)
    x = [sh('mtype', '-i', c, '::' + n).stdout.strip() for n in ('one.txt', 'three.txt')]; say(x == ['first', 'third'], f'what was saved before and after is there: {x}'); ok, w = whole(c, got); say(ok, 'the photos too. ' + w)
if 'boot' in which:
    inside = D + 'inside'; open(inside, 'wb').truncate(200 << 20); sh('sgdisk', '-Z', '-o', '-n', '1:2048:+100M', '-t', '1:ef00', inside); sh('mkfs.vfat', '-F', '32', '-n', 'INSIDE', '--offset', '2048', inside, str(100 << 10)); at = inside + '@@1M'
    open(D + 'loader', 'wb').write(b'MZ' + b'the loader of the computer' * 1000); [sh('mmd', '-i', at, x) for x in ('::EFI', '::EFI/BOOT')]; sh('mcopy', '-i', at, D + 'loader', '::EFI/BOOT/BOOTX64.EFI'); s = total(inside)
    say(sh('mdir', '-i', at, '::EFI/BOOT').returncode == 0, 'the computer has a loader of its own'); extra = f'-drive if=none,id=in,file={inside},format=raw -device nvme,serial=in,drive=in'
    e = D + 'part'; subprocess.run(['dd', 'if=' + iso, 'of=' + e, 'bs=1M', 'skip=1', 'count=56'], capture_output=True); sh('mcopy', '-o', '-i', e, '::EFI/BOOT/BOOTX64.EFI', D + 'mine.efi'); mine = open(D + 'mine.efi', 'rb').read()
    new = D + 'new'; fat(new, 'NEW', mib=200); open(D + 'n.efi', 'wb').write(mine[:-1] + b'!'); sh('mcopy', '-i', new, D + 'n.efi', '::n.efi')
    f = D + 'sys2'; sh('cp', iso, f); v = start(f, 'usb', extra); stick(v, 1, new); cmd(v, 'boot /disks/NEW/n.efi', 12); v.picture().save(D + 'boot.png'); off(v)
    say(total(inside) == s, 'from a stick: the disk inside is as it was'); p = f + '@@1M'; x = subprocess.run(['mtype', '-i', p, '::EFI/BOOT/BOOTX64.EFI'], capture_output=True).stdout; y = subprocess.run(['mtype', '-i', p, '::EFI/BOOT/BEFORE.EFI'], capture_output=True).stdout
    say(x == mine[:-1] + b'!' and y == mine, 'the stick has the new system, and the one before beside it')
    v = VM(f'-drive if=none,id=cd,media=cdrom,file={iso},format=raw,readonly=on -device ahci,id=a0 -device ide-cd,bus=a0.0,drive=cd,bootindex=0 -device qemu-xhci,id=x {extra}', more='', name='cd', memory=1200)
    say(v.until('ready after', 200), 'it starts from a CD'); time.sleep(3); v.open('term'); stick(v, 1, new); cmd(v, 'boot /disks/NEW/n.efi', 6); v.picture().save(D + 'boot_cd.png'); off(v); say(total(inside) == s, 'from a CD: the disk inside is as it was')
print(f'{len(bad)} wrong'); sys.exit(bool(bad))
