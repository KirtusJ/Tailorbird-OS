#!/usr/bin/env python3
"""The file system with the parts that touch the disk replaced: usage: make.py ../../programs/files.txt OUT.txt
With SOME=1 every file is read in uneven parts, as programs do that cannot hold all of it (SOME in lib/files.txt)"""
import os, re, sys
s = open(sys.argv[1]).read()
def replace(name, body):
    global s
    m = re.search(r'^fn ' + name + r'\(.*?^}\n', s, re.S | re.M)
    assert m, name
    s = s[:m.start()] + body + s[m.end():]
replace('blocks', '''fn blocks(s, how, at, from) {
    n = at >> 40
    at = at & 0xffffffffff
    if at + n > s[S_BLOCKS] { return 0 }
    if how == READ { paste(s[S_BUFFER], from, host(5, 101, at, n)) return 1 }
    return kind(host(5, 102, at, s[S_BUFFER][from : from + n * BLOCK])) == 1
}
''')
replace('safe', 'fn safe(s) { return kind(host(5, 103)) == 1 }\n')
replace('look', '''fn look(s) {
    s[S_DISK] = 0
    s[S_BUFFER] = bytes(1 << 20)
    s[S_BLOCKS] = host(5, 104)
    if not open_shelf(s) { log("not opened") bytes(0 - s[S_BLOCKS]) }
}
''')
if os.environ.get('SOME'): replace('load', '''fn load(s, i) {
    if get2(s[S_ITEMS], i * ITEM + I_KIND) != A_FILE { return nil }
    n = get8(s[S_ITEMS], i * ITEM + I_SIZE)
    d = bytes(n)
    at = 0
    k = 1
    while at < n { p = some_of(s, i, at, k) if kind(p) != 2 { return nil } if len(p) == 0 { return nil } paste(d, at, p) at += len(p) k = (k * 7919 + at) % 2300000 + 1 }
    return d
}
''')
s = s.replace('sheet(', 'bytes(').replace('host(5, 26, STICKS)', '0 == 1')
open(sys.argv[2], 'w').write(s)
