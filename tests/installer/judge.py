"""Independent reader for small disposable installation images, before first boot.

Read the expected program through ISO 9660 and the installed one through FAT32.
The test never opens a disk for writing. All faults live in a private mapping.
"""
import mmap
import os
import stat
from contextlib import contextmanager
from pathlib import Path
from struct import unpack_from
from uuid import UUID
from zlib import crc32

SECTOR = 512
ESP = 2048
ESP_SIZE = 131072
FILES = ESP + ESP_SIZE
ESP_TYPE = UUID("c12a7328-f81f-11d2-ba4b-00a0c93ec93b").bytes_le
ZERO = bytes(1 << 20)


def require(ok, message):
    if not ok:
        raise ValueError(message)


@contextmanager
def image(path):
    path = Path(path)
    require(path.is_file(), "use a regular test image")
    with path.open("rb") as f:
        info = os.fstat(f.fileno())
        require(stat.S_ISREG(info.st_mode) and (FILES + 34) * SECTOR <= info.st_size <= 257 << 20
                and info.st_size % SECTOR == 0, "expected a small whole-sector test image")
        with mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_COPY) as data:
            yield data


def empty(data, start, end, what):
    for pos in range(start, end, len(ZERO)):
        require(data[pos:min(pos + len(ZERO), end)] == ZERO[:end - pos], f"unexpected data in {what}")


def source_efi(path):
    """Read the standard hybrid release's CD directory, independently of its ESP."""
    with image(path) as data:
        pvd = 16 * 2048
        require(data[pvd:pvd + 7] == b"\x01CD001\x01", "missing ISO 9660 volume")
        record = pvd + 156
        for name in (b"EFI", b"BOOT", b"BOOTX64.EFI;1"):
            pos = unpack_from("<I", data, record + 2)[0] * 2048
            end = pos + unpack_from("<I", data, record + 10)[0]
            require(pos < end <= len(data), "bad CD directory extent")
            while pos < end and data[pos]:
                require(34 <= data[pos] <= end - pos, "bad CD directory record")
                if data[pos + 33:pos + 33 + data[pos + 32]] == name:
                    record = pos
                    break
                pos += data[pos]
            else:
                raise ValueError(f"missing {name!r} in CD directory")
        pos = unpack_from("<I", data, record + 2)[0] * 2048
        size = unpack_from("<I", data, record + 10)[0]
        require(size > 0 and pos + size <= len(data) and data[pos:pos + 2] == b"MZ", "bad CD program")
        return data[pos:pos + size]


def gpt(data, here, other, table, sectors):
    header = bytearray(data[here * SECTOR:(here + 1) * SECTOR])
    tag, rev, size, checksum, reserved = unpack_from("<8sIIII", header)
    require((tag, rev, size, reserved) == (b"EFI PART", 65536, 92, 0), f"bad GPT at sector {here}")
    header[16:20] = bytes(4)
    require(crc32(header[:size]) == checksum and not any(header[size:]), f"GPT header CRC or padding at {here}")
    require(unpack_from("<4Q", header, 24) == (here, other, 34, sectors - 34), "bad GPT bounds")
    require(unpack_from("<QII", header, 72) == (table, 128, 128), "bad GPT table position or size")
    entries = data[table * SECTOR:(table + 32) * SECTOR]
    require(crc32(entries) == unpack_from("<I", header, 88)[0], f"GPT table CRC at {table}")
    return bytes(header[56:72]), entries


def fat32(data, efi):
    start = ESP * SECTOR
    boot = data[start:start + SECTOR]
    bps, spc, reserved, copies, roots, short = unpack_from("<HBHBHH", boot, 11)
    hidden, total, size, flags, version, root, info, backup = unpack_from("<IIIHHIHH", boot, 28)
    require((bps, spc, copies, roots, short, hidden, total, flags, version) ==
            (SECTOR, 1, 2, 0, 0, ESP, ESP_SIZE, 0, 0), "bad FAT32 geometry")
    require(boot[22:24] == bytes(2) and boot[510:] == b"\x55\xaa" and 0 < info < backup < backup + info < reserved,
            "bad FAT32 boot sector")
    require(data[start + backup * bps:start + (backup + 1) * bps] == boot, "bad FAT32 backup boot sector")
    fs = data[start + info * bps:start + (info + 1) * bps]
    require(fs[:4] == b"RRaA" and fs[484:488] == b"rrAa" and fs[508:] == b"\0\0\x55\xaa", "bad FSInfo")
    for sector in range(1, reserved):
        if sector not in (info, backup):
            expected = fs if sector == backup + info else bytes(bps)
            require(data[start + sector * bps:start + (sector + 1) * bps] == expected,
                    f"bad FAT32 reserved sector {sector}")
    count = total - reserved - copies * size
    require(65525 <= count and count + 2 <= size * bps // 4, "bad FAT32 cluster count")
    first = start + reserved * bps
    second = first + size * bps
    base = second + size * bps
    table = data[first:second]
    require(table == data[second:base], "FAT copies disagree")
    require(unpack_from("<II", table) == (0x0ffffff8, 0x0fffffff), "bad FAT reserved entries")
    used = set()

    def chain(cluster):
        out = bytearray()
        while cluster < 0x0ffffff8:
            require(2 <= cluster < count + 2 and cluster not in used, "broken or shared FAT chain")
            used.add(cluster)
            pos = base + (cluster - 2) * bps
            out.extend(data[pos:pos + bps])
            cluster = unpack_from("<I", table, 4 * cluster)[0] & 0x0fffffff
        return out

    cluster = root
    for name, attr in ((b"EFI        ", 16), (b"BOOT       ", 16), (b"BOOTX64 EFI", 32)):
        directory = chain(cluster)
        found = False
        for pos in range(0, len(directory), 32):
            item = directory[pos:pos + 32]
            if item[0] == 0:
                empty(directory, pos, len(directory), "directory slack")
                break
            if item[11] == 8 or item[:11] in (b".          ", b"..         "):
                continue
            require(not found and item[:11] == name and item[11] == attr, f"unexpected entry beside {name!r}")
            found = True
            cluster = unpack_from("<H", item, 20)[0] * 65536 + unpack_from("<H", item, 26)[0]
            length = unpack_from("<I", item, 28)[0]
        require(found, f"missing {name!r} in ESP")
    program = chain(cluster)
    require(length == len(efi) > 0 and len(program) == (length + bps - 1) // bps * bps, "bad EFI file size")
    require(program[:length] == efi and not any(program[length:]), "EFI bytes or slack differ")
    # No other files, orphaned allocations or old contents in unused clusters.
    low = 2
    for high in sorted(used) + [count + 2]:
        if low < high:
            empty(table, low * 4, high * 4, "unused FAT entries")
            empty(data, base + (low - 2) * bps, base + (high - 2) * bps, "free ESP space")
        low = high + 1
    empty(table, (count + 2) * 4, len(table), "FAT padding")
    return first + cluster * 4, second + cluster * 4, base + (cluster - 2) * bps


def inspect(data, efi):
    sectors = len(data) // SECTOR
    require(len(data) >= 128 << 20, "installation target smaller than 128 MiB")
    require(data[510:512] == b"\x55\xaa" and not any(data[:446]) and data[446:454] == b"\0\0\2\0\xee\xff\xff\xff"
            and unpack_from("<II", data, 454) == (1, sectors - 1) and not any(data[462:510]), "bad protective MBR")
    disk, entries = gpt(data, 1, sectors - 1, 2, sectors)
    require((disk, entries) == gpt(data, sectors - 1, 1, sectors - 33, sectors), "GPT copies disagree")
    ids = {UUID(bytes_le=x) for x in (disk, entries[16:32], entries[144:160])}
    require(len(ids) == 3 and all(x.version == 4 for x in ids), "expected three distinct v4 GUIDs")
    end = (sectors - 34) // 2048 * 2048
    require(entries[:16] == ESP_TYPE and unpack_from("<QQQ", entries, 32) == (ESP, FILES - 1, 0), "bad ESP")
    require(entries[128:144] == b"TAILORBIRD FILES" and end > FILES and
            unpack_from("<QQQ", entries, 160) == (FILES, end - 1, 1 << 60), "bad FILES bounds or flag")
    require(not any(entries[256:]), "unexpected extra partition")
    empty(data, 34 * SECTOR, ESP * SECTOR, "pre-ESP gap")
    marker = FILES * SECTOR
    require(data[marker:marker + 8] == b"TBSETUP2", "missing first boot marker")
    points = fat32(data, efi)
    empty(data, marker + 8, (sectors - 33) * SECTOR, "new shelf or trailing gap")
    return points


def check(path, efi):
    """Raise ValueError on a mismatch. A clean image still needs a boot test."""
    with image(path) as data:
        inspect(data, efi)


def mutations(path, efi):
    """Require rejection of planted faults, including a wrong chain in both FATs."""
    with image(path) as data:
        first, second, payload = inspect(data, efi)
        entry = data.find(b"BOOTX64 EFI", ESP * SECTOR, FILES * SECTOR)
        faults = [(510,), (528,), (1024,), (len(data) - SECTOR + 16,), (len(data) - 33 * SECTOR,),
                  (16 * 2048 + 1,), ((ESP + 7) * SECTOR,), (first,), (first, second), (entry,), (payload,),
                  (FILES * SECTOR - 1,), (FILES * SECTOR,), (FILES * SECTOR + 8192,)]
        for offsets in faults:
            for pos in offsets:
                data[pos] ^= 128
            try:
                inspect(data, efi)
            except ValueError:
                pass
            else:
                raise AssertionError(f"judge missed damaged bytes at {offsets}")
            finally:
                for pos in offsets:
                    data[pos] ^= 128
        inspect(data, efi)
        return len(faults)
