#!/usr/bin/env python3
"""A sector that cannot be read must cost nothing but that sector.
On a stick: the folder with twelve files cannot be read, and somebody saves a new file into it. The twelve have to be there afterwards.
On the disk of the system: the log of the file system cannot be read once, at the start. What was saved last has to be there afterwards.

bad_reads.py HUMBOLDT KERNEL.canary      Needs dosfstools and mtools"""
import os, re, struct, subprocess, sys, time
os.chdir(os.path.dirname(os.path.abspath(__file__)) + '/..'); sys.path.insert(0, 'tests')
from vm import VM, OUT, disk
H, K = [os.path.abspath(x) for x in sys.argv[1:3]]; bad = []; os.makedirs(OUT, exist_ok=True)
def say(ok, w): print('good ' if ok else 'WRONG', w, flush=True); ok or bad.append(w)
def run(*a): return subprocess.run(a, check=True, capture_output=True, text=True).stdout
def fault(f, at, once): return f'driver=raw,file.driver=blkdebug,file.image.driver=file,file.image.filename={f},file.inject-error.0.event=none,file.inject-error.0.iotype=read,file.inject-error.0.sector={at},file.inject-error.0.errno=5,file.inject-error.0.once={once},file.inject-error.0.immediately=off'
def drive(what, n, boot=''): return f' -drive {what},if=none,id=d{n} -device virtio-blk-pci,drive=d{n}{boot},rerror=report,werror=report'
if open(K, 'rb').read() != open('kernel.canary', 'rb').read(): run('cp', K, 'kernel.canary')
# the stick
stick = OUT + 'stick.fat'
def script(name, lines):
    open(name, 'w').write('\n'.join(lines)); s = open('system.txt').read(); open('reads.list', 'w').write(re.sub('(?m)^program desk .*', 'program desk tests/programs/fattest.txt', s) + f'file script {name}\n')
    try: run(H, 'run', 'build.txt', 'reads.list', '--read', '.', '--allow', 'programs', '--allow', 'log', '--memory', '1800000000', '--steps', '1000000000000', '--output', OUT + name + '.img')
    finally: os.remove('reads.list'); os.remove(name)
    return OUT + name + '.img'
def play(image, more): v = VM(disk(image) + more, name='reads'); ok = v.until('end of test', 90); v.end(); return ok
names = lambda: set(run('mdir', '-b', '-i', stick, '::/doc').split())
open(stick, 'wb').truncate(300 << 20); run('mkfs.vfat', '-n', 'STICK', '-F', '32', '-s', '8', stick)
say(play(script('reads_1', [f'W /disks/STICK/doc/file{i}.txt\t{100 + i}\t{i + 1}\t1' for i in range(12)]), drive(f'format=raw,file={stick}', 1)), 'twelve files are written'); before = names(); say(len(before) == 12, f'{len(before)} are there')
b = open(stick, 'rb').read(512); reserved, fats = struct.unpack_from('<HB', b, 14); each = struct.unpack_from('<I', b, 36)[0]; cluster = int(re.search(r'<(\d+)', run('mshowfat', '-i', stick, '::/doc'))[1]); at = reserved + fats * each + (cluster - 2) * 8
play(script('reads_2', ['W /disks/STICK/doc/new.txt\t5\t3\t1']), drive(fault(stick, at, 'off'), 1)); lost = before - names(); say(not lost, f'a new file, and the folder cannot be read: {len(lost)} of 12 are lost')
# the disk of the system. Its files are in the last partition, and their log begins there with sector 16. The error is in its second record (programs/files.txt)
s = subprocess.run(['sh', 'tests/console.sh', H, K, OUT + 'reads.img'], capture_output=True, text=True)
if s.returncode: sys.exit(s.stdout + s.stderr)
own = OUT + 'reads.img'; f = open(own, 'rb'); f.seek(1024); t = f.read(16384); f.close(); first = max(struct.unpack_from('<Q', t, i * 128 + 32)[0] for i in range(128))
def console(what, lines):
    v = VM(drive(what, 0, ',bootindex=0').strip(), name='reads'); say(v.until('console ready', 90), 'it starts'); time.sleep(3); v.connect(); time.sleep(.5)
    for l in lines: v.line(l); time.sleep(1.5)
    r = v.told().replace('\r', ''); v.end(); return r
good = f'format=raw,file={own}'
console(good, ['write /notes/one first', 'write /notes/two second'])
r = console(good, ['read /notes/one']); say('\nfirst\n' in r, 'saved, and there after a new start')
console(fault(own, first + 2 * 8 + 9, 'on'), ['list /notes', 'write /notes/three third'])
r = console(good, ['read /notes/one', 'read /notes/two']); say('\nfirst\n' in r and '\nsecond\n' in r, 'the log could not be read once: both files are there after the next start')
print(f'{len(bad)} wrong'); sys.exit(bool(bad))
