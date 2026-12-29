"""Exercise live-image partition growth on metadata read from an ISO.

Pass the image used in the build. The file is opened read-only. Only the GPT
sectors are used, all writes go to the local fixture in memory.
"""
import argparse
from pathlib import Path
import struct
import zlib

from storage import growth_source, run


def header(data, sector, other, table, entries, last):
    head = bytearray(data[512:1024])
    struct.pack_into("<I", head, 16, 0)
    struct.pack_into("<QQ", head, 24, sector, other)
    struct.pack_into("<Q", head, 48, last - 33)
    struct.pack_into("<Q", head, 72, table)
    struct.pack_into("<I", head, 88, zlib.crc32(entries))
    length = struct.unpack_from("<I", head, 12)[0]
    struct.pack_into("<I", head, 16, zlib.crc32(head[:length]))
    return head


def check(image):
    with image.open("rb") as f:
        original = f.read(34 * 512)
        alternate = struct.unpack_from("<Q", original, 544)[0]
        f.seek((alternate - 32) * 512)
        backup = f.read(33 * 512)
    entries = bytearray(original[1024:])
    index, = [i for i in range(0, len(entries), 128) if entries[i:i+16] == b"TAILORBIRD FILES"]
    first, old = struct.unpack_from("<QQ", entries, index + 32)
    # Supply another 64 MiB and calculate the expected 1 MiB boundary.
    sectors = alternate + 1 + 131072
    new = ((sectors - 34) // 2048) * 2048 - 1
    struct.pack_into("<Q", entries, index + 40, new)
    mbr = bytearray(original[:512])
    struct.pack_into("<I", mbr, 458, sectors - 1)
    primary = mbr + header(original, 1, sectors - 1, 2, entries, sectors - 1) + entries
    mirror = entries + header(original, sectors - 1, 1, sectors - 33, entries, sectors - 1)
    code = growth_source(sectors, alternate - 32, 1)
    got = run("const STARTUP = 1\n" + code, original + backup + primary + mirror)
    blocks = (new - first + 1) // 8
    if got != [f"RBFPFD{blocks}"]:
        raise AssertionError(f"unexpected growth trace {got!r}")
    print(f"Live image GPT passed. {(old-first+1)//8} to {blocks} blocks in memory.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    check(parser.parse_args().image)
