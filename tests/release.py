#!/usr/bin/env python3
"""A release, as people will use it: written to a stick as it is, unpacked onto one, in a drive for CDs. Programs that others wrote say whether it is
a sound disk and a sound CD: sgdisk, fsck.vfat, xorriso, pycdlib. Then it is started each way, and has to keep a file or say that it cannot.

release.py FILE.iso [MEMORY in MiB] [WORDS]"""
import hashlib, os, re, shutil, struct, subprocess, sys, time
from vm import VM, OUT, disk, USER
iso = os.path.abspath(sys.argv[1]); memory = int(sys.argv[2]) if len(sys.argv) > 2 else 1024; only = sys.argv[3:]; bad = []
def say(ok, w): print('good ' if ok else 'WRONG', w, flush=True); ok or bad.append(w)
def run(*a): r = subprocess.run(a, capture_output=True, text=True); return r.returncode, r.stdout + r.stderr
def part(i, f=iso):
    with open(f, 'rb') as o: o.seek(1024 + i * 128); e = o.read(128); return struct.unpack_from('<QQ', e, 32)
D = OUT + 'release'; shutil.rmtree(D, ignore_errors=True); os.makedirs(D)
def found(f, w, at):
    'looks in the first 512 MiB from there, in pieces'
    with open(f, 'rb') as o:
        o.seek(at)
        for _ in range(512):
            if w in o.read(1 << 20): return True
    return False
def forms():
    c, o = run('sgdisk', '-v', iso); say('No problems found' in o, 'sgdisk: the list of partitions'); a, b = part(0)
    f = D + '/efi.img'; subprocess.run(['dd', f'if={iso}', f'of={f}', 'bs=1M', f'skip={a // 2048}', f'count={(b - a + 1) // 2048}'], stderr=subprocess.DEVNULL, check=True)
    c, o = run('fsck.vfat', '-n', f); say(c == 0, 'fsck.vfat: the part for UEFI'); run('mcopy', '-n', '-i', f, '::/EFI/BOOT/BOOTX64.EFI', D + '/one'); c, o = run('xorriso', '-osirrox', 'on', '-indev', iso, '-extract', '/', D + '/tree'); one = open(D + '/one', 'rb').read()
    t = {os.path.relpath(os.path.join(p, x), D + '/tree').upper(): os.path.join(p, x) for p, _, l in os.walk(D + '/tree') for x in l}; say(c == 0 and one and open(t.get('EFI/BOOT/BOOTX64.EFI', '/dev/null'), 'rb').read() == one, f'xorriso unpacks {sorted(t)}, and the file for UEFI is the same as in the partition')
    c, o = run('xorriso', '-indev', iso, '-report_el_torito', 'plain'); say('UEFI' in o and '512' in o, 'xorriso: it starts computers with UEFI ' + ' '.join(re.findall(r'boot img.*', o)[-2:]))
    import pycdlib; p = pycdlib.PyCdlib(); p.open(iso); say(p.eltorito_boot_catalog is not None, 'pycdlib opens it'); p.close(); say(os.path.getsize(iso) % 2048 == 0 and max([os.path.getsize(x) for x in t.values()]) < 1 << 32, 'no file has 4 GiB')
def begin(what, d, keep=None, **k):
    'starts it, writes a file, starts it again, and looks for the file. keep: whether it should be there'
    for turn in (0, 1):
        v = VM(d, name='release', memory=memory, **k)
        if not v.until('ready after', 240): say(False, f'{what}: no desk'); print(v.log()[-600:]); v.end(); return v.log()
        l = v.log(); ms = re.search(r'ready after (\d+)', l)[1]
        if turn == 0: first = l
        v.open('term')
        if turn == 0:
            v.type('write /notes/kept.txt it is still here\n')
        else:
            # Only a successful cold read can produce this second file.
            v.type('cat /notes/kept.txt\n')
            v.type('cp /notes/kept.txt /notes/after-reboot.txt\n')
        time.sleep(2)
        v.type('ls /notes\n')
        time.sleep(1)
        v.picture().save(f'{D}/{what.replace(" ", "-")}-{turn}.png')
        if keep is None or turn: break
        v.type('off\n'); e = time.time() + 20
        while v.on() and time.time() < e: time.sleep(.1)
        v.end()
    s = [x for x in v.log().splitlines() if ('stopped:' in x and 'stopped: 43' not in x) or 'gate is shut' in x]; v.end(); say(not s, f'{what}: ready after {ms} ms {s or ""}'); return first
def sticks():
    f = D + '/stick'; subprocess.run(['cp', '--sparse=always', iso, f], check=True); size = os.path.getsize(iso); os.truncate(f, size + (4 << 30))
    l = begin('written to a larger stick', disk(f, 'usb', keep=True), True); m = re.search(r'The part for files has (\d+) MiB now', l); say(bool(m) and int(m[1]) > 3500 and 'A new shelf' in l, f'the part for files grows: {m and m[1]} MiB'); c, o = run('sgdisk', '-v', f); say('No problems found' in o, 'sgdisk: the list on the stick afterwards')
    n = 2 if part(2)[0] else 1; a, b = part(n, f); say(b - a > 4 << 20, f'it has {(b - a) >> 11} MiB now'); r = found(f, b'it is still here', a * 512); say(r, 'the file is on the stick')
    say(found(f, b'/notes/after-reboot.txt', a * 512), 'the cold-booted guest could read and copy the saved note')
    with open(f, 'rb') as o, open(iso, 'rb') as p: o.seek(1 << 20); p.seek(1 << 20); say(o.read((part(0)[1] - 2047) * 512) == p.read((part(0)[1] - 2047) * 512), 'nothing else on the stick was changed')
def exact(): begin('written to a disk of the same size', disk(iso, 'nvme'))
def drive(): l = begin('in a drive for CDs', f'-drive file={iso},media=cdrom,readonly=on,if=none,id=c0 -device ahci,id=a0 -device ide-cd,bus=a0.0,drive=c0,bootindex=0'); say('stay in memory only' in l, 'it says that files stay in memory')
def unpacked():
    f = D + '/unpacked'; n = sum(os.path.getsize(os.path.join(p, x)) for p, _, l in os.walk(D + '/tree') for x in l) + (300 << 20); subprocess.run(['truncate', '-s', str(n), f], check=True); run('mkfs.vfat', '-F', '32', '-n', 'TAILORBIRD', f); c, o = run('sh', '-c', f'mcopy -s -i {f} {D}/tree/* ::/'); say(c == 0, 'unpacked onto a stick with FAT32'); l = begin('unpacked onto a stick', disk(f, 'usb', keep=True)); say('stay in memory only' in l, 'it says that files stay in memory')
for t in (forms, exact, sticks, drive, unpacked):
    if not only or t.__name__ in only or t is forms: t()
print(f'{len(bad)} wrong'); sys.exit(bool(bad))
