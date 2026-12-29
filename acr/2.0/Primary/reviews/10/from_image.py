"""Compare equivalent host rebuild from an approved, previously verified ISO's projected /system tree.

Only use a trusted locally built image and known matching Humboldt. This is a
host simulation of the source projection and compilation, not a guest test.
"""
from pathlib import Path
import hashlib
import subprocess
import re
import sys
import struct
import tempfile

iso = Path(sys.argv[1]).read_bytes()
if hashlib.sha256(iso).hexdigest() != sys.argv[2]:
    raise ValueError("Unexpected image digest")
h = Path(sys.argv[3]).resolve()
if hashlib.sha256(h.read_bytes()).hexdigest() != '05aeed9d3b72d90c73aeddfd677cf3e65db0643dcdb33613cab6ffabb36ac270':
    raise ValueError("Unexpected build tool")
u32 = lambda off: struct.unpack_from('<I',iso,off)[0]
record = 16*2048 + 156
for key in (b'EFI',b'BOOT',b'BOOTX64.EFI;1'):
    start = u32(record+2)*2048
    end = start + u32(record+10)
    record = start
    while record<end and iso[record]>=34:
        n=iso[record+32]
        if iso[record+33:record+33+n] == key:
            break
        record+=iso[record]
    else:
        raise ValueError('Missing UEFI path')
a=u32(record+2)*2048
target=iso[a:a+u32(record+10)]
base=u32(a+428)
if target[base:base+8]!=b'TAIRBOS1':
    raise ValueError("bad parcel")
count, length = struct.unpack_from('<QQ',target,base+8)
parts={}
for i in range(count):
    raw,at,n=struct.unpack_from('<32sQQ',target,base+64+64*i)
    name=raw.rstrip(b'\0').decode()
    if name in parts or not re.fullmatch(r'[A-Za-z0-9_. -]+(/[A-Za-z0-9_. -]+)*',name) or any(s in ('.','..') for s in name.split('/')):
        raise ValueError(name)
    parts[name]=target[base+at:base+at+n]
folders = {name.rpartition('/')[0] for name in parts if '/' in name}
folders |= {name.split('/')[0] for name in folders}
aliases=sorted(folders&parts.keys())
print('Projection omits only bytecode aliases',aliases,flush=True)
with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent) as folder:
    d=Path(folder)
    for name,blob in parts.items():
        if name in aliases:continue
        p=d/name
        if not p.resolve().is_relative_to(d):raise ValueError(name)
        p.parent.mkdir(exist_ok=True,parents=True)
        p.write_bytes(blob)
    (d/'mode').write_bytes(b'efi')
    result=subprocess.run([h,'run','build.txt','system.txt','mode','--read','.','--allow','programs','--allow','log','--memory','500000000','--steps','1000000000000','--output','new.efi'],cwd=folder,capture_output=True,timeout=180)
    if result.returncode:
        print((result.stdout+result.stderr).decode(errors='replace')[-600:])
        raise SystemExit(result.returncode)
    new=(d/'new.efi').read_bytes()
    print('Expected loader',len(target),hashlib.sha256(target).hexdigest())
    print('Rebuilt loader',len(new),hashlib.sha256(new).hexdigest())
    if new!=target:
        raise ValueError('Rebuild differs')
    print('Byte-identical host rebuild of projected system with shipped raw hall and kernel.')
