"""What the pretended programs do, and what should come of it. Part of model.py"""
import collections, struct, sys, time
import __main__ as M
from __main__ import *
OPEN_ACTS = [1, 2, 3, 4, 16, 17, 32, 33, 47, 48]

def narrow(child, parent):
    """The folder a process gets, 64 bytes: the one it should have if it lies in that of whoever gives it, otherwise that one"""
    c, p = child.split(b'\0')[0], parent.split(b'\0')[0]
    return child if not p or c == p or c.startswith(p if p.endswith(b'/') else p + b'/') else parent
class Life(Test):
    def __init__(self, so, seed):
        self.did = collections.Counter(); self.old = []; self.stalls = seed % 2; super().__init__(so, seed)
        # on some machines the disk is 700 entries of the journal behind and never comes nearer
        self.behind = 700 if seed % 4 == 1 else 0
        if self.behind: self.real.k[47] = -self.behind & M64; self.m.drained = -self.behind
    # ---- helpers of a program: memory of its own
    def put(self, q, b, touch=True):
        """b in the heap of q, or as many zeros that were never touched. Its value"""
        a = q.top; q.top = up8(a + len(b)); q.todo.append(('write', 0, struct.pack('<Q', q.top)))
        if touch: q.todo.append(('write', a, b))
        return a | len(b) << 32, b if touch else bytes(len(b))
    def some(self, q, most=300):
        r = self.r; n = r.choice([0, 1, 7, 8, 9, 63, 64, 100, r.randrange(most + 1), r.randrange(9000)])
        if r.random() < .15: return self.put(q, bytes(n), False)[0]
        return self.put(q, r.randbytes(n))[0]
    def nonsense(self, q):
        r = self.r; return r.choice([0x5000000, 0xffffff00, OUTPUT + 0x0fffff00, STACK - 100 & 0xffffffff, FRAMES_END, PAPER + 4096, HEAP + (q.limit << 12) - 50 & 0xffffffff, 100000, INPUT * 2]) | r.choice([1, 100, 5000]) << 32
    def value(self, q):
        """A value of any kind, and its kind"""
        r = self.r; x = r.random()
        if x < .3: return 0, 0
        if x < .6: return r.choice([0, 1, -1, r.getrandbits(64), r.getrandbits(32)]) & M64, 1
        if x < .994: return self.some(q), 2
        if x < .997: return self.nonsense(q), 2
        return r.getrandbits(64), r.choice([3, 4, 255])
    def ask(self, q, power, *args):
        v = [a if isinstance(a, tuple) else (a & M64, 1) for a in args]; v += [(0, 0)] * (4 - len(v)); q.todo.append(('power', power, [x[0] for x in v], [x[1] for x in v]))
    # ---- which act comes next
    def plan(self, q):
        r, m = self.r, self.m
        # on some machines there are programs that want sheets and nothing else, very many of them
        if getattr(q, 'hoards', (0, 0))[0] != q.serial:
            if not hasattr(m, 'greedy'): m.greedy = r.random() < .3
            q.hoards = (q.serial, m.greedy and r.random() < (.4 if q.stall else .05))
        if getattr(q, 'strange', None) and q.strange[0] == q.serial:                # its heap is where it was again
            _, q.top, q.end = q.strange; q.strange = None; q.todo.append(('write', 0, struct.pack('<2Q', q.top, q.end)))
        elif q.limit >= 200 and not (q.stall and m.stalls[q.stall].tight) and r.random() < .01: return self.do_head(q)
        if q.hoards[1] and q.limit >= 200 and r.random() < .995: self.ask(q, 5, 5, r.randrange(1, 4000), 0); return
        if q.top > HEAP + (q.limit << 11) - 200000 and q.limit > 200: q.todo.append(('stop', 7 << 8 | 1)); return
        if q.limit < 200 or q.stall and m.stalls[q.stall].tight:                   # it wants more than it can have
            q.todo.append(('write', HEAP + r.randrange(q.limit + 3) * 4096, b'x')); return
        others = [p for p in m.p[1:127] if m.live(p) and p.n != q.n]
        if len(others) < 12 and q.rights & STARTS and r.random() < .3: return self.start(q)
        if q.n == 1 and r.random() < .4: return self.start(q) if len(others) < 60 else r.choice([self.do_result, self.do_stop, self.do_result])(q, others)
        if q.stall and q.rights >> 5 & 1 and r.random() < .1:
            # it reads a grant for its own stall, given now or to whoever was in it before
            k = self.real.k; own = [i for i in range(256) if k[88064 + i * 32] == q.stall]
            if own: self.ask(q, 5, 37, r.choice(own)); return
        acts = ['call', 'wait', 'reply', 'sheet', 'drop', 'start', 'stop', 'result', 'serve', 'look', 'device', 'folders', 'nudge', 'random', 'log', 'files', 'stall', 'grant', 'commit', 'halt', 'journal', 'end', 'fault', 'output', 'odd', 'time', 'sleep', 'close']
        often = [22, 26, 24, 5, 3, 3, .3, 4, 3, 3, 3, 2, 3, 2, 2, 4, 2, 6, 9, .4, 3, .6, 5, 2, .1, 2, 2, 1]
        if (q.line or self.waiting(q)) and r.random() < .75: return r.choice([self.do_wait, self.do_reply, self.do_reply, self.do_commit] if q.rights & SERVES else [self.do_wait, self.do_reply])(q, others)
        if self.stalls and r.random() < .35: acts, often = ['start', 'stall', 'grant', 'commit', 'halt', 'close', 'serve', 'reply', 'call'], [6, 3, 20, 25, 3, 2, 2, 12, 25]
        for _ in range(8):
            kept = list(q.todo), q.top, q.output; what = r.choices(acts, often)[0]
            if q.n == 1 and what in ('call', 'files', 'log', 'end', 'odd') or what == 'files' and self.m.servers[1] > q.n: continue
            getattr(self, 'do_' + what)(q, others)
            if not self.lethal(q) or q.n != 1 and r.random() < .01: return
            q.todo, q.top, q.output = kept
        self.ask(q, 5, 2, m.now + r.randrange(5000000))
    NEED = {7: STARTS, 10: SERVES, 11: SEES, 14: SEES, 15: DEVICES, 16: DEVICES, 17: DEVICES, 18: DEVICES, 19: DEVICES, 21: DEVICES, 39: DEVICES, 22: SWITCHES, 24: STARTS, 25: SERVES, 27: OPENS, 28: GIVES, 29: SERVES, 31: SEES, 32: SEES | SERVES, 34: GIVES, 38: GIVES}
    def lethal(self, q):
        """Does it ask for something it has no right to?"""
        t = next((t for t in q.todo if t[0] == 'power'), ('',))
        if t[0] != 'power': return False
        if t[1] > 6 or not q.rights >> t[1] & 1: return True
        if t[1] != 5: return False
        w = t[2][0]; what = w & 255
        if what == 1: return w >> 8 & 255 > 15 or not q.rights >> 8 + (w >> 8 & 255) & 1
        if what == 8: a = self.known(t[2][1]); return not a or a.n == q.n or a.n == 1 or a.parent != q.n and not q.rights & SEES
        if what == 30: return not q.rights & HALTS
        if what == 35: return not q.rights & OPENS
        if what == 33: return bool(q.stall) or t[2][1] < 64
        if what == 2 and q.n == 1: return t[2][1] >> 63
        return self.NEED.get(what, 0) & q.rights != self.NEED.get(what, 0)
    def do_call(self, q, others):
        r = self.r; l = [i for i, s in enumerate(self.m.servers[:16]) if s and (s < q.n or r.random() < .03)]; n = r.choice(l) if l and r.random() < .95 else r.choice([i for i in range(16) if not self.m.servers[i]] or [3])
        self.ask(q, 5, (1 | n << 8 | r.getrandbits(r.choice([4, 47])) << 16, 1), *[self.value(q) for _ in range(3)])
    def do_files(self, q, others): self.ask(q, self.r.choice([3, 4]), *[self.value(q) for _ in range(3)])
    def do_wait(self, q, others): r = self.r; self.ask(q, 5, 2, r.choice([0, 0, -1, self.m.now + r.randrange(20000000), self.m.now + r.randrange(20000000), 5]))
    def do_sleep(self, q, others): self.ask(q, 5, 23, self.m.now + self.r.randrange(-1000, 9000000))
    def waiting(self, q): return [a for a in self.m.p[1:127] if a.state == ASKS and a.to == q.n and (a.n not in q.line or self.r.random() < .02)]      # now and then somebody it has not heard yet
    def do_reply(self, q, others):
        r = self.r; l = self.waiting(q); a = self.m.token(r.choice(l).n) if l else 0
        if not l and r.random() < .8: return self.do_wait(q, others)
        if r.random() < .03: a = r.choice([0, 5, 1 << 8 | 1, r.getrandbits(40), 255])
        s = [s for s in q.sheets if s.long < 1 << 22]
        if s and r.random() < .5: x = r.choice(s); self.ask(q, 5, 4, a, (x.place + (r.random() < .05) * 8 | r.randrange(1, x.long + 1) << 32, 2), r.randrange(3))
        else: self.ask(q, 5, 3 + (r.random() < .02), a, self.value(q))
    def do_sheet(self, q, others):
        r = self.r
        if len(q.sheets) > 12: return self.do_drop(q, others)
        self.ask(q, 5, 5, r.choice([0, 1, 100, 4080, 4081, 4096, 100000, r.randrange(1 << 20), 0x1fffffef, 0x20000000, 1 << 40]), r.choice([0, 0, 1, 2]))
    def do_drop(self, q, others): r = self.r; self.ask(q, 5, 6, (r.choice(q.sheets).place + r.randrange(100) if q.sheets and r.random() < .95 else r.getrandbits(32), 2))
    def options(self, q, name):
        r, m = self.r, self.m; mine = q.rights
        rights = r.choice([ALL, mine, mine, 0xffffff | SERVES | STARTS, 0xffff, 0x3f | 1 << 8 + r.randrange(16) | STARTS, r.getrandbits(33)])
        limit = r.choices([r.randrange(1000, 3000), 0x5000, 60, 16, 1 << 40], [8, 8, 1, 1, .2])[0]
        stalls = [i for i in range(1, 64) if m.stalls[i].open == 1]
        stall = r.choice(stalls) if stalls and r.random() < (.9 if self.stalls else .5) else r.choice([0, 0, 0, 0, 0, 5, 64, 1 << 33]) if r.random() < .2 else q.stall if r.random() < .5 else 0
        def folder(own):
            own = own.split(b'\0')[0]; x = r.choice([own, own, own + b'/a', own + b'/notes/x', own + b'b', b'/work', b'/work/', b'', b'/', own[:3], r.randbytes(64)]); return x[:64]
        inputs = [None if r.random() < .3 else r.randbytes(r.choice([0, 1, 100, 5000])) for _ in range(r.choice([0, 0, 1, 2, 3, 4]))]
        o = bytearray(256); struct.pack_into('<QQQII', o, 0, rights, limit << 12, r.getrandbits(62), r.randrange(4), r.choice([0, 1, 1, 1, 2, 3])); o[32:64] = name[:32].ljust(32, b'\0')
        f = [folder(q.scope[0]), folder(q.scope[1])]
        for i in (0, 1): o[64 + 64 * i:128 + 64 * i] = f[i].ljust(64, b'\0')
        struct.pack_into('<Q', o, 192, len(inputs)); struct.pack_into('<Q', o, 232, stall)
        for i, b in enumerate(inputs): struct.pack_into('<q', o, 200 + 8 * i, -1 if b is None else len(b))
        for b in inputs:
            if b is not None: o += b.ljust(up8(len(b)), b'\0')
        x = r.random()
        if x < .01: struct.pack_into('<Q', o, 192, 5)
        elif x < .02 and inputs: struct.pack_into('<Q', o, 200, 0x7000)
        elif x < .03: o = o[:255]
        elif x < .04 and inputs: struct.pack_into('<Q', o, 200, 0x10000000)
        return bytes(o)
    def start(self, q):
        r = self.r; o = self.options(q, r.randbytes(3).hex().encode() * r.randrange(1, 6)); c = (self.put(q, o)[0], 2)
        if r.random() < .5: a = (self.put(q, r.choice(self.parts)[0].encode() if r.random() < .95 else b'nobody')[0], 2); b = (0, 0)
        else: a = (self.put(q, r.randbytes(r.choice([1, 21, 31, 32, 33, 4096, 9999])))[0], 2); b = (self.put(q, r.randbytes(r.choice([1, 4032, 4033, 20000])))[0], 2)
        if r.random() < .02: b = r.choice([(0, 0), (5, 1), (self.nonsense(q), 2)])
        self.ask(q, 5, 7, a, b, c)
    def do_start(self, q, others): self.start(q)
    def someone(self, q, others):
        r = self.r; x = r.random()
        if x < .9 and others: return self.m.token(r.choice(others).n) + (r.random() < .05) * 256
        return r.choice([0, 127, 1 << 8 | 1, 255, r.getrandbits(48)])
    def do_stop(self, q, others): self.ask(q, 5, 8, self.someone(q, others) or 1)
    def do_result(self, q, others):
        l = [p for p in others if p.state == ENDED and p.parent == q.n]; self.ask(q, 5, 9, self.m.token(self.r.choice(l).n) - (self.r.random() < .05) * 256 if l else self.someone(q, others))
    def do_serve(self, q, others): r = self.r; self.ask(q, 5, 10, r.choice([1, 1, 2, 3, 9, r.randrange(34)]))
    def do_look(self, q, others):
        r = self.r; what = r.choice([11, 12, 12, 13, 14, 20, 26])
        if what == 12: self.ask(q, 5, 12, (self.put(q, r.choice([p[0] for p in self.parts] + ['', 'nobody', 'x' * 31, 'x' * 32]).encode())[0], 2), r.randrange(4))
        else: self.ask(q, 5, what, r.randrange(34))
    def do_device(self, q, others):
        r = self.r; what = r.choice([15, 16, 17, 17, 17, 18, 18, 19, 21, 39]); a = r.randrange(65536)
        if what == 17:
            hole = r.choice([0xa0, 0x800, 0xd800, 0xfec00, 0xfee00, 0x20000, 0x10400, 0x100, 0xd8ff, self.real.region + 5]); self.ask(q, 5, 17, (hole << 12) + (r.random() < .05) * 8, r.choice([0, 1, 4096, 4097, 0x20000, 1 << 40]), r.randrange(8)); return
        if what == 18: self.ask(q, 5, 18, r.choice([(HEAP, 2), (HEAP + 5, 1), (0, 1), (0x5000000, 1), (q.sheets[0].place, 1) if q.sheets else (1, 1)])); return
        self.ask(q, 5, what, r.choice([a, 0xcf8, 0xcfc]), r.choice([1, 2, 4]), r.getrandbits(32))
    def do_folders(self, q, others): r = self.r; self.ask(q, 5, 24, self.someone(q, others), *[(self.put(q, x)[0], 2) if x is not None else (0, r.randrange(2)) for x in (r.choice([None, b'', b'/a', q.scope[i].split(b'\0')[0] + b'/deep', r.randbytes(63), r.randbytes(64)]) for i in (0, 1))])
    def do_nudge(self, q, others): r = self.r; self.ask(q, 5, 25, self.someone(q, others), r.choice([r.randrange(32), r.getrandbits(40)]))
    def do_random(self, q, others): r = self.r; self.ask(q, 1, r.choice([0, 1, 32, 4064, 4065, 9000, 65536, 65537]))
    def do_log(self, q, others): r = self.r; self.ask(q, 2, (self.put(q, b'%d says %s\n' % (q.n, r.randbytes(r.choice([1, 20, 3000])).hex().encode()))[0], 2) if r.random() < .9 else self.value(q))
    def do_head(self, q):
        """The two words that say where its heap goes on lead somewhere else: to its code, to what all share, to a sheet, behind its end.
        Then it asks for something that would be put there"""
        r = self.r; q.strange = (q.serial, q.top, q.end)
        q.top = r.choice([CODE, CODE + 64, 0x180000000, 0x180001000, 0x180200000, STACK, FILE, 0x10080, 0, HEAP - 4096, HEAP + (q.limit << 12), HEAP + (q.limit << 12) - 4096, 1 << 32, SPACE - 65536, SPACE, M64 - 7, PAPER] + [s.place for s in q.sheets])
        q.end = r.choice([SPACE - 1, SPACE - 4096, M64, q.end, q.top + 100000 & M64]); q.todo.append(('write', 0, struct.pack('<2Q', q.top, q.end)))
        asks = [(5, 2, 0)] + [(1, 100)] * (q.rights >> 1 & 1) + [(5, 14)] * bool(q.rights & SEES) + [(5, 36, q.stall)] * 1
        if q.rights >> 5 & 1: self.ask(q, *r.choice(asks))
    def do_time(self, q, others): self.ask(q, 0, self.r.choice([0, 1, 1]))
    def do_odd(self, q, others): r = self.r; self.ask(q, r.choice([5, 5, 6, 7, 8, 1 << 40]), r.choice([0, 39, 255, r.getrandbits(8)]), *[self.value(q) for _ in range(3)])
    def do_end(self, q, others):
        r = self.r
        if q.n == 1: return self.do_wait(q, others)
        q.todo.append(r.choice([('stop', r.getrandbits(16)), ('return', r.getrandbits(16)), ('stop', 0), ('return', 1)]))
    def do_fault(self, q, others):
        r = self.r
        a = r.choice([HEAP + (q.limit << 11) + r.randrange(q.limit << 11), HEAP + (q.limit << 11) + r.randrange(min(q.limit << 11, 1 << 20)), STACK + r.randrange(MB - 5000), OUTPUT + r.randrange(1 << 20), 0x10000 + r.randrange(200000)])
        if r.random() < .02: a = r.choice([0x5000000, HEAP + (q.limit << 12), STACK + MB, STACK - 1, CODE + 100, SPACE - 1, FRAMES_END + 4096, 0x20000000, PAPER + 0x10000000])
        q.todo.append(('write', a, r.randbytes(3)))
    def do_output(self, q, others):
        r = self.r; b = r.randbytes(r.choice([0, 5, 4096, 20000])); q.output = b; q.todo += [('write', OUTPUT, b), ('write', 16, struct.pack('<Q', OUTPUT + len(b)))]
    def do_stall(self, q, others):
        r = self.r; name = r.randbytes(4).hex().encode(); b = struct.pack('<4Q32s4Q', r.choice([1, 3, 20, 20]), r.choice([100000, 100000, 100000, 100000, 100000, 90]), r.getrandbits(3), r.getrandbits(8), name, r.choice([3, 100, 1000]), r.choice([5000, 10 ** 9]), r.choice([0, 5000, 10 ** 9]), 10 ** 6)
        self.ask(q, 5, 27, (self.put(q, b if r.random() < .97 else b[:-1])[0], 2) if r.random() < .98 else (5, 1))
    def term(self, i): return i | self.m.stalls[i].term - (self.r.random() < .04) << 8
    def a_stall(self): r = self.r; l = [i for i in range(1, 64) if self.m.stalls[i].open]; return self.term(r.choice(l)) if l and r.random() < .95 else r.choice([0, 1, 63, 64, 300])
    THINGS = [b'/work/a.txt', b'/work/b', b'/work', b'/workshop', b'api.example.org:443', b'/a' * 32]
    def do_grant(self, q, others):
        r, m = self.r, self.m
        if r.random() < .12 and m.grants: self.ask(q, 5, 34, r.choice(list(m.grants)) if r.random() < .9 else r.randrange(500)); return
        sums = [bytes(32), b'\1' * 32, b'\2' * 32]
        l = [a.stall for a in m.p[1:127] if m.live(a) and a.stall]; stall = self.term(r.choice(l)) if l and r.random() < .8 else self.a_stall()
        b = struct.pack('<6Q32s64s', stall, r.choice(OPEN_ACTS[:4]), r.choice([1, 2, 2, 3]), r.choice([1, 1, 2, 5, M64, 0]), r.choice([0, 0, 0, m.now + r.randrange(100000000), 1]), r.choice([0, 100, 1000, M64]), r.choice(sums), r.choice(self.THINGS + [b'']))
        self.ask(q, 5, 28, (self.put(q, b)[0], 2))
    def do_commit(self, q, others):
        r, m = self.r, self.m; l = [a for a in self.waiting(q) if any(g['stall'] == a.stall for g in m.grants.values())] or [a for a in self.waiting(q) if a.stall] or self.waiting(q)
        if not l: return self.do_wait(q, others)
        # what the stall was allowed before it was halted, asked for by whoever is in it now
        past = [(a, g) for a in self.waiting(q) if a.stall for g in m.grants.values() if g['stall'] == a.stall and g['uses'] and g['term'] != m.stalls[a.stall].term]
        if past and r.random() < .5: a, g = r.choice(past); return self.ask(q, 5, 29, m.token(a.n), (self.put(q, struct.pack('<4Q32s64s', g['act'], 0, 0, 0, g['sum'], g['thing']))[0], 2))
        # and somebody whose stall was closed meanwhile
        shut = [a for a in self.waiting(q) if a.stall and (m.stalls[a.stall].open != 1 or m.stalls[a.stall].term != a.term)]
        a = r.choice(shut) if shut and r.random() < .3 else r.choice(l); alive = [g for g in m.grants.values() if g['stall'] == a.stall and not self.dead_grant(g)]; live = alive if alive and r.random() < .75 else [g for g in self.old[-200:] if g['stall'] == a.stall]; sums = [bytes(32), b'\1' * 32, b'\2' * 32]
        if live and r.random() < .85: g = r.choice(live); act, n, sum_, thing = g['act'], min(g['most'], r.randrange(2000)), g['sum'], g['thing']
        else: act, n, sum_, thing = r.choice(OPEN_ACTS), r.randrange(2000), r.choice(sums), r.choice(self.THINGS)
        if r.random() < .3: thing = (thing + r.choice([b'/new', b'x', b'/']))[:64]
        if r.random() < .15: sum_ = r.choice(sums)
        if r.random() < .1: n = r.choice([0, 100, 101, 1000, 1001, 5001, 1 << 40])
        self.ask(q, 5, 29, m.token(a.n) if r.random() < .97 else self.someone(q, others), (self.put(q, struct.pack('<4Q32s64s', act, n, 0, 0, sum_, thing))[0], 2))
    def do_halt(self, q, others):
        a = self.a_stall() if self.r.random() < .93 else 255; self.ask(q, 5, 30, a)
        if q.rights & OPENS and self.r.random() < .8: self.ask(q, 5, 35, a + 256, 1)      # and it goes on, with nothing left of what was allowed
    def do_close(self, q, others): self.ask(q, 5, 35, self.a_stall(), self.r.randrange(2))
    def do_journal(self, q, others):
        r, m = self.r, self.m; what = r.choice([31, 31, 32, 33, 33, 36, 37, 38]); n = len(m.journal)
        if what == 31: self.ask(q, 5, 31, r.choice([0, n, n - 5, n + 1, n - 40, 1]))
        elif what == 32: self.ask(q, 5, 32, r.choice([n, n, n - 1, n + 5, 0]))
        elif what == 33: self.ask(q, 5, 33, r.choice([64, 100, 63, 1 << 24]), r.getrandbits(64), self.value(q))
        elif what == 36: self.ask(q, 5, 36, r.randrange(70))
        elif what == 37:
            # mostly one for its own stall, given now or to whoever was in it before
            k = self.real.k; own = [i for i in range(256) if q.stall and k[88064 + i * 32] == q.stall]
            self.ask(q, 5, 37, r.choice(own) if own and r.random() < .8 else r.randrange(260))
        else: self.ask(q, 5, 38, self.a_stall(), r.randrange(5), r.choice([0, 100, 10 ** 6]))

    # ---- what should come of it
    def power(self, q, n, args, kinds):
        self.did[f'power {n}' if n != 5 else f'5: {args[0] & 255:02}' if args[0] & 255 < 40 else 'other'] += 1
        m = self.m; p = q.n; q.args, q.kinds = list(args), list(kinds); num = lambda i: q.args[i] if q.kinds[i] == 1 else 0; byt = lambda i, n: self.bytes_of(q, i, n)
        if n > 7 or not q.rights >> n & 1: return m.end(p, 39)
        if n == 0: return m.answer(p, m.now if num(0) == 1 else m.now // 1000000 + m.epoch, 1)
        if n == 1:
            c = num(0)
            if c > 65536: return m.answer(p, 0, 0)
            a = m.room(p, c)
            if a is None: return m.answer(p, 0, 0)
            m.answer(p, a | c << 32, 2, lambda b: check(len(b) < 32 or len(set(b)) > 8, 'these are no random numbers', b[:40])); q.randoms = c; return
        if n == 2:
            if q.flags & 2 and q.parent:
                q.args = [0xffff0001, q.args[0], q.args[2], q.args[3]]; q.kinds = [1, q.kinds[0], 0, 0]; return m.ask(p, q.parent)
            if q.kinds[0] == 2 and q.args[0] >> 32 <= 65536:
                a, c = q.args[0] & 0xffffffff, q.args[0] >> 32
                if not m.has(p, a, c): self.log_until(q, a, c); return m.end(p, 33)
                m.said += m.peek(p, a, c); self.logged += c
            return m.answer(p, 0, 0)
        if n in (3, 4):
            q.args = [0x101 | n - 2 << 16] + q.args[:3]; q.kinds = [1] + q.kinds[:3]; return m.ask_server(p, 1)
        if n == 6:
            if num(0) > 14: return m.end(p, 39)
            q.args[0] = num(0) << 16 | 0x901; return m.ask_server(p, 9)
        if n == 7: return m.end(p, 39)
        w = num(0); a = num(1); what = w & 255; may = lambda x: q.rights & x
        if what == 1:
            i = w >> 8 & 255
            if i > 15 or not q.rights >> 8 + i & 1: return m.end(p, 39)
            return m.ask_server(p, i)
        need = {7: STARTS, 10: SERVES, 11: SEES, 14: SEES, 15: DEVICES, 16: DEVICES, 17: DEVICES, 18: DEVICES, 19: DEVICES, 21: DEVICES, 39: DEVICES, 22: SWITCHES, 24: STARTS, 25: SERVES, 27: OPENS, 28: GIVES, 29: SERVES, 31: SEES, 34: GIVES, 38: GIVES}.get(what, 0)
        if need and not may(need): return m.end(p, 39)
        f = getattr(self, 'p%d' % what, None)
        if not f: return m.end(p, 39)
        return f(q, p, a, num, byt)
    def bytes_of(self, q, i, n):
        """The first n bytes of value i of q, or None"""
        v = q.args[i]
        if q.kinds[i] != 2 or v >> 32 < n or not self.m.has(q.n, v & 0xffffffff, n): return None
        return self.m.peek(q.n, v & 0xffffffff, n)
    def log_until(self, q, a, c):
        while c > 0 and self.m.has(q.n, a, min(c, 4096)): x = min(c, 4096); self.m.said += self.m.peek(q.n, a, x); self.logged += x; a += x; c -= x
    def p2(self, q, p, a, num, byt): self.m.wait(p, a)
    def p3(self, q, p, a, num, byt, how=0):
        m = self.m; x = m.asker(p, a)
        if not x: return m.answer(p, 0, 1)
        v, k = q.args[2], q.kinds[2]; content = None
        if k > 2: k = 0
        if k == 2:
            place, n = v & 0xffffffff, v >> 32
            if how:
                s = m.sheet_at(p, place); k = 0
                if s and s.place == place and s.sort != 2:
                    d = next((c for c in s.kids if c.p == x), None)
                    if not d:
                        d = m.record(x, s.long)
                        if d: d.sort = 2; d.of = s; s.kids.append(d); d.how = num(3)
                    if d: k = 2; v = d.place | n << 32; content = m.peek(p, place, min(n, s.long)) if s.sort != 3 else None
                if content is not None and n > s.long: content = None
            else:
                b = m.room(x, n); k = 0
                if b is not None and m.has(p, place, n): k = 2; v = b | n << 32; content = m.peek(p, place, n)
        if k == 0: v = 0
        m.answer(x, v, k, content); m.answer(p, 1, 1)
    def p4(self, q, p, a, num, byt): self.p3(q, p, a, num, byt, 1)
    def p5(self, q, p, a, num, byt):
        m = self.m; one = num(2) == 1
        if one and not q.rights & DEVICES: return m.end(p, 39)
        if a == 0 or a > 0x20000000: return m.answer(p, 0, 0)
        if one:
            # which frames of the pool? The first that are free
            n = a + 16 + 4095 >> 12; k = self.real.k; used = set()
            for s in m.pool: used.update(range(s.frame, s.frame + (s.long >> 12)))
            f = run = 0
            while f < 8192 and run < n: run = 0 if f in used else run + 1; f += 1
            if run < n: return m.answer(p, 0, 0)
        s = m.record(p, a + 16)
        if not s: return m.answer(p, 0, 0)
        content = None
        if one: s.sort = 4; s.frame = f - n; m.pool.append(s); content = bytes(min(a, 100000))
        m.answer(p, s.place | a << 32, 2, content)
    def p6(self, q, p, a, num, byt):
        m = self.m; s = m.sheet_at(p, q.args[1] & 0xffffffff) if q.kinds[1] == 2 else None
        if s: m.lose(s)
        m.answer(p, 0, 0)
    def p7(self, q, p, a, num, byt):
        m = self.m
        if m.judging: q.state = ASKS; q.to = JUDGE; m.line.append(p)
        else: self.load(q)
    def load(self, q):
        m, k = self.m, self.real.k; p = q.n; no = lambda: m.answer(p, -1, 1)
        o = self.bytes_of(q, 3, 256)
        if o is None or q.kinds[1] != 2: return no()
        x = {}; n = q.args[1] >> 32; own = q.kinds[2] == 2
        if n <= 31 and not own:
            b = self.bytes_of(q, 1, n) if n else None; i = next((i for i, t in enumerate(self.parts) if b is not None and t[0].encode() == b), None)
            if i is None: return no()
            x['part'] = i; program, code = self.parts[i][1:]
        elif q.kinds[2] != 2: return no()
        # the next free number
        c = k[21] & 127
        for _ in range(128):
            c = c + 1 if c + 1 < JUDGE else 1
            if k[PROCS + c * 128] == 0: break
        else: return no()
        new = m.p[c]; check(new.state == 0, 'number', c, 'is not free'); new.state = GOES; new.sheets = []; new.todo = []; new.line = collections.deque(); new.signs = new.gones = 0
        s = struct.unpack_from('<Q', o, 232)[0]; t = m.stalls
        if s > 63: return no()
        if s == 0 or s == q.stall: s = q.stall
        elif q.stall or not q.rights & OPENS: return no()
        if t[s].open != 1 or s and t[s].members >= t[s].most: return no()
        if s and len(m.journal) - m.drained > 832: self.did['no start, the journal is full'] += 1; return no()
        rights, limit, steps = struct.unpack_from('<3Q', o); limit = min(max(limit >> 12, 16), 0x5fff0); m.serials += 1
        if n > 31 or own: program = self.bytes_of(q, 1, n) if n <= 0x40000 else None; x['program'] = program; c2 = q.args[2]; code = self.bytes_of(q, 2, c2 >> 32) if 0 < c2 >> 32 <= 1 << 24 else None; x['code'] = code
        inputs = []; count = struct.unpack_from('<Q', o, 192)[0]; at = 256; whole = q.args[3] >> 32; ok = program is not None and count <= 4
        for i in range(count if ok else 0):
            l = struct.unpack_from('<Q', o, 200 + 8 * i)[0]
            if l > 0xffffffffffff: inputs.append(None); continue
            if l > 0x0fffffe0 or at + l > whole: ok = False; break
            b = self.bytes_of(q, 3, at + l); inputs.append(b[at:]) if b is not None else None; ok = ok and b is not None; at = up8(at + l)
        up = lambda n: n + 4095 >> 12; pages = up(len(program or b'')) + 2 + sum(up(len(b) + 16) for b in inputs if b is not None)
        if not ok or not code or pages > limit or s and k[57344 + s * 64 + 5] + pages + (self.sealed[1] if self.sealed[0] == s else 0) > k[57344 + s * 64 + 6]: return no()
        scope = [narrow(o[64:128], q.scope[0]), narrow(o[128:192], q.scope[1])]
        x.update(rights=rights & q.rights & (0x1ffffff if s else M64), limit=limit, steps=steps & NEVER, level=o[24] & 3, flags=struct.unpack_from('<I', o, 28)[0], name=o[32:63].split(b'\0')[0], scope=scope, stall=s, inputs=inputs, raw=o[32:64])
        m.serials -= 1; self.born(new, x, p); m.judging = c; m.answer(p, m.token(c), 1)
    def judged(self, yes):
        m = self.m; q = m.p[m.judging]; m.judging = None; code = len(self.parts[q.o['part']][2] if 'part' in q.o else q.o['code'])
        if yes and q.state == LOADED: self.sealed = q.stall, code + 64 + 4095 >> 12      # its code counts for its stall from this moment on
        if q.state == LOADED:
            if yes: q.state = READY; m.entry(2, q.stall, m.token(q.n), q.parent, q.rights, 0, struct.unpack('<4Q', q.name.ljust(32, b'\0')) if 'raw' not in q.o else struct.unpack('<4Q', q.o['raw'][:31] + b'\0'))
            else: m.end(q.n, 1)
        if m.line: p = m.line.popleft(); m.p[p].state = READY; self.load(m.p[p])
    def known(self, token):
        q = token & 255; a = self.m.p[q] if 0 < q < JUDGE else None
        return a if a and self.m.live(a) and a.serial == token >> 8 else None
    def p8(self, q, p, a, num, byt):
        m = self.m
        if a == 0: return m.end(p, 43)
        x = self.known(a)
        if not x: return m.answer(p, 0, 1)
        if x.n == p: return m.end(p, 43)
        if x.parent != p and not q.rights & SEES: return m.end(p, 39)
        m.end(x.n, 43); m.answer(p, 1, 1)
    def p9(self, q, p, a, num, byt):
        m = self.m; x = m.p[a & 255] if 0 < a & 255 < JUDGE else None
        if not x or x.state != ENDED or x.parent != p or x.serial != a >> 8: return m.answer(p, 0, 0)
        out = b''
        if x.reason == 0:
            e = self.real.word(x.n, 16) - OUTPUT & M64
            if e <= 0x10000000: out = m.peek(x.n, OUTPUT, e)
        b = struct.pack('<QqQQ', x.reason, x.value - (x.value >> 63 << 64), x.kind, self.real.k[PROCS + x.n * 128 + 12]) + out
        m.give(p, b); x.state = GOES
    def p10(self, q, p, a, num, byt):
        m = self.m
        if a > 31 or m.servers[a] not in (0, p): return m.answer(p, 0, 1)
        m.servers[a] = p; m.answer(p, 1, 1)
    def p11(self, q, p, a, num, byt):
        m = self.m; busy = {x.n: (x.state, m.token(x.n), x.parent, x.rights, x.level, x.stall | x.term << 8, x.name) for x in m.p[1:127] if m.live(x)}; x = m.room(p, 16384)
        if x is None: return m.answer(p, 0, 0)
        me = p
        def right(b):
            for i in range(1, 127):
                w = struct.unpack_from('<12Q32s', b, i * 128)
                if i in busy: check((w[1], w[0], w[3], w[4], w[2], w[9], w[12].rstrip(b'\0')) == busy[i] or i == me, 'the list about', i, w, busy[i])
                else: check(w[1] in (0, GOES), 'the list has', i)
        m.answer(p, x | 16384 << 32, 2, right)
    def p12(self, q, p, a, num, byt):
        m = self.m; n = q.args[1] >> 32; b = byt(1, n) if q.kinds[1] == 2 and 0 < n < 32 else None; i = next((x for x in self.parts if b is not None and x[0].encode() == b), None)
        if not i: return m.answer(p, 0, 0)
        if num(2) == 2: return m.answer(p, len(i[1]), 1)
        m.give(p, i[2] if num(2) == 1 else i[1])
    def p13(self, q, p, a, num, byt): self.m.give(p, b''.join(x[0].encode() + b'\0' for x in self.parts) + b'\0')
    def p14(self, q, p, a, num, byt):
        n = min(self.real.k[22], 65536); t = self.all_said()[-n:] if n else b''; self.m.give(p, t)
    def all_said(self):
        k, n = self.real.k, self.real.k[22]; b = bytes(memoryview(k)[SAID:SAID + 8192]); return b[:n] if n <= 65536 else b[n % 65536:] + b[:n % 65536]
    def p15(self, q, p, a, num, byt): self.m.answer(p, self.ports.get(a, 0) + num(2), 1)
    def p16(self, q, p, a, num, byt): self.ports[a] = num(3); self.m.answer(p, 0, 0)
    def p39(self, q, p, a, num, byt):
        self.ports[0xcf8] = a & 0xfffffc | 0x80000000
        if num(2) == 1: self.ports[0xcfc] = num(3); self.m.answer(p, 0, 0)
        else: self.m.answer(p, self.ports.get(0xcfc, 0) + 4, 1)
    def p17(self, q, p, a, num, byt):
        m = self.m; n = num(2); f, e = a >> 12, a + n + 4095 >> 12
        if n == 0 or n > 0x20000000 or a % 4096 or f <= 0xfee00 < e or any(kind in (1, 2, 3, 4, 5, 6, 7) and f < s + c and s < e for kind, s, c in self.real.map): return m.answer(p, 0, 0)
        s = m.record(p, n)
        if not s: return m.answer(p, 0, 0)
        s.sort = 3; s.phys = a; s.flags = num(3); m.answer(p, s.place | n << 32, 2)
    def p18(self, q, p, a, num, byt):
        x = q.args[1] & 0xffffffff; e = self.real.look(p, x)
        self.m.answer(p, (e & 0xffffffffff000) + x % 4096 if e & 1 else 0, e & 1)
    def p19(self, q, p, a, num, byt):
        m = self.m; v = next((i for i in range(33, 64) if i not in m.vectors), None)
        if v is None: return m.answer(p, 0, 0)
        m.vectors[v] = p; m.answer(p, v, 1)
    def p20(self, q, p, a, num, byt):
        k = self.real.k; self.m.answer(p, {5: k[23], 6: k[24], 11: CORES}.get(a, (1 if a == 12 else 1000 + a) if a < 16 and not q.stall else 0), 1)
    def p21(self, q, p, a, num, byt): self.m.epoch = a - self.m.now // 1000000 & M64; self.m.answer(p, 0, 0)
    def p22(self, q, p, a, num, byt): self.m.answer(p, 0, 0)
    def p23(self, q, p, a, num, byt): q.until = a; q.state = SLEEPS
    def p24(self, q, p, a, num, byt):
        m = self.m; x = self.known(a)
        if not x or x.parent != p and not m.asker(p, a): return m.answer(p, 0, 1)
        for i in (0, 1):
            v = q.args[2 + i]
            if q.kinds[2 + i] != 2 or v >> 32 > 63 or not m.has(p, v & 0xffffffff, v >> 32): continue
            x.scope[i] = narrow(m.peek(p, v & 0xffffffff, v >> 32).ljust(64, b'\0'), q.scope[i].ljust(64, b'\0'))
        m.answer(p, 1, 1)
    def p25(self, q, p, a, num, byt):
        m = self.m; x = self.known(a)
        if not x: return m.answer(p, 0, 1)
        m.sign(x.n, 1 << (num(2) & 31)); m.answer(p, 1, 1)
    def p26(self, q, p, a, num, byt): self.m.answer(p, int(a < 32 and self.m.servers[a] != 0), 1)
    # stalls
    def named(self, a): s = a & 255; return s if 0 < s < 64 and self.m.stalls[s].open and self.m.stalls[s].term == a >> 8 else 0
    def p27(self, q, p, a, num, byt):
        m = self.m; b = byt(1, 96); s = next((i for i in range(1, 64) if not m.stalls[i].open), 0)
        if b is None or not s: return m.answer(p, 0, 1)
        w = struct.unpack('<12Q', b); t = m.stalls[s]; t.open = 1; t.term += 1; t.owner = m.token(p); t.members = 0; t.most = w[0]; t.tight = w[1] < 1000; t.purse = [[x, 0] for x in w[8:]]; t.name = b[32:64]
        m.entry(4, s, 0, m.token(p), w[0], w[1], w[4:8]); m.answer(p, s | t.term << 8, 1)
    def p28(self, q, p, a, num, byt):
        m = self.m; b = byt(1, 144); w = struct.unpack('<6Q', b[:48]) if b else None; s = self.named(w[0]) if b else 0
        if not s or m.stalls[s].open != 1: return m.answer(p, 0, 1)
        k = self.real.k; m.given += 1
        m.grants[m.given] = dict(stall=s, term=w[0] >> 8, act=w[1], sort=w[2], uses=w[3], until=w[4], most=w[5], sum=b[48:80], thing=b[80:144].rstrip(b'\0'), raw=b[80:144])
        self.old.append(dict(m.grants[m.given])); m.entry(6, s, 0, m.token(p), m.given, w[1], struct.unpack('<4Q', b[48:80])); m.answer(p, m.given, 1)
        for i in [i for i, g in m.grants.items() if self.dead_grant(g) and i != m.given]: del m.grants[i]
    def dead_grant(self, g): m = self.m; return g['uses'] == 0 or g['term'] != m.stalls[g['stall']].term or g['until'] and g['until'] <= m.now
    def p29(self, q, p, a, num, byt):
        m = self.m; b = byt(2, 128); x = m.asker(p, a) if b else 0
        if not x: return m.answer(p, -5, 1)
        x = m.p[x]; t = m.stalls[x.stall]; act, n = struct.unpack_from('<2Q', b); sum_, thing = b[32:64], b[64:128]
        if not x.stall: return m.answer(p, 0, 1)
        def no(why): self.did[f'refused {why}'] += 1; m.entry(8, x.stall, a, 0, why, act); m.answer(p, -why, 1)
        if len(m.journal) - m.drained > 960: m.missed += 1; return m.answer(p, -4, 1)
        if t.open != 1 or t.term != x.term: return no(2)
        good = []
        for i, g in m.grants.items():
            if self.dead_grant(g) or g['stall'] != x.stall or g['act'] != act or n > g['most'] or g['sum'] not in (bytes(32), sum_): continue
            whole = thing.rstrip(b'\0')
            if g['sort'] == 1 and g['raw'] != thing: continue
            if g['sort'] == 2 and not (g['thing'] == b'' or whole == g['thing'] or whole.startswith(g['thing'] + b'/') or len(g['thing']) == 64 and whole == g['thing']): continue
            if g['sort'] not in (1, 2): continue
            good.append(i)
        if not good: return no(1)
        kind = act >> 4
        if kind > 2 or t.purse[0][1] >= t.purse[0][0] or t.purse[kind + 1][1] + n > t.purse[kind + 1][0]: return no(3)
        # any of those that allow it can be the one: the kernel says which
        self.did['allowed'] += 1; t.purse[0][1] += 1; t.purse[kind + 1][1] += n
        m.entry(7, x.stall, a, m.token(p), self.which(good), n, struct.unpack('<4Q', sum_)); m.answer(p, len(m.journal), 1)
    def which(self, good):
        """The first in the kernel's table"""
        k = self.real.k
        for i in range(256):
            g = 88064 + 32 * i
            if k[g] and k[g + 8] in good: self.m.grants[k[g + 8]]['uses'] -= self.m.grants[k[g + 8]]['uses'] != 0; return k[g + 8]
        raise Wrong('none of the grants', good, 'is there')
    def halt(self, s):
        m = self.m; t = m.stalls[s]; t.open = 2; t.term += 1; l = [x for x in m.p[1:127] if x.state not in (0, ENDED, GOES) and x.stall == s]; n = 0
        for x in l:
            if x.state in (0, ENDED, GOES): continue
            on = x.on is not None and x.on != m.busy; m.end(x.n, 44); n += 1 + (on << 32)
        m.entry(5, s, 0, 0, n & 0xffffffff, n >> 32); return n
    def p30(self, q, p, a, num, byt):
        m = self.m; n = 0
        if a & 255 == 255:
            if not q.rights & HALTS: return m.end(p, 39)
            n = sum(self.halt(s) for s in range(1, 64) if m.stalls[s].open == 1)
        else:
            s = self.named(a)
            if not s: return m.answer(p, 0, 0)
            if not q.rights & HALTS and m.stalls[s].owner != m.token(p): return m.end(p, 39)
            n = self.halt(s)
        if q.state == ENDED or q.state == GOES: self.ghost = True; m.answer(p, n, 1); return
        m.answer(p, n, 1)
    def p31(self, q, p, a, num, byt): m = self.m; n = len(m.journal); a = max(a, n - 1023, 1); m.give(p, b''.join(m.journal[a - 1:a + 31]) if a <= n else b'')
    def p32(self, q, p, a, num, byt):
        m = self.m
        if not q.rights & SEES or not q.rights & SERVES: return m.end(p, 39)
        if m.drained <= a <= len(m.journal) and not self.behind:
            m.drained = a
            if m.missed: m.entry(8, 0, 0, m.token(p), 4, m.missed); m.missed = 0
        m.answer(p, 0, 1)
    def p33(self, q, p, a, num, byt):
        m = self.m
        if q.stall or not 64 <= a < 1 << 24: return m.end(p, 39)
        n = min(q.args[3] >> 32, 32); b = byt(3, n) if q.kinds[3] == 2 else b''
        if b is None: v = q.args[3] & 0xffffffff; c = min(n, 4096 - v % 4096); b = m.peek(p, v, c) if m.has(p, v, c) else b''
        m.entry(a, 0, m.token(p), 0, 0, q.args[2], struct.unpack('<4Q', b.ljust(32, b'\0'))); m.answer(p, len(m.journal), 1)
    def p34(self, q, p, a, num, byt):
        m = self.m; k = self.real.k; there = [i for i in range(256) if k[88064 + 32 * i] and k[88064 + 32 * i + 8] == a and a]
        if a in m.grants: check(there, 'grant', a, 'is not there')
        if not there: return m.answer(p, 0, 1)
        s = k[88064 + 32 * there[0]]; m.grants.pop(a, None); m.entry(10, s, 0, m.token(p), a, 0); m.answer(p, 1, 1)
    def p35(self, q, p, a, num, byt):
        m = self.m; s = self.named(a); t = m.stalls[s]
        if not s: return m.answer(p, 0, 1)
        if not q.rights & OPENS and t.owner != m.token(p): return m.end(p, 39)
        if num(2) == 1: t.open = 1; return m.answer(p, 1, 1)
        if t.members or self.real.k[57344 + s * 64 + 5]: return m.answer(p, 0, 1)
        t.open = 0; t.owner = 0; m.entry(9, s, 0, m.token(p), 0, 0); m.answer(p, 1, 1)
    def p36(self, q, p, a, num, byt):
        m = self.m
        if a > 63 or q.stall != a and not q.rights & SEES: return m.answer(p, 0, 0)
        t = m.stalls[a]; now = [t.open, t.term, t.members], [list(x) for x in t.purse]
        def right(b): w = struct.unpack('<32Q', b); check([w[0], w[1], w[3]] == now[0] and (not a or [list(x) for x in zip(w[16:24:2], w[17:24:2])] == now[1]), 'the record of stall', a, w, now)
        a2 = m.room(p, 256)
        if a2 is None: return m.answer(p, 0, 0)
        m.answer(p, a2 | 256 << 32, 2, right)
    def p37(self, q, p, a, num, byt):
        m = self.m; k = self.real.k
        if a > 255: return m.answer(p, 0, 0)
        if not (q.stall and k[88064 + a * 32] == q.stall and k[88064 + a * 32 + 1] == q.term) and (q.stall or not q.rights & SEES): return m.answer(p, 0, 0)
        m.give(p, struct.pack('<32Q', *k[88064 + a * 32:88096 + a * 32]))
    def p38(self, q, p, a, num, byt):
        m = self.m; s = self.named(a)
        if not s or q.args[2] > 3: return m.answer(p, 0, 1)
        m.stalls[s].purse[q.args[2]][0] = q.args[3]; m.answer(p, 1, 1)

    # ---- one step
    def compare(self, q):
        v, kind, content = q.expect
        if callable(content):
            q.expect = (v, kind, None); super().compare(q); content(self.real.read(q.n, v & 0xffffffff, v >> 32))
        else: super().compare(q)
    def step(self):
        self.sealed = 0, 0; r, m, real = self.r, self.m, self.real; core = r.randrange(CORES); p = m.run[core]; q = m.p[p] if p else None; x = r.random()
        rip = BASE + CODE + 64 + r.randrange(1000)
        def device(what=None):
            v = r.choice(list(m.vectors) or [40]) if r.random() < .8 else r.randrange(256); self.event(core, 6, [v]); return v
        def signal(v): p = m.vectors.get(v); p and m.sign(p, 1 << (v & 63))
        if q is None:
            if x < .8: self.event(core, 1 if self.events else 0); return self.carried_out(core, 1, None)
            v = device(); signal(v); return self.carried_out(core, 6, None)
        if q.doomed is not None and x < .9 or x < .08:
            what = 1 if x < .9 else 6; v = 0
            if what == 6: v = device()
            else: self.event(core, 1)
            if q.doomed is not None: m.end(p, q.doomed)
            if what == 6: signal(v)
            return self.carried_out(core, what, p)
        if x < .1:
            v = device()
            if q.doomed is not None: m.end(p, q.doomed)
            signal(v); return self.carried_out(core, 6, p)
        if p == JUDGE:
            y = r.random()
            if self.seen_judge != m.journal_of_judge():
                # A new program is before it, and nothing may be left of the one before
                self.seen_judge = m.journal_of_judge()
                for a in (HEAP, HEAP + 100000, 0x10080, OUTPUT + 500, STACK + 5): b = real.read(p, a, 8); check(b in (None, bytes(8)), 'something is left in the memory of the receiver at', a, b)
            for a in (HEAP, HEAP + 100000, 0x10080, OUTPUT + 500, STACK + 5): real.write(p, a, b'secret!!')
            if y < .3:
                a = r.choice([HEAP, STACK + 5, 0x10080, OUTPUT + 500, HEAP + 100000]) + r.choice([0, r.randrange(100000)]); e = real.look(p, a)
                if not e & 1: self.event(core, 5, [14, a + BASE, 6, rip]); return self.carried_out(core, 5, p)
            yes = r.random() < .93
            what, w = (3, [1, 1]) if yes else r.choice([(3, [0, 1]), (3, [1, 2]), (3, [257, 1]), (4, [1, 1]), (2, [0, 0]), (5, [6, 0, 0, rip]), (5, [14, BASE + 0x5000000, 6, rip])])
            check(real.word(p, 64) == m.p[m.judging].o.get('codelong', real.k[903]) << 32 | INPUT + 64, 'what the receiver was given'); o = m.p[m.judging].o; code = self.parts[o['part']][2] if 'part' in o else o['code']
            if m.p[m.judging].state == LOADED: check(real.read(p, INPUT + 64, len(code)) == code, 'the receiver sees other code')
            self.event(core, what, w); self.judged(yes); return self.carried_out(core, what, p)
        if not q.todo: self.plan(q)
        t = q.todo[0]
        if t[0] == 'write':
            done, e = real.write(p, t[1], t[2])
            if done == len(t[2]): q.todo.pop(0); return
            a = t[1] + done; self.event(core, 5, [14, a + BASE, 6 | e & 1, rip]); check(a < SPACE, a)
            if q.doomed is not None: m.end(p, q.doomed)
            elif e & 1 or not m.owns(p, a): m.said += b'%s mistake 14 touched %d at %d\n' % (q.name, a, rip - BASE - CODE - 64); m.end(p, 42)
            elif self.short(q): m.end(p, 37)
            else: q.state = READY; q.expect = None
            return self.carried_out(core, 5, p)
        q.todo.pop(0)
        if t[0] == 'power':
            steps = r.getrandbits(40); self.event(core, 2, [t[1], sum(k << 8 * i for i, k in enumerate(t[3])), *t[2], steps])
            if q.doomed is not None: m.end(p, q.doomed); return self.carried_out(core, 2, p)
            q.value = steps; self.power(q, t[1], t[2], t[3]); return self.carried_out(core, 2, p)
        self.event(core, 3 if t[0] == 'return' else 4, [t[1], 1])
        if q.doomed is not None: m.end(p, q.doomed); return self.carried_out(core, 3 if t[0] == 'return' else 4, p)
        q.value, q.kind = t[1], 1; m.end(p, 0 if t[0] == 'return' else t[1] & 255 or 1); self.carried_out(core, 3 if t[0] == 'return' else 4, p)
    def short(self, q):
        k = self.real.k; r = PROCS + q.n * 128; s = 57344 + q.stall * 64
        return k[r + 13] >= k[r + 14] or q.stall and k[s + 5] >= k[s + 6] or k[23] < 512

def go(so, events, seed):
    """One life after the other: a machine starts, and goes on until nobody is left on it who starts others, or for at most 30,000 events"""
    start = time.time(); done = programs = entries = grants = lives = 0; what = collections.Counter()
    while done < events:
        l = Life(so, seed * 1000 + lives); l.logged = 0; l.ports = {}; l.seen_judge = False; lives += 1
        for s in l.m.stalls: s.tight = False
        try:
            while l.events < min(30000, events - done) and (any(q.rights & STARTS for q in l.m.p[1:127] if q.state not in (0, ENDED, GOES)) or l.m.judging): l.step()
            l.everything(True)
        except Exception as e:
            print(f'seed {seed}, life {lives - 1}, event {l.events}: {type(e).__name__}: {e}')
            if '-v' in sys.argv or not isinstance(e, Wrong): import traceback; traceback.print_exc()
            return 1
        done += l.events; programs += l.m.serials; entries += len(l.m.journal); grants += l.m.given; what += l.did
    print(f'seed {seed}: {lives} machines with {CORES} cores, {done} events, {programs} programs, {entries} entries in journals, {grants} grants, {time.time() - start:.0f} s: as in the model')
    if '-c' in sys.argv: print(l.m.counts, [(q.n, q.state, q.on, q.until - l.m.now if q.until < 1 << 62 else 'ever', q.todo[:1], q.args[:2]) for q in l.m.p[1:127] if q.state not in (0, GOES)][:20])
    if '-c' in sys.argv: print(', '.join(f'{k} {n}' for k, n in sorted(what.items(), key=lambda x: str(x[0]))))
    return 0
