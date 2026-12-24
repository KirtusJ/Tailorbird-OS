#!/usr/bin/env python3
"""The course of a piece of work (engine/course.txt) against a second reading of it, and against what must never happen. Every state that can be
reached with small numbers at the beginning is tried with every event, and besides that long random courses. course.py CANARY"""
import ctypes, itertools, os, random, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); C = sys.argv[1]; d = tempfile.mkdtemp(); TEXT = os.environ.get('COURSE', ROOT + '/engine/course.txt')
subprocess.run([C, 'make', TEXT, '-o', d + '/c.canary'], check=True, stdout=subprocess.DEVNULL); subprocess.run([C, 'object', d + '/c.canary', '-o', d + '/c.o'], check=True); subprocess.run(['gcc', '-shared', '-o', d + '/c.so', d + '/c.o'], check=True)
lib = ctypes.CDLL(d + '/c.so'); lib.course.restype = ctypes.c_uint64; S = ctypes.c_uint64 * 16; E = ctypes.c_uint64 * 4
def real(s, e): a = S(*s); r = lib.course(a, E(*e)); return tuple(a), r
ACTS = ['', 'ask', 'repair', 'improve', 'go on', 'look', 'try', 'criticise', 'weigh', 'tell', 'tools', 'back', 'make', 'done', 'failed', 'stopped']
N = {n: i for i, n in enumerate(ACTS)}; PHASE, TRIES, ROUNDS, USES, WORDS, SORT, GOOD, NEW, CRITIC, WHERE, ASKS, WHY, PEOPLE = range(13)
# ---- The second reading, written from the description and not from the rows
class Work:
    def __init__(w, s): w.s = list(s)
    def to(w, a): w.s[PHASE] = N[a]; return N[a]
    def give_up(w, why):
        w.s[WHY] = why
        if w.s[GOOD]: w.s[GOOD] = w.s[ROUNDS] = 0; w.s[NEW] = 1; return w.to('back')
        return w.to('failed')
    def question(w, a):
        if w.s[WORDS] < 500: return w.give_up(2)
        w.s[ASKS] += 1; w.s[NEW] = 0; return w.to(a)
    def fault(w):
        if w.s[WHERE] == 1 and w.s[TRIES]: w.s[TRIES] -= 1; return w.question('repair')
        return w.give_up(3)
    def fine(w):
        if w.s[WHERE] == 1 and w.s[ROUNDS] and w.s[WORDS] >= 1500: w.s[ROUNDS] -= 1; w.s[GOOD] = 1; return w.question('improve')
        return w.to('weigh')
    def ran(w):
        w.s[NEW] = 1
        if w.s[WHERE] == 1 and w.s[CRITIC] and w.s[WORDS] >= 500: w.s[CRITIC] -= 1; w.s[ASKS] += 1; return w.to('criticise')
        return w.fine()
    def event(w, e):
        k, a, b, c = e; s = w.s; now = ACTS[s[PHASE]]; cost = lambda: s.__setitem__(WORDS, max(0, s[WORDS] - b))
        if k == 9: return w.to('stopped') if 0 < s[PHASE] < N['done'] else 0
        if k == 1:
            if now or a not in (1, 2, 3): return 0
            s[:] = [0, b & 255, b >> 8 & 255, b >> 16 & 255, c, 0, 0, 0, b >> 24 & 255, a, 0, 0, b >> 32 & 255] + s[13:]; return w.question('ask') if a == 1 else w.to('make')
        if now in ('ask', 'repair', 'improve', 'go on') and k in (2, 3):
            cost()
            if k == 3: return w.give_up(1)
            if a & 2:
                if not s[USES]: return w.give_up(5)
                s[USES] -= 1; return w.to('tools')
            if s[GOOD] and (a & 8 or not a & 1 and a & 4 or a & 1 and c == 7):
                if a & 1 and not a & 8: s[SORT] = 7
                s[GOOD] = s[ROUNDS] = 0; s[NEW] = 1; return w.to('back')
            if a & 8: return w.fault()
            if a & 1 and c != 7:
                s[SORT] = c
                if not 1 <= c <= 8: return w.fault()
                return w.to('look')
            if a & 5: s[SORT] = 7; return w.to('tell')
            return w.fault()
        if now == 'look' and k == 4: return (w.to('try') if s[SORT] <= 2 else w.ran()) if a == 1 else w.fault()
        if now == 'try' and k == 5: return w.ran() if a == 1 else w.fault()
        if now == 'criticise' and k in (3, 6):
            if k == 6: cost()
            return w.fault() if k == 6 and a == 1 else w.fine()
        if now == 'weigh' and k == 7:
            if a == 1: return w.to('done')
            s[WHY] = 4; return w.to('failed')
        if now == 'tell' and k == 7: return w.to('done')
        if now == 'tools' and k == 8: return w.question('go on')
        if now == 'back' and k == 4: return w.to('weigh')
        if now == 'make' and k == 2:
            if a & 1 and 1 <= c <= 8: s[SORT] = c; return w.to('look')
            return w.give_up(6)
        return 0
tried = 0
def step(s, e):
    global tried; tried += 1
    got = real(s, e); w = Work(s); r = w.event(e); want = (tuple(w.s), r) if r else (tuple(s), 0)
    if got != want: sys.exit(f'WRONG: {dict(zip(range(16), s))} and {e}: {got} and not {want}')
    return got
EVENTS = [(1, w, l, 2000) for w in (0, 1, 4) for l in (0,)] + [(2, a, b, c) for a in range(16) for b in (0, 700, 5000) for c in (0, 1, 3, 7, 8, 9)] + [(3, 0, b, 0) for b in (0, 600)] + [(4, a, 0, 0) for a in (0, 1, 2)] + [(5, a, 0, 0) for a in (0, 1)] + [(6, a, b, 0) for a in (0, 1) for b in (0, 400)] + [(7, a, 0, 0) for a in (0, 1)] + [(8, 1, 0, 0), (9, 0, 0, 0), (0, 0, 0, 0), (10, 1, 1, 1), (1 << 63, 1, 1, 1)]
seen = {}; todo = []
for w, t, r, u, c, words in itertools.product((1, 2, 3), (0, 1, 2), (0, 1, 2), (0, 1, 2), (0, 1), (0, 499, 500, 1499, 2100)):
    s, act = step((0,) * 16, (1, w, t | r << 8 | u << 16 | c << 24 | 3 << 32, words)); todo.append((s, act))
ends = {}; acts = set()
# What was looked at and tried is remembered beside the state: 0 nothing, 1 looked at, 2 tried too (or nothing to try). `kept`: the same of the earlier one
todo = [(s, act, 0, 0) for s, act in todo]
while todo:
    s, act, ready, kept = todo.pop()
    if (s, ready, kept) in seen: continue
    seen[s, ready, kept] = 1; acts.add(act)
    assert act == s[PHASE] and s[ASKS] <= 1 + 2 + 2 + 2 + 1 + 2, 'more questions than were agreed'
    if act == N['weigh']: assert ready == 2, f'something is weighed that was not looked at and tried: {s}'
    if act >= N['done']:
        for e in EVENTS: n, a = step(s, e); assert (n, a) == (s, 0), 'something happens after the end'
        continue
    for e in EVENTS:
        n, a = step(s, e)
        if a == 0: assert n == s; continue
        q, k = ready, kept
        if s[PHASE] == N['look'] and e[0] == 4 and e[1] == 1: q = 1 if s[SORT] <= 2 else 2
        if s[PHASE] == N['try'] and e[0] == 5 and e[1] == 1: q = 2
        if a in (N['ask'], N['repair'], N['go on'], N['improve']):
            if a == N['improve']: k = q
            q = 0
        if a in (N['look'],): q = 0
        if a == N['back']: q = k; assert k == 2, 'the earlier one never worked'
        todo.append((n, a, q, k))
assert acts == set(range(1, 16)), sorted(set(range(1, 16)) - acts)
# Long ones, with large numbers. Each has to end after as many steps as its beginning allows
r = random.Random(1); longest = 0
for _ in range(20000):
    lim = [r.randrange(1, 4), r.randrange(256), r.randrange(256), r.randrange(256), r.randrange(256), r.choice([10 ** 6, 10 ** 9, 1 << 64 - 1])]
    s, a = step((0,) * 16, (1, lim[0], lim[1] | lim[2] << 8 | lim[3] << 16 | lim[4] << 24, lim[5] & (1 << 64) - 1)); n = 0
    good = r.random()
    while a < N['done']:
        k = {1: 2, 2: 2, 3: 2, 4: 2, 5: 4, 6: 5, 7: 6, 8: 7, 9: 7, 10: 8, 11: 4, 12: 2}[a]; e = (k, r.choice([1, 2, 1, 2, 4, 8, 3]) if k == 2 else int(r.random() < good), r.randrange(300), r.choice([1, 2, 3, 4, 5, 6, 8]))
        s, a = step(s, e); n += 1
        if a == 0: s, a = step(s, (9, 0, 0, 0))
        assert n <= 5 * (sum(lim[1:5]) + 2), 'it does not come to an end'
    longest = max(longest, n)
print(f'{len(seen)} states and {tried} steps as the second reading says. The longest course had {longest} steps')
