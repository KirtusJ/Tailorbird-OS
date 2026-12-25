#!/usr/bin/env python3
"""What the checkweighman remembers of a yes. The functions are taken out of programs/weigh.txt and run alone; what should come out says a list of
pairs in Python that knows nothing of lines. usage: allowed.py HUMBOLDT [ROUNDS]"""
import os, random, re, subprocess, sys, tempfile
os.chdir(os.path.dirname(os.path.abspath(__file__)) + '/..'); H = os.path.abspath(sys.argv[1]); N = int(sys.argv[2]) if len(sys.argv) > 2 else 3000
s = open('programs/weigh.txt').read(); NEED = ['wrong_name', 'line_of_may', 'was_allowed', 'rounded', 'single_line', 'plain_path', 'has_line', 'in_folder']
def take(n):
    i = s.find('\nfn ' + n + '(') + 1; e = s.find('\n', i)
    if not i: sys.exit('there is no function ' + n)
    return s[i:e + 1] if s[e - 1] == '}' else s[i:s.index('\n}\n', i) + 3]
MAIN = r'''use words, stall
const R_ALLOWED = 9
fn main(d) {
    r = list(10)
    r[R_ALLOWED] = ""
    at = 0
    while at < len(d) {
        c = d[at]
        w = d[at + 1]
        b = d[at + 2] | d[at + 3] << 8 | d[at + 4] << 16 | d[at + 5] << 24
        n = d[at + 6]
        a = d[at + 7 : at + 7 + n]
        at += 7 + n
        if c == 'n' { r[R_ALLOWED] = "" continue }
        if w == W_CONNECT { b = rounded(b) }
        if kind(wrong_name(w, a)) == 2 { put("-") continue }
        if c == '?' { if was_allowed(r, w, a, b) { put("1") } else { put("0") } continue }
        l = line_of_may(w, a, b)
        if c == '2' { l = join("all ", l, "/") }
        r[R_ALLOWED] = join(r[R_ALLOWED], l, "\n")
    }
}
'''
r = random.Random(1); LOOK, NET = 13, 4; data = b''; want = ''; said = []
def ok(w, a): return 0 < len(a) <= 250 and all(x >= 32 and x != 127 for x in a) and (w == NET or a == b'/' or a[:1] == b'/' and not a.startswith(b'/secret') and all(x not in (b'', b'.', b'..') for x in a[1:].split(b'/')))
def round_(n):
    k = 32768
    while k < n and k < 1 << 26: k *= 2
    return k
for _ in range(N):
    data += b'n\0\0\0\0\0\0'; yes = []
    P = [b'/notes', b'/notes/a', b'/notes/a/b', b'/notesx', b'/n', b'/', b'/notes/ a', b'/notes/a\nread /', b'/notes/a\nlist /x/', b'/x', b'/notes//a', b'/./notes', b'/notes/..', b'/secret/x', b'/notes/\x7f', b'notes', b'/notes/.b', b'/x/y']; C = [b'a:80', b'a:80\nread /', b'a:8', b'b.example:443', b'a:80 32768', b'']
    for _ in range(r.randrange(2, 9)):
        w = r.choice([LOOK, LOOK, NET]); a = r.choice(P if w == LOOK else C); much = r.choice([1, 2]) if w == LOOK else r.choice([0, 100, 32768, 32769, 70000, 1 << 26]); how = r.choice('12???')
        if how == '2' and (w == NET or len(a) < 2): how = '1'
        said.append((len(want), len(data), how, w, a, much)); data += how.encode() + bytes([w]) + much.to_bytes(4, 'little') + bytes([len(a)]) + a
        if not ok(w, a): want += '-'; continue
        if how != '?': yes.append((w, a, much, how == '2')); continue
        # a yes counts for the same thing; with "all" for what lies in it; reading everything in a folder means its names too
        def counts(y):
            if y[0] != w: return False
            if w == NET: return y[1] == a and round_(much) <= round_(y[2])
            return (y[1] == a or y[3] and a.startswith(y[1] + b'/')) and (y[2] == much or y[2] == 1 and much == 2 and y[3])
        want += '1' if any(counts(y) for y in yes) else '0'
with tempfile.TemporaryDirectory() as d:
    for f in os.listdir('lib'): open(d + '/' + f, 'w').write(open('lib/' + f).read())
    open(d + '/t_.txt', 'w').write(MAIN + ''.join(take(n) for n in NEED)); open(d + '/in', 'wb').write(data)
    p = subprocess.run([H, 'run', d + '/t_.txt', d + '/in', '--steps', '100000000000', '--memory', '1000000000'], capture_output=True)
got = p.stdout.decode('latin1').strip()
if got != want: i = next((i for i in range(min(len(got), len(want))) if got[i] != want[i]), min(len(got), len(want))); print('WRONG:', got[i:i + 1], 'and not', want[i:i + 1], p.stderr.decode()[-300:]); start = max(n for n in [data.rfind(b'n\0\0\0\0\0\0', 0, x[1]) for x in said if x[0] <= i]); [print('  ', *x[2:]) for x in said if x[0] <= i and x[1] > start]; sys.exit(1)
print(f'{len(want)} names and questions, {want.count("1")} allowed, {want.count("-")} no names: as they should be')
