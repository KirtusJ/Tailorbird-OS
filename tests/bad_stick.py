#!/usr/bin/env python3
"""A stick whose folders say things that cannot be, and a disk from which another system starts. Nothing may stop, nothing may be lost that was not
meant, and the other system's part stays as it was, byte for byte. usage: bad_stick.py [SYSTEM], a list of files as system.txt, HUMBOLDT as in run.py"""
import os, re, shutil, struct, subprocess, sys, time
import run
from vm import VM, OUT, disk
def made(n, seed): return b''.join(struct.pack('<Q', (i + 1) * seed & (1 << 64) - 1) for i in range(n // 8 + 1))[:n]
def sh(*a): subprocess.run(a, check=True, capture_output=True)
B, S = OUT + 'bad.img', OUT + 'system.img'
# --- the stick
open(B, 'wb').truncate(16 << 20); sh('mkfs.vfat', '-F', '16', '-s', '4', '-n', 'BAD', B); open(OUT + 'k', 'wb').write(made(3000, 7))
for d in ('STALE', 'LOOP', 'EMPTY', 'NOWHERE'): sh('mmd', '-i', B, '::/' + d)
for f in ('KEEP.TXT', 'STALE/OLD.TXT', 'LOOP/IN.TXT', 'HUGE.BIN'): sh('mcopy', '-i', B, OUT + 'k', '::/' + f)
b = bytearray(open(B, 'rb').read()); res, fats, roots, long = struct.unpack_from('<H', b, 14)[0], b[16], struct.unpack_from('<H', b, 17)[0], struct.unpack_from('<H', b, 22)[0]; root = (res + fats * long) * 512; data = root + roots * 32
def entry(name):
    n = name.encode() if isinstance(name, str) else name
    for i in range(roots):
        if b[root + i * 32:root + i * 32 + 11] == n.ljust(11): return root + i * 32
at = lambda name: data + (struct.unpack_from('<H', b, entry(name) + 26)[0] - 2) * 2048
def dirent(name, how, first, size): return name.ljust(11) + bytes([how]) + bytes(14) + struct.pack('<HI', first, size)
first = lambda name: struct.unpack_from('<H', b, entry(name) + 26)[0]
# behind the end of STALE lie entries of files that are long gone
x = at('STALE') + 4 * 32; b[at('STALE') + 3 * 32] = 0
for i in range(6): b[x + i * 32:x + i * 32 + 32] = dirent(b'GHOST%d  TXT' % i, 32, first('KEEP    TXT'), 3000)
# LOOP lies in itself, NOWHERE begins nowhere, and HUGE is longer than any stick
b[at('LOOP') + 3 * 32:at('LOOP') + 4 * 32] = dirent(b'BACK', 16, first('LOOP'), 0); struct.pack_into('<H', b, entry('NOWHERE') + 26, 0); struct.pack_into('<I', b, entry('HUGE    BIN') + 28, 0xffffffff)
# a name in 31 pieces of letters that take three bytes each, and one with a / in it, in front of files in EMPTY
def pieces(short, text, n):
    c = 0
    for ch in short: c = ((c >> 1 | (c & 1) << 7) + ch) & 255
    u = text.encode('utf-16le'); o = b''
    for i in range(n, 0, -1): p = u[(i - 1) * 26:i * 26].ljust(26, b'\xff'); o += bytes([i | (i == n) << 6]) + p[:10] + bytes([15, 0, c]) + p[10:22] + b'\0\0' + p[22:]
    return o
o = pieces(b'LONG    TXT', '\u20ac' * 403, 31) + dirent(b'LONG    TXT', 32, 0, 0) + pieces(b'SLASH   TXT', 'a/../b\0', 1) + dirent(b'SLASH   TXT', 32, 0, 0)
x = at('EMPTY') + 64; b[x:x + len(o)] = o; open(B, 'wb').write(b)
# --- the disk of another system
open(S, 'wb').truncate(64 << 20); sh('sgdisk', '-n', '1:2048:+40M', '-t', '1:ef00', S); part = OUT + 'part'; open(part, 'wb').truncate(40 << 20); sh('mkfs.vfat', '-F', '32', '-s', '1', '-n', 'SYSTEM', part); sh('mmd', '-i', part, '::/EFI', '::/EFI/BOOT'); sh('mcopy', '-i', part, OUT + 'k', '::/EFI/BOOT/BOOTX64.EFI')
with open(S, 'r+b') as f: f.seek(1 << 20); f.write(open(part, 'rb').read())
was = open(S, 'rb').read(); boot = bytes(b[:512])
T = '''N /disks/BAD	6
N /disks/BAD/EMPTY	2
C /disks/BAD/HUGE.BIN	3000	7	0
N /disks/BAD/STALE	1
W /disks/BAD/STALE/new.txt	10	5	1
N /disks/BAD/STALE	2
C /disks/BAD/STALE/new.txt	10	5	1
R /disks/BAD/NOWHERE	/disks/BAD/STALE/there	0
D /disks/BAD/NOWHERE	1	1
C /disks/BAD/KEEP.TXT	3000	7	1
C /disks/BAD/STALE/OLD.TXT	3000	7	1
D /disks/BAD/LOOP	1	0
N /disks/BAD	5
C /disks/SYSTEM/EFI/BOOT/BOOTX64.EFI	3000	7	1
W /disks/SYSTEM/EFI/BOOT/BOOTX64.EFI	10	5	0
W /disks/SYSTEM/new.txt	10	5	0
F /disks/SYSTEM/folder	0
R /disks/SYSTEM/EFI	/disks/SYSTEM/OTHER	0
D /disks/SYSTEM/EFI	1	0
C /disks/SYSTEM/EFI/BOOT/BOOTX64.EFI	3000	7	1
'''
open(run.TMP + 'script', 'w').write(T); i = run.image('bad_stick', 'fattest', add=[f'file script {run.TMP}script'])
v = VM(disk(i), f'-drive format=raw,file={B},if=none,id=b1 -device virtio-blk-pci,drive=b1 -drive format=raw,file={S},if=none,id=b2 -device virtio-blk-pci,drive=b2', name='bad_stick'); over = v.until('end of test', 100); time.sleep(.5); log = v.log(); v.end(); bad = [l for l in log.replace('\r', '').split('\n') if re.match(r'line \d+ gave', l) or ' stopped: ' in l]
if not over: bad.append('it did not come to its end')
if open(S, 'rb').read() != was: bad.append('the disk of the other system is not what it was')
if open(B, 'rb').read(512) != boot: bad.append('the first sector of the stick was written over')
for l in bad: print('WRONG', l)
print(f'{len(T.splitlines())} orders, {len(bad)} wrong'); sys.exit(bool(bad))
