#!/usr/bin/env python3
"""lib/pieces.txt: calendars against Python's calendar for years between 1600 and 2999, tables against its csv, shapes against their grammar"""
import calendar, csv, io, os, random, re, shutil, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); H = os.environ.get('HUMBOLDT', ROOT + '/../humboldt/humboldt'); random.seed(1)
d = tempfile.mkdtemp(); [shutil.copy(f'{ROOT}/lib/{f}', d) for f in os.listdir(ROOT + '/lib')]; shutil.copy(ROOT + '/tests/programs/pieces.txt', d + '/t.txt')
r = subprocess.run([H, 'make', d + '/t.txt', '--output', d + '/t.hb'], capture_output=True, text=True); assert r.returncode == 0, r
def make(*a): r = subprocess.run([H, 'run', d + '/t.hb', *('=' + x for x in a)], capture_output=True, text=True); assert r.returncode == 0, (a, r); return r.stdout
wrong = 0
for _ in range(400):
    y, m = random.choice([random.randrange(1600, 3000), 1900, 2000, 2024, 2027]), random.randrange(1, 13); p = make('calendar', f'a calendar for {calendar.month_name[m]} {y} please')
    got = [[int(x or 0) for x in re.findall(r'<td>(\d*)</td>', row)] for row in p.split('<tr>')[2:]]
    if got != calendar.monthcalendar(y, m) or f'<h1>{calendar.month_name[m]} {y}</h1>' not in p: wrong += 1; print('wrong', y, m, got)
for w, t in {'a calendar': 'December 2026', 'a calendar for January': 'January 2027', 'calendar next month': 'January', 'calendar for December': 'December 2026'}.items():
    if t not in make('calendar', w): wrong += 1; print('wrong month for', w)
for c in (['name', 'phone', 'birthday'], ['a, b', 'say "x"', 'c'], ['only one']):
    t = list(csv.reader(io.StringIO(make('table', '\n'.join(c) + '\n'))))
    if t[0] != c or len(t) != 4 or any(len(r) not in (len(c), 0) for r in t): wrong += 1; print('wrong table', c, t)
T = 'sun moon house tree mountain boat star heart flower bird'.split()
for _ in range(120):
    w = random.sample(T, random.randrange(1, 6)); p = make('picture', 'a picture with ' + ' and a '.join(w))
    for l in p.strip('\n').split('\n'):
        ok = re.fullmatch(r'#[0-9a-f]{6}( [MLC]( \d+ \d+)+)+ Z|#[0-9a-f]{6} O \d+ \d+ \d+', l) and all(0 <= int(x) <= 1000 for x in re.findall(r'(?<= )\d+', l))
        # no circle of a thing is larger than the crown of a tree: a radius that was moved like a place would be
        ok = ok and (' O ' not in l or int(l.split()[-1]) <= 120)
        if not ok: wrong += 1; print('wrong shape', l)
if make('picture', 'a treetop'): pass
if make('picture', 'a car'): wrong += 1; print('it says it can draw a car')
print('calendars, tables and pictures:', wrong, 'wrong'); open('/tmp/p.icon', 'w').write(make('picture', 'a house and a tree and a bird under the sun by the mountains')); open('/tmp/q.icon', 'w').write(make('picture', 'a boat at night with stars and the moon')); sys.exit(wrong > 0)
