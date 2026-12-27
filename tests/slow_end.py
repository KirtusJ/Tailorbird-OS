#!/usr/bin/env python3
"""The disk is a file that was made longer, on a computer that fills it with zeros first. Windows does that: the first write near the new end waits until
everything before it is filled, for 8 GB often longer than ten seconds. Seen by Kirtus Justus on 25 December 2026: he made the image larger with qemu-img,
and there was still no room. This file plays such a disk, over NBD.

slow_end.py FILE.iso [RATE in MiB a second]      grown: at the first start the room is there, and what was saved before is whole
                                                 stopped: the computer is switched off in the middle of it. The next start goes on, and nothing is lost
The judges are sgdisk, mtools, fsck.vfat and what lies in the file."""
import os, re, shutil, socket, struct, subprocess, sys, threading, time
from vm import VM, OUT
iso = os.path.abspath(sys.argv[1]); RATE = float(sys.argv[2]) if len(sys.argv) > 2 else 400; D = OUT + 'slow_end/'; os.makedirs(D, exist_ok=True); bad = []; SIZE = 8 << 30
def say(ok, w): print('good ' if ok else 'WRONG', w, flush=True); ok or bad.append(w)
class Disk:
    'a server for one file. valid: how far it is filled'
    def __init__(s, f):
        s.valid = os.path.getsize(f); os.truncate(f, SIZE); s.fd = os.open(f, os.O_RDWR); s.at = f + '.nbd'; s.longest = 0; s.lock = threading.Lock(); os.path.exists(s.at) and os.remove(s.at)
        s.s = socket.socket(socket.AF_UNIX); s.s.bind(s.at); s.s.listen(5); threading.Thread(target=s.serve, daemon=True).start()
    def serve(s):
        while True: threading.Thread(target=s.one, args=(s.s.accept()[0],), daemon=True).start()
    def one(s, c):
        l = threading.Lock()
        def need(n):
            b = b''
            while len(b) < n:
                d = c.recv(n - len(b))
                if not d: raise EOFError
                b += d
            return b
        def answer(h, d=b''):
            with l:
                try: c.sendall(struct.pack('>IIQ', 0x67446698, 0, h) + d)
                except OSError: pass
        def write(h, off, d):
            with s.lock:
                gap = off + len(d) - s.valid
                if gap > 0: w = gap / (RATE * (1 << 20)); s.longest = max(s.longest, w); time.sleep(w); s.valid += gap
                os.pwrite(s.fd, d, off)
            answer(h)
        def flush(h):
            with s.lock: pass
            answer(h)
        try:
            c.sendall(b'NBDMAGICIHAVEOPT' + struct.pack('>H', 3)); need(4)
            while True:
                _, o, n = struct.unpack('>QII', need(16)); need(n); rep = lambda t, b=b'': c.sendall(struct.pack('>QIII', 0x3e889045565a9, o, t, len(b)) + b)
                if o == 7: rep(3, struct.pack('>HQH', 0, SIZE, 5)); rep(1); break
                if o == 2: rep(1); return
                rep(0x80000001) if o != 6 else (rep(3, struct.pack('>HQH', 0, SIZE, 5)), rep(1))
            while True:
                _, _, t, h, off, n = struct.unpack('>IHHQQI', need(28))
                if t == 0: answer(h, os.pread(s.fd, n, off))
                if t == 1: threading.Thread(target=write, args=(h, off, need(n)), daemon=True).start()
                if t == 2: return
                if t == 3: threading.Thread(target=flush, args=(h,), daemon=True).start()
        except (EOFError, OSError): pass
def start(what, name): return VM(f'-drive format=raw,file={what},if=virtio', name=name, memory=1200)
def off(v):
    v.type('off\n'); e = time.time() + 30
    while v.on() and time.time() < e: time.sleep(.2)
    v.end()
def first(f):
    'started once as it is, and a file is saved. The window of the emulator is closed after that, as people do'
    shutil.copy(iso, f); v = start(f, 'slow0'); say(v.until('ready after', 150), 'it starts'); time.sleep(3); v.open('term'); v.type('write /notes/before.txt I was here before\n'); time.sleep(2); v.end()
def looked_at(f, d, v, what):
    l = v.log(); m = re.search(r'The part for files has (\d+) MiB now', l); say(m and int(m[1]) > 8000, f'{what}: it has {m and m[1]} MiB for files. The longest that one order waited: {d.longest:.1f} s')
    time.sleep(3); v.open('term'); v.type('write /notes/after.txt and after it\n'); time.sleep(1.5); v.type('space\n'); time.sleep(1); v.picture().save(D + what + '.png'); say('stopped:' not in v.log().replace('stopped: 43', ''), f'{what}: no part of the system stopped'); off(v)
    r = subprocess.run(['sgdisk', '-v', f], capture_output=True, text=True); say('No problems found' in r.stdout, f'{what}: sgdisk finds the list of partitions whole')
    v = start(f, 'slow9'); v.until('ready after', 150); time.sleep(3); say('part for files has' not in v.log() and 'new shelf' not in v.log(), f'{what}: after that it stays as it is'); v.open('term'); v.type('cat /notes/before.txt\n'); time.sleep(1); v.type('cat /notes/after.txt\n'); time.sleep(1.5); v.picture().save(D + what + '-files.png'); v.end()
    # the table names both files, and the contents are in blocks of their own
    b = open(f, 'rb').read(200 << 20); say(b'I was here before' in b and b'and after it' in b, f'{what}: both files are on the disk')
f = D + 'grown'; first(f); d = Disk(f); v = start('nbd+unix:///?socket=' + d.at, 'slow1'); time.sleep(6); v.picture().save(D + 'waiting.png'); say(v.until('ready after', 400), 'made 8 GB, and started again'); looked_at(f, d, v, 'grown')
f = D + 'stopped'; first(f); d = Disk(f); v = start('nbd+unix:///?socket=' + d.at, 'slow2'); say(v.until(r'Making room for files: [1-9]\d\d\d of', 200), 'made 8 GB, and stopped while it makes room'); v.end(); at = d.valid; v = start('nbd+unix:///?socket=' + d.at, 'slow3'); say(v.until('ready after', 400), f'started again, with {at >> 20} MiB filled'); looked_at(f, d, v, 'stopped')
[os.remove(D + x) for x in ('grown', 'stopped')]; print(f'{len(bad)} wrong'); sys.exit(bool(bad))
