"""Estimate the working space for the Guide's in-guest source-copy and rebuild.

Use the unmodified model-free ISO. Read the shipped installer, profile layout,
shelf constants and actual catalogue. No guest execution or disk writes.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct

def need(test, msg):
    if not test:
        raise ValueError(msg)

def probe(path):
    iso = path.read_bytes()
    def u32(offset):
        return struct.unpack_from('<I',iso,offset)[0]
    # Follow the ISO directory tree, not an assumed loader offset.
    entry = 16*2048 + 156
    for key in (b'EFI', b'BOOT', b'BOOTX64.EFI;1'):
        start = u32(entry + 2)*2048
        end = start + u32(entry + 10)
        need(0 < start < end <= len(iso), 'invalid ISO extent')
        entry = start
        while entry < end and iso[entry] >= 34:
            n = iso[entry + 32]
            if iso[entry+33:entry+33+n] == key:
                break
            entry += iso[entry]
        else:
            raise ValueError('missing ISO path')
    offset = u32(entry+2)*2048
    size = u32(entry+10)
    need(0 < offset < offset + size <= len(iso) and iso[offset:offset+2] == b'MZ', 'invalid EFI')
    base = offset + u32(offset+428)
    need(iso[base:base+8] == b'TAIRBOS1','bad catalogue')
    count, length = struct.unpack_from('<QQ',iso,base+8)
    need(0 < count <= 400 and base+length <= offset+size,'bad catalogue extent')
    entries = {}
    for i in range(count):
        raw, at, n, _, _ = struct.unpack_from('<32sQQQQ',iso,base+64+64*i)
        name = raw.rstrip(b'\0').decode()
        need(name and name not in entries and at+n <= length,'invalid component')
        entries[name] = (base+at,n)
    def source(name):
        begin,n=entries[name]
        return iso[begin:begin+n].decode('utf8')
    def value(file, key):
        m = re.search(r'^const '+key+r' = (\d+)\s*(?:#.*)?$',source(file), re.M)
        if not m:
            raise ValueError('missing '+key)
        return int(m[1])
    installer='lib/installer.txt'
    files='programs/files.txt'
    beginning=value(installer,'ESP_FIRST') + value(installer, 'ESP_LENGTH')
    profiles=value('lib/profiles.txt','PROFILE_COUNT')
    sectors=value('lib/privateblocks.txt','PB_SECTORS')
    block=value(files,'BLOCK')
    table=value(files,'TABLES')
    maxroom=value(files,'MOSTROOM')
    need('DATA_FIRST = ESP_FIRST + ESP_LENGTH' in source(installer) and
         'data_limit(sectors) { return (sectors - 34) / 2048 * 2048 }' in source(installer),
         'review installed geometry')
    need('(s[S_BLOCKS] * 8 - 8) / (PROFILE_COUNT * PB_SECTORS)' in source(files)
         and 'smaller_(s[S_BLOCKS] / 16, MOSTROOM)' in source(files)
         and 'TABLES + 2 * s[S_ROOM]' in source(files),'review accounting')
    def rounded(n):
        return ((n+block-1)//block)*block
    # The proposed /system directory projection gives folders priority over
    # same-named runnable parts. Their code is compiled again during build.
    aliases = sorted(k for k in entries if any(v.startswith(k+'/') for v in entries))
    name_space = sum(len(k.encode('utf-8'))+1 for k in entries)
    source_space = sum(rounded(n) for k,(pos,n) in entries.items() if k not in aliases)
    new_space = sum(rounded(n) for k,(pos,n) in entries.items() if k.startswith('new/'))
    required = source_space + rounded(size)
    def available(blocks):
        return (blocks-table-2*min(blocks//16,maxroom))*block-new_space
    def provision(mib):
        data_sectors = (mib*2048-34)//2048*2048-beginning
        blocks = (data_sectors//8*8-8)//(profiles*sectors)
        return available(blocks)
    def estimate(v):
        return dict(upper_bound_free=v,spare_after_equivalent_efi=v-rounded(size),
                    spare_after_system_copy_plus_equivalent_efi=v-required)
    minimum = value(installer,'INSTALL_MIN')//2048
    p = struct.unpack_from('<Q',iso,512+72)[0]*512+128
    need(iso[p:p+16]==b'TAILORBIRD FILES','wrong live data partition')
    a,b=struct.unpack_from('<QQ',iso,p+32)
    return dict(iso_sha256=hashlib.sha256(iso).hexdigest(),
        efi_bytes=size, system_parts=count, projected_folder_aliases=aliases,
        projected_copy_rounded=source_space, catalogue_name_bytes=name_space,
        catalogue_name_remaining_before_8186=8185-name_space,
        first_files_rounded=new_space, profile_count=profiles,
        copy_and_equivalent_efi_bytes=required,
        live=estimate(available((b-a+1)//8)),
        installed_mib={str(m): estimate(provision(m)) for m in sorted({minimum,192,256,1024})},
        estimates_only=True)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('image',type=Path)
    args=p.parse_args()
    print(json.dumps(probe(args.image),indent=2))
