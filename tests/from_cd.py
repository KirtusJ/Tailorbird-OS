#!/usr/bin/env python3
"""Started from a CD in a computer that has a used Tailorbird on its disk: the files there belong to that one. Not one byte of it may change. from_cd.py FILE.iso [OLD.iso]"""
import hashlib, os, shutil, sys, time
from vm import *
iso = os.path.abspath(sys.argv[1]); old = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else iso; d = OUT + 'from_cd'; os.makedirs(d, exist_ok=True); f = d + '/disk'; shutil.copy(old, f); os.truncate(f, 200 << 20); bad = []
def say(ok, t): bad.extend([] if ok else [t]); print(('good  ' if ok else 'WRONG ') + t, flush=True)
def run(more, name, t):
    v = VM(more, more='-nic none', name=name, memory=900); ok = v.until('ready after', 150); time.sleep(2); v.open('term'); v.type(t); time.sleep(1.5); v.type('off\n'); end = time.time() + 20
    while v.on() and time.time() < end: time.sleep(.2)
    l = v.log(); v.end(); return ok, l
own = f'-drive if=none,id=d0,file={f},format=raw -device nvme,serial=a,drive=d0'
run(own + ',bootindex=0', 'cd_before', 'write /notes/old.txt this was here before\n'); was = hashlib.sha256(open(f, 'rb').read()).digest(); say(b'this was here before' in open(f, 'rb').read(), 'the disk is in use')
ok, l = run(own + f' -drive file={iso},media=cdrom,readonly=on,if=none,id=c0 -device ahci,id=a0 -device ide-cd,bus=a0.0,drive=c0,bootindex=0', 'cd_after', 'write /notes/new.txt this came from the CD\n')
say(ok, 'it starts from the CD'); say('stay in memory only' in l, 'and says that files stay in memory'); say(hashlib.sha256(open(f, 'rb').read()).digest() == was, 'the disk is as it was, to the last byte'); print(len(bad), 'wrong'); sys.exit(bool(bad))
