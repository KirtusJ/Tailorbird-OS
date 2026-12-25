#!/usr/bin/env python3
"""Checks a journal that was written into a file ("Write it into a file", or journal FILE without a desk), with nothing from this system: is each line JSON,
does its entry say what the line says, and is each checksum the SHA-256 of the 32 bytes at the end of the entry before and the first 96 of this one?
journal_check.py FILE"""
import hashlib, json, sys
def check(text):
    last = None; wrong = []; n = 0
    for l in text.splitlines():
        e = json.loads(l); r = bytes.fromhex(e['raw']); n += 1; w = [int.from_bytes(r[i * 8:i * 8 + 8], 'little') for i in range(8)]
        if len(r) != 128 or (w[0], w[2], w[3] & 255, w[4] & 255) != (e['entry'], e['kind'], e['stall'], e['process']): wrong.append((e['entry'], 'the line does not say what the entry says'))
        if last is not None and w[0] != last[0] + 1: wrong.append((w[0], 'one is missing before it'))
        if (last is not None or w[0] == 1) and hashlib.sha256((last[1] if last else bytes(32)) + r[:96]).digest() != r[96:]: wrong.append((w[0], 'its checksum does not fit'))
        last = w[0], r[96:]
    return n, wrong
if __name__ == '__main__': n, w = check(open(sys.argv[1]).read()); print(f'{n} entries, {len(w)} wrong', *w[:20], sep='\n'); sys.exit(bool(w or not n))
