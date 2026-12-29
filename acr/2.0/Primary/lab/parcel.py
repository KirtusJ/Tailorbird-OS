"""Cross-check the built model-free Tailorbird disk and the exact input manifest."""
import hashlib
import mmap
import struct
import zlib


def require(ok, message):
    if not ok:
        raise ValueError(message)


def gpt(data, here, other, table):
    at = here * 512
    header = bytearray(data[at:at + 92])
    sig, version, size, checksum = struct.unpack_from('<8sIII', header)
    require((sig, version, size) == (b'EFI PART', 65536, 92), 'GPT signature')
    header[16:20] = bytes(4)
    require(checksum == zlib.crc32(header), 'GPT header CRC')
    require(struct.unpack_from('<QQQQ', header, 24) == (here, other, 34, max(here, other) - 33), 'GPT bounds')
    start, count, width, check = struct.unpack_from('<QIII', header, 72)
    require((start, count, width) == (table, 128, 128), 'GPT table placement')
    entries = data[table * 512:table * 512 + count * width]
    require(check == zlib.crc32(entries), 'GPT table CRC')
    return entries


def verify(image, work, manifest):
    with image.open('rb') as stream, mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) as data:
        return inspect(data, work, manifest)


def inspect(data, work, manifest):
    require(len(data) % 2048 == 0 and data[510:512] == b'\x55\xaa', 'missing disk signature')
    require(data[16 * 2048:16 * 2048 + 6] == b'\x01CD001', 'missing ISO descriptor')
    last = len(data) // 512 - 1
    entries = gpt(data, 1, last, 2)
    require(entries == gpt(data, last, 1, last - 32), 'GPT mirrors disagree')
    require(entries[:16] == bytes.fromhex('28732ac11ff8d211ba4b00a0c93ec93b'), 'EFI partition missing')
    require(entries[128:144] == b'TAILORBIRD FILES' and not any(entries[256:]), 'expected only EFI and files')
    start, end = struct.unpack_from('<QQ', entries, 32)
    left, right = struct.unpack_from('<QQ', entries, 160)
    require(34 <= start < end < left < right <= last - 33, 'partition bounds')
    # build.txt shares the same BOOTX64.EFI between the ISO view and EFI disk.
    sector = start * 512
    bps, spc, reserved, copies = struct.unpack_from('<HBHB', data, sector + 11)
    sectors, per_fat = struct.unpack_from('<II', data, sector + 32)
    root, = struct.unpack_from('<I', data, sector + 44)
    require((bps, spc, copies, root) == (512, 1, 2, 2) and sectors == end - start + 1,
            'unexpected boot FAT geometry')
    first = start + reserved + copies * per_fat
    cluster = root
    for name in (b'EFI        ',b'BOOT       ',b'BOOTX64 EFI'):
        pos = (first + cluster - 2) * bps
        require(start * bps <= pos and pos + bps <= (end + 1) * bps, 'boot directory exceeds partition')
        matches = [i for i in range(pos,pos + bps,32) if data[i:i+11] == name]
        require(len(matches) == 1, 'boot path component missing or duplicate')
        cluster, = struct.unpack_from('<H',data,matches[0]+26)
        require(cluster >= 2, 'invalid boot cluster')
    efi = (first + cluster - 2) * bps
    require(efi % 2048 == 0, 'EFI is not ISO aligned')
    require(data[efi:efi + 2] == b'MZ' and data[efi + 64:efi + 68] == b'PE\0\0', 'EFI header')
    require(data[efi + 408:efi + 414] == b'.rdata', 'EFI parcel section')
    size, offset = struct.unpack_from('<II', data, efi + 424)
    base = efi + offset
    require(start * 512 <= efi < base < base + size <= (end + 1) * 512, 'parcel crosses EFI partition')
    require(data[base:base + 8] == b'TAIRBOS1', 'missing parcel')
    count, length = struct.unpack_from('<QQ', data, base + 8)
    lines = [x.split(' ', 2) for x in (work / manifest).read_text(encoding='utf8').splitlines()
             if x and not x.startswith('#')]
    if any(row[:2] == ['program', 'installer'] for row in lines):
        lines.append(['generated', 'install.stub', ''])
    require(count == len(lines) <= 400 and 25664 <= length <= size - 12, 'parcel dimensions')
    names = set()
    counts = {}
    at = 25664
    for index, (kind, name, path) in enumerate(lines):
        record = base + 64 + index * 64
        label = data[record:record + 32].split(b'\0')[0].decode()
        require(label == name and name not in names, 'part label ' + name)
        names.add(name)
        counts[kind] = counts.get(kind, 0) + 1
        if kind == 'hall':
            at = (at + 4095) & -4096
        pos, n, code, m = struct.unpack_from('<QQQQ', data, record + 32)
        require(pos == at and code == ((pos + n + 15) & -16) and code + m <= length, 'part bounds ' + name)
        at = (code + m + 15) & -16
        if kind == 'generated':
            prefix = offset + 25664
            require(n == prefix + 4 and not m, 'installer stub layout')
            require(data[base + pos:base + pos + prefix] == data[efi:efi + prefix], 'installer PE prefix')
            checksum_at = base + pos + prefix
            stored, = struct.unpack_from('<I', data, checksum_at)
            actual = zlib.crc32(data[efi:checksum_at])
            actual = zlib.crc32(bytes(4), actual)
            actual = zlib.crc32(data[checksum_at + 4:base + size], actual)
            require(stored == actual, 'installer reconstructed image CRC')
        if kind in ('file', 'tool'):
            source = (work / path).resolve()
            require(source.is_relative_to(work.resolve()), 'asset outside source tree')
            require(data[base + pos:base + pos + n] == source.read_bytes(), 'asset mismatch ' + path)
        if kind in ('program', 'tool'):
            require(n and m, 'program missing data or machine code ' + name)
        if kind == 'hall':
            require(n and not m, 'bad hall layout')
            hall = hashlib.sha256(data[base + pos:base + pos + n]).hexdigest()
    require(at == length and counts.get('hall') == 1 and 'kernel.canary' in names, 'incomplete parcel')
    return {'efi_lba':efi//512, 'files_lba':left, 'gpt_mirrors_crc': True, 'partitions': ['EFI', 'Tailorbird files'], 'parts': count,
            'counts': counts, 'hall_payload_sha256': hall, 'source_files_equal': True}

