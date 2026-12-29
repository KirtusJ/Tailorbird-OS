"""Independent disk checks for disposable Tailorbird profile tests.

prepare(source_iso, nonexistent_target) simulates the installer handoff. The
input must be an unused build image. Never point a running VM at the original.
Use check(image, slot, password_bytes, markers) after the VM has stopped, with
synthetic test credentials and unique filename and body markers supplied in
memory. Only the test image contains profile data. No password CLI is provided.
"""
import hashlib
import mmap
import os
from pathlib import Path
import struct
from zlib import crc32

SECTOR = 512
PRIVATE = 1 << 60
RECORD = 9 * SECTOR
BLOCK = 4096


def _require(ok, message):
    if not ok:
        raise AssertionError(message)


def _layout(raw):
    """Read the two GPTs in the 128 x 128 byte format emitted by build.txt."""
    last = len(raw) // SECTOR - 1
    _require(last >= 67 and len(raw) % SECTOR == 0, "incomplete disk")
    tables = []
    for here, other, entries in ((1, last, 2), (last, 1, last - 32)):
        offset = here * SECTOR
        header = bytearray(raw[offset:offset + 92])
        _require(header[:8] == b"EFI PART" and struct.unpack_from("<II", header, 8)
                 == (0x10000, 92), "unexpected GPT format")
        saved, = struct.unpack_from("<I", header, 16)
        header[16:20] = bytes(4)
        _require(crc32(header) == saved, "GPT header CRC")
        _require(struct.unpack_from("<4Q", header, 24) == (here, other, 34, last - 33),
                 "GPT sector bounds")
        start, count, width, expected = struct.unpack_from("<QIII", header, 72)
        _require((start, count, width) == (entries, 128, 128), "GPT table placement")
        at = start * SECTOR
        table = bytearray(raw[at:at + count * width])
        _require(crc32(table) == expected, "GPT table CRC")
        tables.append((offset, header, at, table))
    _require(tables[0][3] == tables[1][3] and tables[0][1][56:72] == tables[1][1][56:72],
             "primary and backup GPT disagree")
    matches = [i for i in range(0, len(table), 128) if table[i:i + 16] == b"TAILORBIRD FILES"]
    _require(len(matches) == 1, "expected one Tailorbird files partition")
    entry = matches[0]
    first, end, attrs = struct.unpack_from("<3Q", table, entry + 32)
    _require(34 <= first <= end <= last - 33, "files partition bounds")
    sectors = end - first + 1
    blocks = (sectors // 8 * 8 - 8) // 36
    _require(blocks > 258, "no room for the private shelves")
    return first * SECTOR, sectors * SECTOR, blocks, attrs, entry, tables


def _image(path, access):
    path = Path(path)
    _require(path.is_file(), "expected a regular disposable disk image")
    with path.open("rb") as f:
        return mmap.mmap(f.fileno(), 0, access=access)


def prepare(source_iso, nonexistent_target):
    """Write a fresh installer fixture, refusing existing paths or nonblank data."""
    with _image(source_iso, mmap.ACCESS_COPY) as raw:
        first, length, _, attrs, entry, tables = _layout(raw)
        blank = bytes(1 << 20)
        for i in range(0, length, len(blank)):
            n = min(length - i, len(blank))
            _require(raw[first + i:first + i + n] == blank[:n], "files partition is in use")
        for offset, header, at, table in tables:
            struct.pack_into("<Q", table, entry + 48, attrs | PRIVATE)
            struct.pack_into("<I", header, 88, crc32(table))
            struct.pack_into("<I", header, 16, crc32(header))
            raw[at:at + len(table)] = table
            raw[offset:offset + len(header)] = header
        raw[first:first + 8] = b"TBSETUP2"
        # Create only after all checks. ACCESS_COPY keeps the source read-only.
        with open(nonexistent_target, "xb", opener=lambda path, flags: os.open(path, flags, 0o600)) as f:
            _require(f.write(raw) == len(raw), "incomplete test image")
    return Path(nonexistent_target)


def _unwrap(header, slot, blocks, password):
    from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305

    _require(header[:8] == b"TBUSER02", "missing profile header")
    _require(struct.unpack_from("<IIQ", header, 8) == (slot, 600000, blocks),
             "profile number, password cost or capacity")
    _require(hashlib.sha256(header[:480]).digest() == header[480:], "profile digest")
    n = header[24]
    _require(1 <= n <= 24 and all(32 <= c < 127 for c in header[25:25 + n]), "profile name")
    _require(not any(header[25 + n:64]) and not any(header[188:480]), "profile padding")
    salt, nonce = header[64:96], header[96:108]
    _require(any(salt) and any(nonce), "empty profile salt or nonce")
    wrapping = hashlib.pbkdf2_hmac("sha256", password, salt, 600000, dklen=32)
    aad = header[:108] + (header[156:188] if any(header[156:188]) else b"")
    return ChaCha20Poly1305(wrapping).decrypt(nonce, header[108:156], aad)


def _reader(raw, start, blocks, key):
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305
    from cryptography.hazmat.primitives.kdf.hkdf import HKDF

    seen = set()

    def read(index):
        _require(0 <= index < blocks, "outside profile")
        at = start + index * RECORD
        record = raw[at:at + RECORD]
        salt = record[:32]
        _require(any(salt) and not any(record[32:496]), f"uninitialized record {index}")
        info = b"TBLOCK01" + struct.pack("<Q", index)
        subkey = HKDF(hashes.SHA256(), 32, salt, info).derive(key)
        plain = ChaCha20Poly1305(subkey).decrypt(bytes(12), record[496:], info + salt)
        seen.add(index)
        return plain

    return read, seen


def _directory(read, blocks):
    """Replay a clean shelf so stale names and deleted data cannot count as evidence."""
    heads = []
    for index in range(2):
        head = read(index)
        if head == bytes(BLOCK):
            continue  # One of the two heads is initially an authenticated blank.
        _require(head[:8] == b"TBSHELF1" and crc32(head[16:512]) == _u32(head, 8),
                 "shelf head")
        generation, capacity, version, logs, seq = struct.unpack_from("<QQIIQ", head, 16)
        _require(generation > 0 and generation % 2 == index and capacity == blocks
                 and version == 4 and logs == 256, "shelf geometry")
        heads.append((generation, seq, head))
    _require(heads, "no initialized shelf")
    generation, seq, head = max(heads)
    room = _u32(head, 72)
    first_data = 258 + 2 * room
    length, expected = struct.unpack_from("<QI", head, 56)
    _require(0 < room and first_data < blocks and length <= room * BLOCK, "table bounds")
    start = 258 + generation % 2 * room
    table = b"".join(read(start + i) for i in range((length + BLOCK - 1) // BLOCK))[:length]
    _require(crc32(table) == expected, "table checksum")
    entries = {}
    pos = 0
    while pos < length:
        _require(pos + 128 <= length, "short table item")
        n, = struct.unpack_from("<H", table, pos + 4)
        end = pos + 128 + (n + 7) // 8 * 8
        _require(0 < n <= 255 and end <= length, "table name length")
        name = table[pos + 128:pos + 128 + n]
        _require(name not in entries, "duplicate table item")
        entries[name] = table[pos:pos + 128]
        pos = end

    # Read the whole log, including the authenticated unused tail. A checkpoint
    # can leave old records behind, which are outside the current sequence.
    journal = [read(i) for i in range(2, 258)]
    previous = _u32(head, 8)
    applied = 0
    for record in journal:
        number, op, size = struct.unpack_from("<QII", record, 8)
        if record[:4] != b"HLOG" or number != seq + applied:
            break
        _require(_u32(record, 664) == previous and _u32(record, 4) == crc32(record[8:]),
                 "log chain")
        previous = _u32(record, 4)
        applied += 1
        n, = struct.unpack_from("<H", record, 28)
        _require(0 < n <= 255 and 1 <= op <= 5, "log item")
        name = record[152:152 + n]
        if op == 1:
            entries[name] = record[24:152]
            continue
        _require(name in entries, "missing log item")
        paths = [name]
        if op in (4, 5):
            paths += [p for p in entries if p.startswith(name + b"/")]
        for path in paths:
            item = entries.pop(path)
            if op in (3, 4):
                _require(0 < size <= 255, "new name length")
                entries[record[408:408 + size] + path[len(name):]] = item
    return entries, first_data, generation, applied


def _u32(buf, offset):
    return struct.unpack_from("<I", buf, offset)[0]


def _files(entries, first_data, blocks, read):
    allocated = set()
    for name, item in entries.items():
        kind, size = struct.unpack_from("<HQ", item, 6)
        _require(kind in (1, 2), "unknown shelf item")
        if kind == 2:
            continue
        checksum, runs = struct.unpack_from("<II", item, 24)
        _require(runs <= 12 and size <= blocks * BLOCK, "invalid file size")
        content = bytearray()
        for i in range(runs):
            start, count = struct.unpack_from("<II", item, 32 + 8 * i)
            _require(first_data <= start and count and start + count <= blocks, "file extent")
            for index in range(start, start + count):
                _require(index not in allocated, "overlapping file extents")
                allocated.add(index)
                content.extend(read(index))
        _require(len(content) == (size + BLOCK - 1) // BLOCK * BLOCK, "short or long file")
        del content[size:]
        _require(crc32(content) == checksum, "file checksum")
        yield name, content


def check(image, slot, password_bytes, markers, absent=()):
    """Check a clean, stopped image with known synthetic inputs. Return counts only.

    Require every marker to occur in a current file path or its contents. Idle
    records and superseded tables are ignored. This does not test crash recovery.
    """
    _require(type(slot) is int and 0 <= slot < 4, "slot is zero-based")
    _require(isinstance(password_bytes, bytes) and password_bytes, "test password required")
    markers = tuple(markers)
    absent = tuple(absent)
    _require(markers and all(isinstance(m, bytes) and m for m in markers),
             "supply nonempty byte strings for the planted markers")
    with _image(image, mmap.ACCESS_READ) as raw:
        first, _, blocks, attrs, _, _ = _layout(raw)
        _require(attrs & PRIVATE, "missing GPT private flag")
        _require(raw[first:first + 2048] == raw[first + 2048:first + BLOCK],
                 "primary and backup profile headers disagree")
        for i, marker in enumerate(markers + absent + (password_bytes,)):
            _require(raw.find(marker) == -1, f"raw disk contains marker {i}")
        pos = first + slot * SECTOR
        key = _unwrap(raw[pos:pos + SECTOR], slot, blocks, password_bytes)
        start = first + BLOCK + slot * blocks * RECORD
        read, seen = _reader(raw, start, blocks, key)
        entries, first_data, generation, applied = _directory(read, blocks)
        found = set()
        files = 0
        for name, body in _files(entries, first_data, blocks, read):
            files += 1
            _require(not any(m in name or m in body for m in absent), "unexpected marker in this account")
            found.update(i for i, marker in enumerate(markers) if marker in name or marker in body)
        _require(len(found) == len(markers), "missing markers in live profile files")
        return dict(slot=slot, blocks=blocks, authenticated=len(seen), generation=generation,
                    journal=applied, files=files, markers=len(markers))
