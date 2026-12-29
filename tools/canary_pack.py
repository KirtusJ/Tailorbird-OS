#!/usr/bin/env python3
"""Compare the bundled portable Canary tools with the pinned host build.

Run after tools/make.sh. --write regenerates only the pack. A toolchain
update also needs review and a new digest in programs/canary.txt.
"""
import argparse
from hashlib import sha256
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / 'tools' / 'canary.pack'
# Canary 40454ed. See tools/parts.txt and tools/build.txt there.
INDEXES = (5, 7, 9, 11, 18, 19)  # rows, scout, check, show, instruction tables, reference


def extract(path):
    raw = path.read_bytes()
    if len(raw) < 192 or not raw.startswith(b'\x7fELF'):
        raise ValueError('Expected the Linux Canary command from tools/make.sh')
    at, = struct.unpack_from('<Q', raw, 184)
    if at > len(raw) - 4 or struct.unpack_from('<I', raw, at)[0] != 21:
        raise ValueError('Unexpected archive')
    at += 4
    result = bytearray(b'TBCN01')
    for index in range(21):
        size, = struct.unpack_from('<I', raw, at)
        end = at + 4 + size
        if not size or end > len(raw):
            raise ValueError('Missing or short part')
        if index in INDEXES:
            if index < 18 and raw[at+4:at+8] != b'HB03':
                raise ValueError('Expected a portable Humboldt program')
            result.extend(raw[at:end])
        at = end
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', nargs='?', type=Path, default=ROOT / 'canary.made')
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    data = extract(args.command)
    print(sha256(data).hexdigest(), len(data), 'bytes')
    if args.write:
        PACK.write_bytes(data)
    elif PACK.read_bytes() != data:
        raise SystemExit('Canary pack differs from the host build')
