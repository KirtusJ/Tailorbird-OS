#!/usr/bin/env python3
"""Things that programs/files.txt has to refuse or clean up, tried with its own functions on a small disk in memory, without the rest of the
system: a folder whose new name makes the table longer than its place; the end of the last block of a file that came in pieces; a file that came in
pieces for a place where a folder is by now; a size that no disk has, interrupted writes and disk errors. usage: shelf_alone.py HUMBOLDT [FILES.txt]"""
import os, re, subprocess, sys, tempfile
os.chdir(os.path.dirname(os.path.abspath(__file__)) + '/..'); H = os.path.abspath(sys.argv[1]); s = open(sys.argv[2] if len(sys.argv) > 2 else 'programs/files.txt').read()
def replace(name, body):
    global s
    m = re.search(r'^fn ' + name + r'\(.*?(?:^}|\})\n', s, re.S | re.M) if name in ('crc_more', 'some_id') else re.search(r'^fn ' + name + r'\(.*?^}\n', s, re.S | re.M); assert m, name; s = s[:m.start()] + body + s[m.end():]
replace('crc_more', 'fn crc_more(t, c, b) { for i in 0 .. len(b) { c = get4(t, ((c ^ b[i]) & 255) * 4) ^ c >> 8 } return c }\n')
replace('some_id', 'fn some_id() { return "0123456789abcdef" }\n')
replace('look', '''fn look(s) {
    s[S_DISK] = -1
    s[S_BUFFER] = bytes(1 << 20)
    s[S_BLOCKS] = 7000
    s[S_MEMORY] = bytes(7000 * BLOCK)
    fresh(s)
}
''')
# Refuse writes or the barrier on demand. Count every attempted write.
s = s.replace('fn blocks(s, how, at, from) {', 'fn blocks(s, how, at, from) { if how == WRITE { s[63] = s[63] + 1 if s[62] == 1 { return 0 } }')
s = s.replace('fn safe(s) {', 'fn safe(s) { if s[62] == 2 { return 0 }')
replace('main', r'''fn main(what) {
    s = list(64)
    s[62] = 0 s[63] = 0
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
    s[S_BIG] = nil
    s[S_BAD] = 0
    look(s)
    m = bytes(200)
    set8(m, 0, 77)
    if what == "prefix" {
        # A durable prefix must survive cleanup and a second restart.
        if not store(s, "/kept", "confirmed") or not make_safe(s) { return 1 }
        if not store(s, "/lost", "unfinished") or not make_safe(s) { return 2 }
        at = get4(s[S_ITEMS], find_item(s, "/lost") * ITEM + I_RUN)
        paste(s[S_MEMORY], at * BLOCK, bytes(BLOCK))
        for i in 0 .. 2 {
            emptied(s)
            if not open_shelf(s) or s[S_BAD] or s[S_LOG] != 1 { return 3 }
            if find_item(s, "/lost") >= 0 or load(s, find_item(s, "/kept")) != "confirmed" { return 4 }
            if get4(s[S_MEMORY], 3 * BLOCK) != 0 { return 5 }
        }
        put("kept the confirmed prefix twice")
    }
    if what == "cuts" { return cuts(s, "/first") }
    if what == "reuse" { return cuts(s, "/different") }
    if what == "refusal" { return refusal(s, m) }
    if what == "names" {
        # the table has 437 blocks here. 5500 files with short names fit, and with long ones they do not
        ok = 1
        for i in 0 .. 5500 { ok = ok & store(s, join("/a/", text(i)), join("contents of ", text(i))) }
        l = bytes(200) for i in 0 .. 200 { l[i] = 'x' } l[0] = '/'
        r = renamed(s, "/a", l)
        t = table_out(s)
        n = 0
        for i in 0 .. 5500 { k = find_item(s, join("/a/", text(i))) if k < 0 { k = find_item(s, join3_(l, "/", text(i))) } if k >= 0 { if load(s, k) == join("contents of ", text(i)) { n += 1 } } }
        o = 0
        emptied(s)
        if open_shelf(s) { o = s[S_COUNT] }
        put("made ", text(ok), ", renamed ", text(r), ", table ", text(t), ", whole ", text(n), ", there after a start ", text(o))
    }
    if what == "end" {
        d = bytes(1 << 20) for i in 0 .. len(d) { d[i] = 'S' }
        store(s, "/secret/x/key", d) make_safe(s) load(s, find_item(s, "/secret/x/key"))
        coming(s, m, "/big", 5000)
        piece_came(s, m, bytes(5000))
        r = completed(s, m)
        a = get4(s[S_ITEMS], find_item(s, "/big") * ITEM + I_RUN) * BLOCK
        n = 0
        for i in a + 5000 .. a + 8192 { n += s[S_MEMORY][i] != 0 }
        put("done ", text(r), ", bytes of others behind its end ", text(n))
    }
    if what == "folder" {
        folder(s, "/d")
        coming(s, m, "/d/f", 5000)
        piece_came(s, m, bytes(5000))
        folder(s, "/d/f") store(s, "/d/f/child", "here") make_safe(s)
        r = completed(s, m)
        put("done ", text(r), ", still a folder ", text(get2(s[S_ITEMS], find_item(s, "/d/f") * ITEM + I_KIND) == A_FOLDER))
    }
    if what == "size" { put("taken ", text(kind(coming(s, m, "/x", 9223372036854775807)))) }
}
fn restore_block(d, at, b, i) { paste(d, at * BLOCK, b[i * BLOCK : (i + 1) * BLOCK]) }
fn cuts(s, name) {
    # Two journal sectors (one block each) and the two corresponding data blocks.
    # The first attempt must be rejected. Reuse identical payloads under a new
    # name, or repeat the first name so an old second record can match its chain.
    d = s[S_MEMORY]
    start = TABLES + 2 * s[S_ROOM]
    good = 0
    for first in 0 .. 16 {
        if first & 5 == 5 { continue }
        for second in 0 .. 16 {
            paste(d, 2 * BLOCK, bytes(2 * BLOCK))
            paste(d, start * BLOCK, bytes(2 * BLOCK))
            emptied(s)
            if not open_shelf(s) { return 1 }
            if not store(s, "/first", "x") or not store(s, "/ghost", "y") or not make_safe(s) { return 2 }
            for i in 0 .. 2 {
                if first & (1 << i) == 0 { paste(d, (2 + i) * BLOCK, bytes(BLOCK)) }
                if first & (4 << i) == 0 { paste(d, (start + i) * BLOCK, bytes(BLOCK)) }
            }
            emptied(s)
            if not open_shelf(s) or s[S_LOG] != 0 or s[S_BAD] { return 3 }
            log_before = copied_(d[2 * BLOCK : 4 * BLOCK])
            data_before = copied_(d[start * BLOCK : (start + 2) * BLOCK])
            if not store(s, name, "x") or not store(s, "/next", "y") or not make_safe(s) { return 4 }
            for i in 0 .. 2 {
                if second & (1 << i) == 0 { restore_block(d, 2 + i, log_before, i) }
                if second & (4 << i) == 0 { restore_block(d, start + i, data_before, i) }
            }
            emptied(s)
            if not open_shelf(s) or s[S_BAD] { return 5 }
            a = second & 1 != 0 and (first | second) & 4 != 0
            b = a and second & 2 != 0 and (first | second) & 8 != 0
            if (find_item(s, name) >= 0) != a or (find_item(s, "/next") >= 0) != b { continue }
            if find_item(s, "/ghost") >= 0 or (name != "/first" and find_item(s, "/first") >= 0) { continue }
            if a { if load(s, find_item(s, name)) != "x" { return 6 } }
            if b { if load(s, find_item(s, "/next")) != "y" { return 7 } }
            good += 1
        }
    }
    put("correct after two cuts ", text(good), " of 192")
}
fn refusal(s, m) {
    d = s[S_MEMORY]
    start = TABLES + 2 * s[S_ROOM]
    ok = 0
    for mode in 1 .. 3 {
        s[62] = 0
        if not store(s, "/old", "x") or not make_safe(s) { return 1 }
        paste(d, start * BLOCK, bytes(BLOCK))
        emptied(s)
        s[62] = mode
        if not open_shelf(s) { return 2 }
        s[62] = 0
        s[63] = 0
        big = bytes(1 << 20)
        big[0] = 77
        if s[S_BAD] and not store(s, "/big", big) and not store(s, "/small", "abc") and s[63] == 0 and s[S_GN] == 0 { ok += 1 }
        emptied(s)
        if not open_shelf(s) or s[S_BAD] { return 3 }
    }
    s[63] = 0
    emptied(s)
    if not open_shelf(s) or s[63] != 0 { return 4 }
    coming(s, m, "/large", 5000)
    piece_came(s, m, bytes(5000))
    s[62] = 2
    if not completed(s, m) and s[S_BAD] { ok += 1 }
    put("refusals latched ", text(ok), " of 3, clean boot writes 0")
}
fn text(n) { if n < 10 { b = bytes(1) b[0] = '0' + n return b } return join(text(n / 10), text(n % 10)) }
fn join3_(a, b, c) { return join(join(a, b), c) }
''')
s = s.replace('sheet(', 'bytes(').replace('host(5, 26, STICKS)', '0').replace('host(0)', '1')
WANT = {'prefix': 'kept the confirmed prefix twice', 'cuts': 'correct after two cuts 192 of 192', 'reuse': 'correct after two cuts 192 of 192', 'refusal': 'refusals latched 3 of 3, clean boot writes 0', 'names': r'made 1, renamed 0, table 1, whole 5500, there after a start 5505', 'end': 'done 1, bytes of others behind its end 0', 'folder': 'done 0, still a folder 1', 'size': 'taken 0'}; bad = 0
with tempfile.TemporaryDirectory() as d:
    for f in os.listdir('lib'): open(d + '/' + f, 'w').write(open('lib/' + f).read())
    open(d + '/t_.txt', 'w').write(s)
    # The two replay matrices are memory-intensive. Run them one at a time
    # so a busy build host need not keep eight independent shelves resident.
    for k, w in WANT.items():
        p = subprocess.run([H, 'run', d + '/t_.txt', '=' + k, '--allow', 'log',
                            '--allow', 'time', '--allow', 'functions', '--allow', 'random',
                            '--steps', '1000000000000', '--memory', '2000000000'],
                           capture_output=True, text=True)
        o = p.stdout.strip()
        ok = o == w and p.returncode == 0
        bad += not ok
        detail = o or p.stderr[-300:].strip() or f'no output (status {p.returncode})'
        print('good ' if ok else 'WRONG', k + ':', detail)
print(f'{bad} wrong')
sys.exit(bool(bad))
