#!/usr/bin/env python3
"""Exercise CREATE_ONLY through the real Files dispatcher on a disposable RAM disk.

Run HUMBOLDT=/path/to/humboldt python3 tests/printpdf/create.py. Only startup,
hardware access, the clock and reply transport are adapted. As in shelf_alone.py,
a portable CRC loop replaces the guest's accelerated version.
"""
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
H = os.environ.get("HUMBOLDT", str(ROOT.parent / "humboldt" / "humboldt"))

CASES = r'''
    s[S_PARTS] = "\0"
    s[S_DISK] = 0
    s[S_BLOCKS] = 2048
    s[S_BUFFER] = bytes(1 << 20)
    s[S_MEMORY] = bytes(s[S_BLOCKS] * BLOCK)
    s[62] = 0
    fresh(s)
    if s[S_BAD] or CREATE_ONLY != 16 { stop("fixture setup") }
    name = "/notes/letter.pdf"
    # Both senders picked the same unused name before either request arrived.
    one_order(s, request_(1, CREATE_ONLY, name, name))
    one_order(s, request_(2, CREATE_ONLY, name, name))
    if s[S_AN] != 1 or s[S_RN] != 1 { stop("same batch") }
    put("flush\n")
    settle(s)
    check_(s, name, "1")

    # After a remount, the same name (including normalized spellings) is taken.
    seq = s[S_SEQ]
    one_order(s, request_(3, CREATE_ONLY, name, name))
    one_order(s, request_(4, CREATE_ONLY, "/notes/./letter.pdf", name))
    one_order(s, request_(5, CREATE_ONLY, "/notes", "/notes"))
    one_order(s, request_(6, CREATE_ONLY, "/disks/stick/copy.pdf", "/disks"))
    one_order(s, request_(7, CREATE_ONLY, "/system/copy.pdf", "/system"))
    # The read grant covers /notes but the write grant only covers name.
    one_order(s, request_(8, CREATE_ONLY, "/notes/other.pdf", name))
    # The name reserved by an unfinished multi-piece write is occupied too.
    incoming = "/notes/incoming.pdf"
    owner = bytes(8)
    set8(owner, 0, 14)
    if kind(coming(s, owner, incoming, 5000)) != 1 { stop("reservation") }
    one_order(s, request_(9, CREATE_ONLY, incoming, incoming))
    if kind(s[S_BIG]) != 3 or s[S_BIG][1] != incoming { stop("lost reservation") }
    given_up(s)
    if s[S_SEQ] != seq or s[S_AN] != 0 { stop("refused write changed shelf") }
    if load(s, find_item(s, name)) != "1" { stop("lost original") }

    # The original write operation still replaces the selected document.
    one_order(s, request_(10, 2, name, name))
    settle(s)
    check_(s, name, "10")

    # Refuse the data write, journal write and final flush separately.
    # A failed flush does not promise absence on restart. Never report success.
    for k in 1 .. 4 {
        s[62] = k
        path = join("/notes/new", decimal(k))
        one_order(s, request_(10 + k, CREATE_ONLY, path, path))
        if s[S_AN] != 1 { stop("expected pending write") }
        settle(s)
        if not s[S_BAD] { stop("failure not latched") }
        s[62] = 0
        check_(s, name, "10")
        if k < 3 and find_item(s, path) >= 0 { stop("incomplete file after restart") }
    }
    return 0
}
fn check_(s, name, wanted) {
    emptied(s)
    if not open_shelf(s) or s[S_BAD] { stop("remount") }
    i = find_item(s, name)
    if i < 0 or load(s, i) != wanted { stop("wrong contents on remount") }
}
fn request_(id, op, name, grant) {
    d = decimal(id)
    m = bytes(224 + len(name) + len(d))
    set8(m, 0, id)
    set8(m, 8, op)
    set8(m, 16, 224 | len(name) << 32)
    set8(m, 24, 224 + len(name) | len(d) << 32)
    m[40] = 2 m[41] = 2
    set8(m, 48, 96)
    paste(m, 96, "/notes")
    paste(m, 160, grant)
    paste(m, 224, name)
    paste(m, 224 + len(name), d)
    return m
}
fn report_(id, v) {
    if kind(v) == 0 { put(decimal(id), "-\n") return 0 }
    if kind(v) != 1 or v != 1 { stop("unexpected Files reply") }
    put(decimal(id), "+\n")
    return 0
}
'''

BLOCKS = '''fn blocks(s, how, at, from) {
    n = at >> 40
    at = at & 0xffffffffff
    if at + n > s[S_BLOCKS] { stop("outside test disk") }
    mem = s[S_MEMORY]
    if how == READ { paste(s[S_BUFFER], from, mem[at * BLOCK : (at + n) * BLOCK]) return 1 }
    if s[62] == 1 and at >= TABLES { return 0 }
    if s[62] == 2 and at >= 2 and at < TABLES { return 0 }
    paste(mem, at * BLOCK, s[S_BUFFER][from : from + n * BLOCK])
    return 1
}
'''


def fixture():
    src = (ROOT / "programs/files.txt").read_text()
    begin = src.index("    s[S_PARTS] = host(5, 13)")
    end = src.index("\n}", begin) + 2
    src = src[:begin] + CASES + src[end:]
    src = re.sub(r"(fn main\(\) \{\s+s = list\()\d+", r"\g<1>64", src)
    for name, body in {
        "blocks": BLOCKS,
        "safe": "fn safe(s) { return s[62] != 3 }",
        "some_id": 'fn some_id() { return "0123456789abcdef" }',
        "crc_more": ("fn crc_more(t, c, b) { for i in 0 .. len(b) { "
                     "c = get4(t, ((c ^ b[i]) & 255) * 4) ^ c >> 8 } return c }"),
    }.items():
        start = src.index("fn " + name + "(")
        end = src.index("\n", start)
        if not src[start:end].endswith("}"):
            end = src.index("\n}", end) + 2
        src = src[:start] + body + src[end:]
    return (src.replace("sheet(", "bytes(").replace("host(0)", "1")
            .replace("host(5, 3, get8(a, i * 8), ok)", "report_(get8(a, i * 8), ok)"))


def main():
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        for path in (ROOT / "lib").glob("*.txt"):
            shutil.copyfile(path, work / path.name)
        api = work / "os.txt"
        api.write_text(api.read_text().replace("host(5, 3, get8(m, 0), v)", "report_(get8(m, 0), v)"))
        path = work / "cases.txt"
        path.write_text(fixture())
        result = subprocess.run([H, "run", path, "--allow", "log", "--allow", "time",
                                 "--allow", "functions", "--allow", "random",
                                 "--steps", "500000000", "--memory", "160000000"],
                                capture_output=True, text=True, timeout=30)
        expected = "2- flush 1+ 3- 4- 5- 6- 7- 8- 9- 10+ 11- 12- 13-".split()
        if result.returncode or result.stdout.splitlines() != expected:
            raise SystemExit(f"Expected {expected}, got {result.stdout!r}\n{result.stderr}")
        print("CREATE_ONLY passed 13 dispatcher replies and 5 remounts")


if __name__ == "__main__":
    main()
