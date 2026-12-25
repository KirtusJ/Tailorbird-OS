#!/usr/bin/env python3
"""Four things that programs/files.txt has to refuse or clean up, tried with its own functions on a small disk in memory, without the rest of the
system: a folder whose new name makes the table longer than its place; the end of the last block of a file that came in pieces; a file that came in
pieces for a place where a folder is by now; a size that no disk has. usage: shelf_alone.py HUMBOLDT [FILES.txt]"""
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
replace('main', r'''fn main(what) {
    s = list(39)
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
fn text(n) { if n < 10 { b = bytes(1) b[0] = '0' + n return b } return join(text(n / 10), text(n % 10)) }
fn join3_(a, b, c) { return join(join(a, b), c) }
''')
s = s.replace('sheet(', 'bytes(').replace('host(5, 26, STICKS)', '0').replace('host(0)', '1')
WANT = {'names': r'made 1, renamed 0, table 1, whole 5500, there after a start 5505', 'end': 'done 1, bytes of others behind its end 0', 'folder': 'done 0, still a folder 1', 'size': 'taken 0'}; bad = 0
with tempfile.TemporaryDirectory() as d:
    for f in os.listdir('lib'): open(d + '/' + f, 'w').write(open('lib/' + f).read())
    open(d + '/t_.txt', 'w').write(s); P = {k: subprocess.Popen([H, 'run', d + '/t_.txt', '=' + k, '--allow', 'log', '--allow', 'time', '--allow', 'functions', '--steps', '1000000000000', '--memory', '2000000000'], stdout=subprocess.PIPE, stderr=subprocess.PIPE) for k in WANT}
    for k, w in WANT.items():
        o, e = P[k].communicate(); o = o.decode().strip(); ok = o == w and P[k].returncode == 0; bad += not ok; print('good ' if ok else 'WRONG', k + ':', o or e.decode()[-300:].strip())
print(f'{bad} wrong'); sys.exit(bool(bad))
