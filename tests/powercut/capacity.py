#!/usr/bin/env python3
"""Check the live ISO's boot paths and space for a same-size Terminal update."""
import argparse
import mmap
from pathlib import Path
import struct
from uuid import UUID

from guest import require

ESP_TYPE = UUID('c12a7328-f81f-11d2-ba4b-00a0c93ec93b').bytes_le
S = 512
CD = 2048


def u32(image, pos):
    return struct.unpack_from('<I', image, pos)[0]


def iso_extent(image, entry):
    sector, size = u32(image, entry + 2), u32(image, entry + 10)
    require(sector == struct.unpack_from('>I', image, entry + 6)[0] and
            size == struct.unpack_from('>I', image, entry + 14)[0], 'ISO byte orders differ')
    start = sector * CD
    require(start and size and start + size <= len(image), 'Invalid ISO extent')
    return start, size


def cd_loader(image):
    pvd = 16 * CD
    require(image[pvd:pvd + 7] == b'\x01CD001\x01', 'Missing ISO 9660 primary descriptor')
    record = pvd + 156
    for name in (b'EFI', b'BOOT', b'BOOTX64.EFI;1'):
        pos, size = iso_extent(image, record)
        end = pos + size
        while pos < end and image[pos]:
            length = image[pos]
            require(length >= 34 and pos + length <= end and 33 + image[pos + 32] <= length,
                    'Short directory entry')
            if image[pos + 33:pos + 33 + image[pos + 32]] == name:
                record = pos
                break
            pos += length
        else:
            raise RuntimeError(f'Missing {name!r} from CD')
    return iso_extent(image, record)


def esp(image):
    require(image[S:S + 8] == b'EFI PART', 'Missing GPT')
    lba, count, size = struct.unpack_from('<QII', image, S + 72)
    require(size == 128 and 0 < count <= 128, 'Unexpected partition array')
    offsets = (lba * S + n * size for n in range(count))
    entry, = [i for i in offsets if image[i:i + 16] == ESP_TYPE]
    first, last = struct.unpack_from('<QQ', image, entry + 32)
    require(34 <= first < last and (last + 1) * S <= len(image), 'Invalid ESP bounds')
    boot = 17 * CD
    require(image[boot:boot + 30] == b'\0CD001\x01EL TORITO SPECIFICATION',
            'Missing El Torito boot record')
    catalog = CD * u32(image, boot + 71)
    require(image[catalog:catalog + 2] == b'\x01\xef' and
            image[catalog + 30:catalog + 33] == b'\x55\xaa\x88' and
            sum(struct.unpack_from('<16H', image, catalog)) % 65536 == 0 and
            CD * u32(image, catalog + 40) == first * S, 'Boot catalog does not identify ESP')
    return first * S, last - first + 1


def inspect(image):
    start, sectors = esp(image)
    sector_size, per_cluster, reserved, copies = struct.unpack_from('<HBHB', image, start + 11)
    require((sector_size, per_cluster, copies) == (S, 1, 2) and
            u32(image, start + 32) == sectors and u32(image, start + 28) * S == start,
            'Unexpected FAT32 geometry')
    fat_size = u32(image, start + 36)
    count = sectors - reserved - 2 * fat_size
    require(65525 <= count and count + 2 <= fat_size * S // 4, 'FAT cannot map its data area')
    data = start + (reserved + 2 * fat_size) * S
    f = start + reserved * S
    require(image[f:f + fat_size * S] == image[f + fat_size * S:data], 'FAT copies differ')
    table = struct.unpack_from(f'<{count + 2}I', image, f)
    current = u32(image, start + 44)
    for name in (b'EFI        ', b'BOOT       ', b'BOOTX64 EFI'):
        require(2 <= current < len(table) and table[current] >= 0x0ffffff8,
                'Expected single-cluster boot directories')
        directory = data + (current - 2) * S
        entries = range(directory, directory + S, 32)
        row, = [i for i in entries if image[i:i + 11] == name]
        current = (struct.unpack_from('<H', image, row + 20)[0] << 16 |
                   struct.unpack_from('<H', image, row + 26)[0])
    size = u32(image, row + 28)
    loader = data + (current - 2) * S
    require((loader, size) == cd_loader(image) and image[loader:loader + 2] == b'MZ',
            'FAT and ISO do not point to the same EFI file')
    used = (size + S - 1) // S
    last = current + used - 1
    require(2 <= current <= last < len(table) and table[last] >= 0x0ffffff8 and
            all(table[i] == i + 1 for i in range(current, last)), 'Incomplete EFI chain')
    free = table[2:].count(0)
    # Terminal's boot_fits also reserves a cluster for a possible directory
    # extension when BEFORE.EFI does not yet exist on the fresh image.
    needed = used * 2 + 1
    print(f'ESP {sectors * S // (1 << 20)} MiB, EFI {size} bytes at {loader}, '
          f'{free} free clusters, need {needed} for backup, staging and directory reserve')
    require(free >= needed, f'Insufficient space for maintenance by {(needed - free) * S} bytes')
    print('PASS same-size update budget and shared EFI location')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path)
    path = parser.parse_args().image
    require(path.is_file(), 'Supply a regular live ISO')
    with path.open('rb') as source, mmap.mmap(source.fileno(), 0, access=mmap.ACCESS_READ) as image:
        inspect(image)
