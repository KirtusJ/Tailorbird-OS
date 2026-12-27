"""Is lib/zone.txt right? Every place in assets/zones.txt, at 40 moments each and around every change from 2027 to 2036, against Python's zoneinfo
(another reader, of the whole file and not only of its last line).      python3 tests/zones.py HUMBOLDT"""
import datetime as D, os, random, subprocess, sys, tempfile, zoneinfo
H = os.path.abspath(sys.argv[1]); R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ids = {}
for l in open('/usr/share/zoneinfo/zone.tab'):
    if l[0] != '#':
        i = l.rstrip('\n').split('\t')[2]; q = i.split('/'); ids[q[-1].replace('_', ' ') + (', ' + q[1].replace('_', ' ') if len(q) > 2 else '')] = i
rnd = random.Random(7); U = D.timezone.utc; ask = []; want = []
for l in open(R + '/assets/zones.txt', encoding='utf8'):
    if l[0] == '#': continue
    city, _, _, rule, more = l.rstrip('\n').split('|'); z = zoneinfo.ZoneInfo(ids[city])
    off = lambda t: int(z.utcoffset(D.datetime.fromtimestamp(t, U).astimezone(z)).total_seconds() // 60) if 0 else int(D.datetime.fromtimestamp(t, U).astimezone(z).utcoffset().total_seconds() // 60)
    T = [rnd.randrange(1798761600, 2114380800) for _ in range(40)]
    T += [1798761601, 1801846120, 1805000400]
    if ',' in rule or more:
        for y in range(2027, 2036):
            a = int(D.datetime(y, 1, 1, tzinfo=U).timestamp())
            for d in range(0, 365):
                if off(a + d * 86400) != off(a + d * 86400 + 86400):
                    lo, hi = a + d * 86400, a + d * 86400 + 86400
                    while hi - lo > 1: m = (lo + hi) // 2; lo, hi = (m, hi) if off(m) == off(lo) else (lo, m)
                    T += [hi - 1, hi, hi + 3599, hi - 3600]
    for t in T: ask.append(f'{rule}|{more}~{t}000'); want.append((city, t, off(t)))
with tempfile.TemporaryDirectory() as d:
    p = d + '/p.txt'
    open(p, 'w').write('use os, zone\nfn main(d) {\n at = 0\n while at < len(d) { e = find(d, 10, at) l = d[at : e] i = find(l, 126, 0) put(decimal(zone_at(l[0 : i], number(l[i + 1 : len(l)])))) put(10) at = e + 1 }\n}\n')
    for n in ('os', 'zone', 'words'): os.symlink(f'{R}/lib/{n}.txt', f'{d}/{n}.txt')
    open(d + '/in', 'w').write('\n'.join(ask) + '\n')
    o = subprocess.run([H, 'run', p, d + '/in', '--steps', '100000000000'], capture_output=True, text=True)
got = o.stdout.split(); wrong = [(w, g) for w, g in zip(want, got) if str(w[2]) != g]
if len(got) != len(want): sys.exit('no answer: ' + o.stdout[-300:] + o.stderr[-500:])
for w, g in wrong[:12]: print(*w, 'and not', g)
by = {w[0] for w, _ in wrong}
print(len(want), 'moments in', len({w[0] for w in want}), 'places,', len(wrong), 'wrong', sorted(by)[:20])
sys.exit(bool(wrong))
