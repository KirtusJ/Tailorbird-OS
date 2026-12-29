#!/usr/bin/env python3
"""Make a populated live disk larger, boot twice, and check both GPTs from the host."""
import argparse
from pathlib import Path
import shutil
import struct
import tempfile
import zlib

from guest import boot, prepare, require
from run import digest, SECTOR


def table(f, sector, peer, start):
    f.seek(sector * SECTOR)
    header = bytearray(f.read(SECTOR))
    require(header[:8] == b'EFI PART', f'Missing GPT at sector {sector}')
    length, crc = struct.unpack_from('<II', header, 12)
    require(92 <= length <= SECTOR, 'Wrong GPT header size')
    struct.pack_into('<I', header, 16, 0)
    require(zlib.crc32(header[:length]) == crc, f'Bad GPT checksum at sector {sector}')
    require(struct.unpack_from('<QQ', header, 24) == (sector, peer), 'Incorrect GPT locations')
    require(struct.unpack_from('<QQ', header, 40) == (34, max(peer, sector) - 33),
            'Unexpected range of usable sectors')
    where, count, size, crc = struct.unpack_from('<QIII', header, 72)
    require((where, count, size) == (start, 128, 128), 'Unexpected partition array')
    f.seek(where * SECTOR)
    entries = f.read(count * size)
    require(len(entries) == count * size and zlib.crc32(entries) == crc,
            'Partition array checksum failed')
    return header[56:72], entries


def layout(disk):
    sectors = disk.stat().st_size // SECTOR
    with disk.open('rb') as f:
        mbr = f.read(SECTOR)
        require(mbr[510:512] == b'\x55\xaa' and mbr[450] == 0xee and
                struct.unpack_from('<II', mbr, 454) == (1, min(sectors - 1, 0xffffffff)),
                'Protective MBR does not cover this disk')
        guid, entries = table(f, 1, sectors - 1, 2)
        require((guid, entries) == table(f, sectors - 1, 1, sectors - 33),
                'Primary and backup differ')
    index, = [i for i in range(0, len(entries), 128) if entries[i:i + 16] == b'TAILORBIRD FILES']
    first, last = struct.unpack_from('<QQ', entries, index + 32)
    return guid, entries, index, first, last


def exercise(image, disk):
    shutil.copyfile(image, disk)
    guid, entries, index, first, last = layout(disk)
    prepare(disk, 'virtio')
    with boot(disk) as g:
        g.save('original', 'before-resizing')
    with disk.open('r+b') as f:
        f.truncate(disk.stat().st_size + (64 << 20))
    end = (disk.stat().st_size // SECTOR - 34) // 2048 * 2048 - 1
    require(end > last, 'Not a growth fixture')
    expected = bytearray(entries)
    struct.pack_into('<Q', expected, index + 40, end)
    for attempt in (1, 2):
        with boot(disk) as g:
            require(g.read('original') == 'before-resizing', 'Lost the original note')
            if attempt == 1:
                g.save('later', 'after-resizing')
            require(g.read('later') == 'after-resizing', 'Lost the new note')
        require(layout(disk) == (guid, expected, index, first, end),
                'Unexpected partition or identity change')
        print('PASS boot', attempt, 'protective MBR, both GPTs and both notes, partition blocks',
              (last - first + 1) // 8, 'to', (end - first + 1) // 8, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path)
    image = parser.parse_args().image
    require(image.is_file(), 'Supply a regular ISO file')
    before = digest(image)
    print('Source SHA-256', before, flush=True)
    with tempfile.TemporaryDirectory(prefix='tb-grow-') as tmp:
        exercise(image, Path(tmp) / 'grow.img')
    require(before == digest(image), 'Source image changed')
