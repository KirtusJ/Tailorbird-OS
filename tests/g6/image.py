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


def pair(data, entries, sectors):
    mbr = bytearray(data[:512])
    struct.pack_into("<I", mbr, 458, min(sectors - 1, 0xffffffff))
    primary = mbr + header(data, 1, sectors - 1, 2, entries, sectors - 1) + entries
    mirror = entries + header(data, sectors - 1, 1, sectors - 33, entries, sectors - 1)
    return primary, mirror


def expect(disk, sectors, result, writes=None):
    original, backup = disk
    alternate = struct.unpack_from("<Q", original, 544)[0]
    code = growth_source(sectors, alternate - 32, 1)
    primary, mirror = writes or (bytes(34 * 512), bytes(33 * 512))
    got = run("const STARTUP = 1\n" + code, original + backup + primary + mirror)
    if got != [result]:
        raise AssertionError(f"{sectors} sectors, expected {result}, received {got!r}")


def check(image):
    with image.open("rb") as f:
        original = f.read(34 * 512)
        alternate = struct.unpack_from("<Q", original, 544)[0]
        f.seek((alternate - 32) * 512)
        backup = f.read(33 * 512)
    entries = bytearray(original[1024:])
    index, = [i for i in range(0, len(entries), 128) if entries[i:i+16] == b"TAILORBIRD FILES"]
    first, old = struct.unpack_from("<QQ", entries, index + 32)
    disk = original, backup
    size = alternate + 1
    blocks = (old - first + 1) // 8
    expect(disk, size, f"RD{blocks}")
    # Test both sides of the minimum 8 MiB growth threshold.
    threshold = ((old + 1 + 16384 + 2047) // 2048) * 2048 + 34
    expect(disk, threshold - 1, f"RD{blocks}")
    sizes = (threshold, size + 131072, size + 131073, 1 << 33)
    for sectors in sizes:
        new = ((sectors - 34) // 2048) * 2048 - 1
        grown = entries.copy()
        struct.pack_into("<Q", grown, index + 40, new)
        result = pair(original, grown, sectors)
        count = (new - first + 1) // 8
        expect(disk, sectors, f"RBFPFD{count}", result)
        # Reopen the independently predicted sectors without another write.
        expect(result, sectors, f"RD{count}")

    # Both CRCs are good. A contradictory partition map still prevents use.
    blank = next(i for i in range(0, len(entries), 128) if entries[i:i+16] == bytes(16))
    for guid, start, end in [(b"TAILORBIRD FILES", first, old),
                             (b"OTHER PARTITION", old - 1, old),
                             (b"OTHER PARTITION", 2, 32),
                             (b"OTHER PARTITION", old, old - 1),
                             (b"OTHER PARTITION", old, alternate)]:
        changed = entries.copy()
        struct.pack_into("<16s16sQQ", changed, blank, guid, b"other", start, end)
        expect(pair(original, changed, size), size + 131072, "RM")
    # Same-size upgrade of an older live partition overwrites its backup in
    # place. Neither a failed backup write nor a failed flush may mount it.
    legacy = entries.copy()
    legacy[index:index+16] = b"HUMBOLDT OS DATA"
    front, rear = pair(original, legacy, size)
    src = growth_source(size, alternate - 32, 3)
    got = run("const STARTUP = 1\n" + src, front + rear + original + backup)
    if got != [f"RBFPFD{blocks}", "RBM", "RBFM"]:
        raise AssertionError(f"legacy upgrade traces {got!r}")

    contradictory = bytearray(original)
    struct.pack_into("<Q", contradictory, 512 + 40, first + 1)
    expect(pair(contradictory, entries, size), size + 131072, "M")
    if "S_INSTALLED" in growth_source():
        # Only observe routing. The fixture cannot authenticate or mount a profile.
        installed = entries.copy()
        struct.pack_into("<Q", installed, index + 48, 1 << 60)
        expect(pair(original, installed, size), size + 131072, "private")
        print("Installed target routed to profile service before live growth.")
    print("Live image GPT passed. Two unchanged, four growths, four reopens, six refused maps, three legacy cases.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    check(parser.parse_args().image)
