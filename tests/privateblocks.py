#!/usr/bin/env python3
"""Check the encrypted shelf with an independent AEAD and HKDF implementation.

Usage: python3 tests/privateblocks.py ./hall.humboldt
Needs Python cryptography. The disk here is a temporary regular file. The test
uses the real block code and shelf journal, with the disk IPC, clock, allocator
and flush replaced for a Linux process. This does not test physical durability.
"""
import hashlib
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

ROOT = Path(__file__).resolve().parents[1]
BLOCK = 4096
RECORD = 9 * 512
FIRST = 17 * 512
N = 768
KEY = bytes(range(32))
NAME = b"/notes/Planted-filename-610f21"
CONTENT = b"Planted-file-body-7f14b2" + bytes(range(256)) * 4096
GUARD = b"Z" * FIRST
EMPTY = GUARD + b"\x81" * (N * RECORD) + GUARD

# The only private block code replaced is the call to the disk driver.
DISK = r"""
fn test_disk(to, a, sector, wire) {
    if (a & 65535) != 11 or sector < 17 or (sector - 17) % 9 != 0 { stop("disk address") }
    n = a >> 16
    if n < 1 or n > 2048 or n % 9 != 0 or sector + n > 17 + 768 * 9 { stop("disk length") }
    d = read("disk")
    if to == (DISK | READ << 8) { paste(wire, 0, d[sector * 512 : (sector + n) * 512]) return 1 }
    if to != (DISK | WRITE << 8) { stop("disk operation") }
    if kind(read("refuse")) == 2 { return nil }
    o = join(d)
    paste(o, sector * 512, wire[0 : n * 512])
    return write("disk", o)
}
"""

MAIN = r"""
fn main(mode, key, a, b) {
    if mode == "seal" { return private_seal(key, 4294967313, a, b) }
    if mode == "open" {
        p = private_open(key, number(a), b)
        if kind(p) == 2 { put(p) } else { put("refused") }
        return 0
    }
    s = list(41)
    s[S_TWO] = 0
    s[S_ID] = bytes(16)
    s[S_AWAY] = 0
    s[S_LOOKED] = 0
    for i in S_GAT .. S_FRN + 1 { s[i] = 0 }
    s[S_FRESH] = bytes(WAITING * 4)
    s[S_GATHER] = bytes(GATHERED)
    s[S_RECORDS] = bytes(WAITING * BLOCK)
    s[S_FREED] = bytes(FREEDS * 8)
    s[S_ANSWERS] = bytes(WAITING * 8)
    s[S_ITEMS] = bytes(ITEMS * ITEM)
    s[S_NAMES] = bytes(NAMES_)
    s[S_HASH] = bytes(HASHES * 4)
    s[S_COUNT] = 0 s[S_NAMED] = 0 s[S_GEN] = 0 s[S_SEQ] = 1 s[S_LOG] = 0 s[S_NEXT] = 0
    s[S_CRC] = crc_table()
    s[S_PARTS] = "\0"
    s[S_DISK] = 11
    s[S_FIRST] = 17
    s[S_BLOCKS] = 768
    s[S_BUFFER] = bytes(1 << 20)
    s[S_PRIVATE] = key
    s[S_WIRE] = bytes(1 << 20)
    if mode == "init" { put(decimal(private_initialize(key, s[S_WIRE], 11, 17))) return 0 }
    if mode == "write" {
        fresh(s)
        if not s[S_GEN] or s[S_BAD] or not store(s, a, b) or not make_safe(s) { stop("save") }
        put(decimal(get4(s[S_ITEMS], find_item(s, a) * ITEM + I_RUN)))
        return 0
    }
    if mode == "range" { return check_ranges(s) }
    if mode == "batch" {
        paste(s[S_BUFFER], 0, b)
        if blocks(s, READ, number(a) | 256 << 40, 0) or s[S_BUFFER] != b { stop("partial read") }
        put("refused")
        return 0
    }
    if not open_shelf(s) { put("refused") return 0 }
    i = find_item(s, a)
    if i < 0 or load(s, i) != b or some_of(s, i, 4094, 7) != b[4094 : 4101] { stop("reopen") }
    if mode == "checkpoint" and not table_out(s) { stop("table") }
    put("ok")
}
fn check_ranges(s) {
    b = s[S_BUFFER]
    b[0] = 42
    b[BLOCK] = 7
    b[2 * BLOCK] = 25
    if not blocks(s, WRITE, 767 | 1 << 40, BLOCK) or b[BLOCK] != 7 { stop("write offset") }
    b[BLOCK] = 0
    if not blocks(s, READ, 767 | 1 << 40, BLOCK) { stop("read offset") }
    if b[0] != 42 or b[BLOCK] != 7 or b[2 * BLOCK] != 25 { stop("adjacent bytes") }
    if blocks(s, WRITE, 767 | 2 << 40, 0) or blocks(s, WRITE, 1 << 40, len(b) - 1) { stop("overrun") }
    if blocks(s, READ, 0, 0) or blocks(s, READ, 1 << 40, -1) { stop("invalid request") }
    put("ok")
}
"""


def independent(key, salt, at):
    info = b"TBLOCK01" + at.to_bytes(8, "little")
    k = HKDF(hashes.SHA256(), 32, salt, info).derive(key)
    return ChaCha20Poly1305(k), info + salt


def member(raw, index):
    at = FIRST + index * RECORD
    return raw[at:at + RECORD]


def decrypt(raw, index):
    record = member(raw, index)
    assert record[32:496] == bytes(464)
    box, aad = independent(KEY, record[:32], index)
    return box.decrypt(bytes(12), record[496:], aad)


def trial(d, hall):
    for src in (ROOT / "lib").glob("*.txt"):
        shutil.copy(src, d)
    library = d / "privateblocks.txt"
    text = library.read_text()
    call = "ask(DISK | how << 8, q[2] | sectors << 16, sector, 0)"
    assert text.count(call) == 1
    text = text.replace(call, "test_disk(DISK | how << 8, q[2] | sectors << 16, sector, q[1])")
    library.write_text(text + DISK)
    files = (ROOT / "programs/files.txt").read_text()
    files = re.sub(r"(?ms)^fn main\(.*?^}\n", lambda _: MAIN, files, count=1)
    files = re.sub(r"(?ms)^fn safe\(s\) \{.*?^}\n", "fn safe(s) { return 1 }\n", files, count=1)
    files = files.replace("sheet(", "bytes(").replace("host(0)", "1")
    (d / "test.txt").write_text(files)
    drive = d / "disk"
    drive.write_bytes(EMPTY)

    def run(mode, key=KEY, a=b"", b=b""):
        for name, value in zip(("key", "a", "b"), (key, a, b)):
            (d / name).write_bytes(value)
        args = [hall, "run", "test.txt", "=" + mode, "key", "a", "b", "--allow", "functions",
                "--allow", "random", "--allow", "time", "--allow", "log", "--read", ".", "--write", ".",
                "--steps", "1000000000000", "--memory", "1000000000"]
        p = subprocess.run(args, cwd=d, capture_output=True, timeout=90)
        if p.returncode:
            raise RuntimeError(mode + " failed: " + p.stderr.decode(errors="replace"))
        return p.stdout

    salt, at, plain = bytes(range(32, 64)), 2**32 + 17, bytes(range(256)) * 16
    box, aad = independent(KEY, salt, at)
    sealed = salt + bytes(464) + box.encrypt(bytes(12), plain, aad)
    assert hashlib.sha256(sealed).hexdigest() == "71ae073027510facb770026e606a821e2f749f05b28fc89771bbdf153f1631d1"
    assert run("seal", KEY, salt, plain) == sealed
    address = str(at).encode()
    assert run("open", KEY, address, sealed) == plain
    for i in (0, 32, 495, 496, 4591, 4592, 4607):
        changed = bytearray(sealed)
        changed[i] ^= 1
        assert run("open", KEY, address, changed) == b"refused"
    for bad in (sealed[:-1], sealed + b"x", bytes(RECORD)):
        assert run("open", KEY, address, bad) == b"refused"
    assert run("open", KEY, b"17", sealed) == b"refused"
    assert run("open", KEY[::-1], address, sealed) == b"refused"
    print("PASS independent HKDF and ChaCha20-Poly1305 bytes, wrong key/address and malformed records")

    assert run("init", KEY[:-1]) == b"0"
    (d / "refuse").touch()
    assert run("init") == b"0"
    (d / "refuse").unlink()
    assert "salts = random(n * 32)" in text
    library.write_text(text.replace("salts = random(n * 32)", "salts = nil") + DISK)
    assert run("init") == b"0"
    library.write_text(text + DISK)
    assert drive.read_bytes() == EMPTY
    assert run("init") == b"1"
    blanks = drive.read_bytes()
    assert all(decrypt(blanks, i) == bytes(BLOCK) for i in range(258))
    assert len({member(blanks, i)[:32] for i in range(258)}) == 258
    assert blanks[FIRST + 258 * RECORD:] == EMPTY[FIRST + 258 * RECORD:]
    assert run("range") == b"ok"
    first = drive.read_bytes()
    assert run("range") == b"ok"
    second = drive.read_bytes()
    assert member(first, 767) != member(second, 767)
    assert decrypt(first, 767) == decrypt(second, 767) == b"\x07" + bytes(BLOCK - 1)
    print("PASS refused I/O and missing randomness, authenticated initialization, offset and end bounds")

    start = int(run("write", KEY, NAME, CONTENT))
    raw = drive.read_bytes()
    assert raw.startswith(GUARD) and raw.endswith(GUARD)
    assert NAME not in raw and CONTENT[:24] not in raw and b"TBSHELF1" not in raw
    assert NAME in decrypt(raw, 2) and decrypt(raw, 1).startswith(b"TBSHELF1")
    assert b"".join(decrypt(raw, start + i) for i in range(257))[:len(CONTENT)] == CONTENT
    assert run("reopen", KEY, NAME, CONTENT) == b"ok"
    assert run("reopen", KEY[::-1], NAME, CONTENT) == b"refused"
    for index in (0, 1, 2, 257, start + 255):
        at = FIRST + index * RECORD
        drive.write_bytes(raw[:at] + bytes(RECORD) + raw[at + RECORD:])
        if index == start + 255:
            assert run("batch", KEY, str(start).encode(), b"!" * (1 << 20)) == b"refused"
        else:
            assert run("reopen", KEY, NAME, CONTENT) == b"refused"
        assert member(drive.read_bytes(), index) == bytes(RECORD)
    drive.write_bytes(raw)
    assert run("checkpoint", KEY, NAME, CONTENT) == b"ok"
    assert run("reopen", KEY, NAME, CONTENT) == b"ok"
    saved = drive.read_bytes()
    assert NAME not in saved and CONTENT[:24] not in saved and NAME in decrypt(saved, 258)
    print("PASS journal and checkpoint replay, planted filename/body scan, erased heads/log/data, no partial read")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 2:
        sys.exit(__doc__)
    with tempfile.TemporaryDirectory() as folder:
        trial(Path(folder), Path(sys.argv[1]).resolve())
