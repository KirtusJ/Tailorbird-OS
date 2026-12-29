"""Read-only QA for Tailorbird's hybrid x64 image and optional installed test copy.

Use on the project's own build artifacts and synthetic lab disks. This checks the
specific layout in build.txt. It is neither a generic firmware validator nor a
test of execution, provenance, user isolation, or real hardware behavior.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import sys
from zlib import crc32


ESP = bytes.fromhex("28732ac11ff8d211ba4b00a0c93ec93b")
SECTOR = 512
CD = 2048
DIRECTORY_END = 64 + 400 * 64


def check(condition, explanation):
    if not condition:
        raise ValueError(explanation)


def word(data, offset, fmt="I"):
    return struct.unpack_from("<" + fmt, data, offset)[0]


def gpt(data):
    """Require both tables of a 512-byte sector, 128 x 128 entry test disk."""
    check(len(data) >= 68 * SECTOR and len(data) % SECTOR == 0, "disk length")
    last = len(data) // SECTOR - 1
    check(data[510:512] == b"\x55\xaa" and data[450] == 0xee and
          word(data, 454) == 1 and word(data, 458) == min(last, 0xffffffff), "protective MBR")

    def table(here, other, sector):
        header = bytearray(data[here * SECTOR:here * SECTOR + 92])
        check(header[:8] == b"EFI PART" and word(header, 12) == len(header), "GPT header")
        checksum = word(header, 16)
        header[16:20] = bytes(4)
        check(crc32(header) == checksum, "GPT header CRC")
        current, backup, low, high, ident, start, count, size, expected = struct.unpack_from(
            "<QQQQ16sQIII", header, 24)
        check((current, backup, start) == (here, other, sector), "GPT header positions")
        check(34 <= low <= high <= last - 33 and (count, size) == (128, 128), "GPT layout")
        entries = bytes(data[start * SECTOR:start * SECTOR + size * count])
        check(crc32(entries) == expected, "GPT entry CRC")
        return low, high, ident, entries

    primary = table(1, last, 2)
    check(primary == table(last, 1, last - 32), "GPT copies disagree")
    low, high, disk_id, entries = primary
    ids, parts = {disk_id}, {}
    check(disk_id != bytes(16), "missing disk GUID")
    for pos in range(0, len(entries), 128):
        kind, ident, first, end = struct.unpack_from("<16s16sQQ", entries, pos)
        if kind == bytes(16):
            continue
        check(ident != bytes(16) and ident not in ids, "missing or duplicate partition GUID")
        check(low <= first <= end <= high and kind not in parts, "unexpected partition layout")
        check(all(end < a or first > b for a, b in parts.values()), "partitions overlap")
        ids.add(ident)
        parts[kind] = first, end
    check(ESP in parts and b"TAILORBIRD FILES" in parts, "missing UEFI or files partition")
    return ids, parts


def update_capacity(data, esp, efi_bytes):
    """Count space available for the two additional EFI copies used in a boot update.

    Read the geometry from the disk, never from a release-specific partition size.
    This is a space check only. The existing FAT chain is checked separately.
    """
    first, last = esp
    table = (first + 32) * SECTOR
    fat_sectors = word(data, first * SECTOR + 36)
    clusters = last - first + 1 - 32 - 2 * fat_sectors
    check(clusters > 0 and (clusters + 2) * 4 <= fat_sectors * SECTOR,
          "FAT32 does not cover the data area")
    available = sum((word(data, table + 4 * number) & 0x0fffffff) == 0
                    for number in range(2, clusters + 2))
    missing = 2 * ((efi_bytes + SECTOR - 1) // SECTOR) - available
    return {"esp_bytes": (last - first + 1) * SECTOR,
            "efi_free_bytes": available * SECTOR,
            "update_margin_bytes": -missing * SECTOR,
            "room_for_three_efi_copies": missing <= 0}


def fat_efi(data, esp):
    first, last = esp
    boot = first * SECTOR
    end = (last + 1) * SECTOR
    bpb = data[boot:boot + SECTOR]
    check(bpb[510:] == b"\x55\xaa" and struct.unpack_from("<HBHB", bpb, 11) == (512, 1, 32, 2)
          and word(bpb, 32) == last - first + 1, "unexpected FAT32 geometry")
    backup = boot + SECTOR * word(bpb, 50, "H")
    check(boot < backup < end and data[backup:backup + SECTOR] == bpb, "FAT32 boot copies")
    table = boot + 32 * SECTOR
    size = word(bpb, 36) * SECTOR
    start = table + 2 * size
    check(0 < size and start < end and data[table:table + size] == data[table + size:start],
          "FAT32 table copies")

    def cluster(number):
        where = start + SECTOR * (number - 2)
        check(number >= 2 and (number + 1) * 4 <= size and where < end, "FAT32 cluster bounds")
        return where, word(data, table + 4 * number) & 0x0fffffff

    number = word(bpb, 44)
    for label, directory in [(b"EFI        ", True), (b"BOOT       ", True), (b"BOOTX64 EFI", False)]:
        where, link = cluster(number)
        check(link >= 0x0ffffff8, "expected a single-cluster directory")
        for row in range(where, where + SECTOR, 32):
            if not data[row]:
                break
            if data[row:row + 11] == label:
                check(bool(data[row + 11] & 16) == directory, "FAT32 entry type")
                number = (word(data, row + 20, "H") << 16) | word(data, row + 26, "H")
                break
        check(data[row:row + 11] == label, "missing FAT32 path " + label.decode().strip())
    length = word(data, row + 28)
    where = cluster(number)[0]
    check(0 < length <= end - where, "EFI file extent")
    count = (length + 511) // SECTOR
    for i in range(count):
        link = cluster(number + i)[1]
        check(link == number + i + 1 if i + 1 < count else link >= 0x0ffffff8, "EFI file chain")
    return where, length


def cd_efi(data, esp):
    pvd = 16 * CD
    check(data[pvd:pvd + 7] == b"\x01CD001\x01" and word(data, pvd + 80) * CD == len(data),
          "ISO volume")
    check(data[pvd + CD:pvd + CD + 30] == b"\0CD001\x01EL TORITO SPECIFICATION", "boot descriptor")
    catalog = word(data, pvd + CD + 71) * CD
    check(data[catalog:catalog + 2] == b"\x01\xef" and data[catalog + 30:catalog + 34] == b"\x55\xaa\x88\0"
          and sum(struct.unpack_from("<16H", data, catalog)) % 65536 == 0, "boot catalog")
    check(word(data, catalog + 40) * CD == esp[0] * SECTOR, "boot catalog points away from ESP")
    row = pvd + 156
    for label in (b"EFI", b"BOOT", b"BOOTX64.EFI;1"):
        check(word(data, row + 10) == CD and data[row + 25] & 2, "unexpected ISO directory")
        row = word(data, row + 2) * CD
        end = row + CD
        while row < end and data[row]:
            check(33 <= data[row] <= end - row and data[row + 32] <= data[row] - 33, "ISO record")
            if data[row + 33:row + 33 + data[row + 32]] == label:
                break
            row += data[row]
        else:
            raise ValueError("missing ISO path " + label.decode())
    check(not data[row + 25] & 2, "ISO entry type")
    return word(data, row + 2) * CD, word(data, row + 10)


def parcel(data, location):
    base, size = location
    check(data[base:base + 2] == b"MZ", "DOS header")
    pe = base + word(data, base + 60)
    check(data[pe:pe + 6] == b"PE\0\0\x64\x86" and word(data, pe + 92, "H") == 10, "x64 EFI application")
    section = pe + 24 + word(data, pe + 20, "H")
    count = word(data, pe + 6, "H")
    check(section + 40 * count <= base + size, "PE section table")
    offsets = [p for p in range(section, section + 40 * count, 40) if data[p:p + 8] == b".rdata\0\0"]
    check(len(offsets) == 1, "expected one .rdata")
    space, relative = struct.unpack_from("<II", data, offsets[0] + 16)
    start = base + relative
    check(relative + space <= size and data[start:start + 8] == b"TAIRBOS1", "parcel location")
    count, length = struct.unpack_from("<QQ", data, start + 8)
    check(1 <= count <= 400 and DIRECTORY_END <= length <= space, "parcel size")
    entries, cursor = {}, DIRECTORY_END
    for i in range(count):
        key, at, amount, code, run = struct.unpack_from("<32sQQQQ", data, start + 64 + 64 * i)
        name = key.rstrip(b"\0").decode("utf8")
        check(name and b"\0" in key and "\0" not in name and name not in entries, "parcel name")
        check(at >= cursor and at % 16 == 0 and code == (at + amount + 15) & ~15 and code + run <= length,
              "parcel bounds " + name)
        entries[name] = (data[start + at:start + at + amount], run)
        cursor = (code + run + 15) & ~15
    check(cursor == length, "parcel endpoint")
    if "installer" in entries:
        check(name == "install.stub" and not run and amount == relative + DIRECTORY_END + 4,
              "installer stub placement")
        check(size == relative + space and length + 12 <= space, "installer EFI extent")
        prefix = entries[name][0][:-4]
        check(data[base:base + len(prefix)] == prefix, "installer stub prefix")
        # build.txt embeds the source EFI prefix and a CRC over all EFI bytes,
        # computed with the last four bytes of the generated field zeroed.
        pos = start + at + len(prefix)
        chunk = memoryview(data)
        crc = crc32(chunk[base:pos])
        crc = crc32(bytes(4), crc)
        crc = crc32(chunk[pos + 4:base + size], crc)
        check(word(data, pos) == crc, "installer EFI checksum")
    else:
        check("install.stub" not in entries, "orphan installer stub")
    return entries


def compare(root, entries, kernel):
    seen, programs = set(), set()
    files = 0
    for line in (root / "system.txt").read_text("utf8").splitlines():
        if not line or line.startswith("#"):
            continue
        kind, name, path = line.split(maxsplit=2)
        check(kind in ("file", "program", "tool", "own", "hall"), "unknown manifest type " + kind)
        check(name not in seen and name in entries, "duplicate or missing manifest entry " + name)
        seen.add(name)
        payload, run = entries[name]
        if kind == "file":
            if path == "kernel.canary":
                if kernel is None:
                    continue
                source = kernel
            else:
                source = root / path
                check(source.resolve().is_relative_to(root.resolve()), "path outside source root")
            check(payload == source.read_bytes(), "stale file " + name)
            files += 1
        elif kind in ("program", "tool"):
            check(payload and run, "empty program " + name)
            programs.add(name)
    check("install.stub" not in seen, "generated stub listed in manifest")
    if "installer" in programs:
        seen.add("install.stub")
    check(seen == set(entries), "unlisted image entries " + ", ".join(sorted(set(entries) - seen)))
    check("kernel.canary" in seen and entries["kernel.canary"][0], "kernel payload")
    return files, programs


def launcher(entries, programs):
    apps = {}
    for line in entries["apps.txt"][0].decode().splitlines():
        if not line or line.startswith("#"):
            continue
        name, title, help_text, rights, memory = line.split("|")
        check(name not in apps and name in programs and title and help_text and rights
              and int(memory) > 0, "missing or invalid launcher entry " + name)
        icon = "taylor/mark44.sprite" if name == "tailorbird" else name + ".icon"
        check(icon in entries and entries[icon][0], "missing icon " + icon)
        apps[name] = title
    check(apps, "empty launcher")
    return apps


def reject(fn, why):
    try:
        fn()
    except ValueError as exc:
        if str(exc).startswith(why):
            return
        raise
    raise ValueError("negative control did not reject " + why)


def controls(raw, entries, programs, esp, ids):
    damaged = bytearray(raw)
    for position, fn, why in [
        (SECTOR + 16, lambda: gpt(damaged), "GPT header CRC"),
        (len(raw) - 33 * SECTOR, lambda: gpt(damaged), "GPT entry CRC"),
        ((esp[0] + 32) * SECTOR, lambda: fat_efi(damaged, esp), "FAT32 table copies"),
        (word(raw, 17 * CD + 71) * CD + 40, lambda: cd_efi(damaged, esp), "boot catalog points"),
    ]:
        damaged[position] ^= 1
        reject(fn, why)
        damaged[position] ^= 1
    reject(lambda: launcher(entries, set()), "missing or invalid launcher entry")
    reject(lambda: launcher(dict(entries, **{"apps.txt": (b"", 0)}), programs), "empty launcher")
    reject(lambda: distinct(ids, raw), "installed disk reused")
    total = 7
    # Changing even a plausible FAT geometry must not hide unaddressable clusters.
    pos = esp[0] * SECTOR + 36
    damaged[pos:pos + 4] = (1).to_bytes(4, "little")
    location = fat_efi(raw, esp)
    reject(lambda: update_capacity(damaged, esp, location[1]), "FAT32 does not cover")
    damaged[pos:pos + 4] = raw[pos:pos + 4]
    total += 1
    if "installer" in entries:
        prefix = entries["install.stub"][0][:-4]
        off = raw.index(prefix, location[0] + 1, sum(location))
        for position, why in [(off, "installer stub prefix"),
                              (off + len(prefix), "installer EFI checksum"),
                              (sum(location) - 1, "installer EFI checksum")]:
            damaged[position] ^= 1
            reject(lambda: parcel(damaged, location), why)
            damaged[position] ^= 1
            total += 1
    return total


def distinct(source, target):
    ids, _ = gpt(target)
    check(source.isdisjoint(ids), "installed disk reused a source disk or partition GUID")
    return ids


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--image", type=Path, help="default ROOT/tailorbird.iso")
    parser.add_argument("--kernel", type=Path, help="compare the kernel parcel with this build output")
    parser.add_argument("--installed", type=Path, action="append", default=[],
                        help="also check GPTs and uniqueness of GUIDs on raw lab disk copies")
    parser.add_argument("--version", help="require this version in the parcel")
    parser.add_argument("--require-app", action="append", default=[], help="require a launcher id")
    parser.add_argument("--require-update-room", action="store_true",
                        help="require free FAT32 space for two more same-size EFI copies")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    root = args.root
    raw = (args.image or root / "tailorbird.iso").read_bytes()
    ids, parts = gpt(raw)
    esp = parts[ESP]
    location = fat_efi(raw, esp)
    check(location == cd_efi(raw, esp), "FAT32 and ISO point to different files")
    entries = parcel(raw, location)
    compared, programs = compare(root, entries, args.kernel)
    apps = launcher(entries, programs)
    versions = re.findall(rb'\bOS_VERSION\s*=\s*"([^"]+)"', entries["lib/version.txt"][0])
    check(len(versions) == 1, "version declaration")
    version = versions[0].decode()
    summary = {
        "sha256": sha256(raw).hexdigest(), "bytes": len(raw), "version": version,
        "partitions": len(parts), "efi_offset": location[0], "efi_bytes": location[1],
        "entries": len(entries), "files_compared": compared, "programs": len(programs),
        "kernel_copy_sha256": sha256(entries["kernel.canary"][0]).hexdigest(),
        "kernel_copy_compared": args.kernel is not None, "launcher": apps,
        "compiled_bytes_rebuilt": False, "boot_exercised": False,
    }
    summary["installer_stub_checked"] = "install.stub" in entries
    summary.update(update_capacity(raw, esp, location[1]))
    issues = []
    if args.require_update_room and not summary["room_for_three_efi_copies"]:
        issues.append("insufficient free FAT32 space for two additional EFI copies")
    if args.version and version != args.version:
        issues.append("expected " + args.version + ", found " + version)
    missing = set(args.require_app) - apps.keys()
    if missing:
        issues.append("missing launcher ids " + ", ".join(sorted(missing)))
    if args.self_test:
        summary["negative_controls"] = controls(raw, entries, programs, esp, ids)
    if args.installed:
        targets = []
        for path in args.installed:
            target = path.read_bytes()
            ids.update(distinct(ids, target))
            targets.append(sha256(target).hexdigest())
        summary["distinct_installed_gpt_sha256"] = targets
    summary["unmet"] = issues
    print(json.dumps(summary, indent=2))
    return 1 if issues else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, IndexError, KeyError, OSError, struct.error) as exc:
        print(json.dumps({"unmet": [str(exc)]}))
        sys.exit(1)

