"""Check Tailorbird's first-use instructions in the actual ISO directory and source.

From the OS checkout, run python3 tests/media_guide.py made.iso. Uses no external modules.
"""
import argparse
import json
from pathlib import Path
import re

CD = 2048


def require(ok, message):
    if not ok:
        raise ValueError(message)


def extent(record):
    values = []
    for pos in (2, 10):
        lo = int.from_bytes(record[pos:pos+4], "little")
        hi = int.from_bytes(record[pos+4:pos+8], "big")
        require(lo == hi, "ISO record disagrees between byte orders")
        values.append(lo)
    return values


def readme(f):
    def block(n):
        f.seek(n * CD)
        data = f.read(CD)
        require(len(data) == CD, "Short ISO block")
        return data

    pvd = block(16)
    require(pvd[:7] == b"\x01CD001\x01", "Missing primary volume descriptor")
    root, room = extent(pvd[156:190])
    require(room == CD, "Unrecognized Tailorbird ISO root directory")
    data = block(root)
    offset = 0
    matched = []
    while offset < room and data[offset]:
        size = data[offset]
        require(size >= 34 and offset + size <= room, "Invalid directory entry")
        record = data[offset:offset + size]
        offset += size
        if record[33:33 + record[32]] == b"README.TXT;1":
            require(not record[25] & 2, "README.TXT is a directory")
            matched.append(extent(record))
    require(len(matched) == 1, "Expected one ISO README.TXT")
    sector, count = matched[0]
    require(0 < count <= CD, "README.TXT exceeds its dedicated block")
    return block(sector)[:count]


def expected(root):
    build = (root / "build.txt").read_text("utf-8")
    row = re.findall(r'^data READTHIS = (".*")$', build, re.M)
    require(len(row) == 1, "Expected one READTHIS declaration")
    text = json.loads(row[0]).encode("ascii")
    require(len(text) <= CD, "READTHIS exceeds one ISO block")
    require(all(v in (10, 13) or 32 <= v <= 126 for v in text), "Invalid control character")
    require(text.endswith(b"\r\n") and b"\n" not in text.replace(b"\r\n", b"")
            and b"\r" not in text.replace(b"\r\n", b""), "Use CRLF on the ISO")
    version = (root / "RELEASE").read_text("utf-8").splitlines()[0].removeprefix("v")
    title = ("Tailorbird OS " + version).encode("ascii")
    require(text.startswith(title + b"\r\n"), "Stale ISO version")
    for marker in (b"system check", b"unencrypted", b"separate blank", b"no recovery key"):
        require(marker in text, "ISO README needs " + marker.decode())
    for path in ("new/Welcome.txt", "guide/1.txt"):
        require(title in (root / path).read_bytes(), "Stale version in " + path)
    return text


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("iso", type=Path)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    target = expected(args.root)
    with args.iso.open("rb") as f:
        require(readme(f) == target, "ISO README differs from build.txt")
    print(f"ISO README, version, help and storage cautions match ({len(target)} ASCII bytes)")
