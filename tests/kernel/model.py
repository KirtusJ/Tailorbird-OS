#!/usr/bin/env python3
"""The kernel of Tailorbird OS against a model of it.

Pretended programs on several pretended cores ask for everything a program can ask for, at random, and also for nonsense. The model in here
was written from DESIGN.md and the comments of the kernel and knows no data structure of it except the places of a few numbers. After each
event the answers, the states of all processes and their registers are compared, and every now and then what always has to hold:
each frame of memory is free or belongs to exactly one page, tables lead nowhere else, counts fit, the journal's checksums are right.

usage: model.py CANARY EVENTS [SEED] [--module FILE.canary]
CANARY is the command. The kernel is made from ../../kernel unless a module is given."""
import ctypes, hashlib, os, random, struct, subprocess, sys, tempfile, collections
HERE = os.path.dirname(os.path.abspath(__file__))
M64 = 2 ** 64 - 1
U8 = ctypes.c_uint64
# ---- places of the kernel that a gate has to know, and a few that the model looks at
CPUS, PROCS, REGS, SCRATCH, SAID = 1024, 8192, 131072, 77824, 79872
BASE, SPACE = 0x200000000, 1 << 33
FILE, INPUT, OUTPUT, PAPER, HEAP, CODE, STACK = 0x1000000, 0x10000000, 0x60000000, 0x80000000, 0xa0000000, 0x1c0010000, 0x1e0000000
FRAMES_END = 0x10080 + 216000
JUDGE = 127
READY, WAITS, ASKS, LOADED, ENDED, SLEEPS, GOES = 1, 2, 3, 4, 5, 6, 7
NEVER = 2 ** 63 - 1
STARTS, DEVICES, SERVES, SEES, SWITCHES, HALTS, GIVES, OPENS = [1 << i for i in (24, 25, 26, 27, 28, 30, 31, 32)]
ALL = 0x1ffffffff
MB = 1 << 20
class Wrong(Exception): pass
def check(ok, *say):
    if not ok: raise Wrong(' '.join(str(hex(x) if isinstance(x, int) and x > 99999 else x) for x in say))

class Real:
    """The kernel itself, and what a processor would do for it"""
    def __init__(self, so, parts):
        self.l = l = ctypes.CDLL(so)
        for f in ('do_boot', 'do_begins', 'do_event', 'look', 'pages'): getattr(l, f).restype = U8
        l.do_event.argtypes = [U8] * 3; l.look.argtypes = [U8] * 2; l.pages.argtypes = [U8, ctypes.c_void_p, U8]; l.tables.argtypes = [U8, ctypes.c_void_p]
        self.bytes = 256 * MB; l.end_test(); l.begin_test(U8(self.bytes))
        at = lambda n, c: ctypes.cast(ctypes.c_void_p.in_dll(l, n), ctypes.POINTER(U8 * c)).contents
        self.k = at('k', 1 << 19); self.t = at('t', 1 << 21)
        self.m = memoryview((ctypes.c_uint8 * self.bytes).from_address(ctypes.c_void_p.in_dll(l, 'm').value)).cast('B')
        self.said_n = U8.in_dll(l, 'said_n'); self.outside = U8.in_dll(l, 'outside'); self.shots = (U8 * 4096).in_dll(l, 'shots'); self.nshots = U8.in_dll(l, 'nshots')
        self.region = self.bytes >> 12; self.parts = parts
        k = self.k
        # The map of memory. Every kind occurs, and holes
        self.map = [(7, 1, 0x9e), (0, 0xa0, 0x60), (7, 0x100, 0x700), (10, 0x800, 8), (7, 0x808, 0x3f8), (4, 0xc00, 0x400), (1, 0x1000, 0x400), (2, 0x1400, 0x100), (3, 0x1500, 0x300),
                    (7, 0x1800, 0xc000), (9, 0xd800, 0x20), (5, 0xd820, 0x30), (6, 0xd850, 0x30), (4, 0xd900, 0x1000), (7, 0xe900, self.region + 6000 - 0xe900), (11, 0xfec00, 1)]
        for i, (kind, f, n) in enumerate(self.map):
            for j, x in enumerate((kind, f << 12, 0, n, 15, 0)): k[SAID + 6 * i + j] = x
        k[992], k[993], k[994], k[995], k[996], k[997], k[998], k[999] = len(self.map) * 48, 48, self.region, 40, 60, 4, 60 + 16 + 1024 + 4096, 0xfee00000
        k[25] = (self.region + 60 + 16 + 1024) << 12
        k[45] = CORES
        # What the parcel holds: a table of parts, and behind it the parts
        F = 25664; head = bytearray(F); body = b''; at_ = F
        head[0:8] = b'TAIRBOS1'; head[8:16] = struct.pack('<Q', len(parts))
        for i, (name, program, code) in enumerate(parts):
            if name == 'hall': body += bytes(-(at_ + len(body)) % 4096); self.hall = at_ + len(body), len(program)      # it begins with a page
            struct.pack_into('<32sQQQQ', head, 64 + 64 * i, name.encode(), at_ + len(body), len(program), at_ + len(body) + len(program), len(code)); body += program + code
        self.parcel = self.region - (F + len(body) + 4095 >> 12); at_ = self.parcel << 12; self.m[at_:at_ + F + len(body)] = bytes(head) + body
        k[29], k[30] = at_, F + len(body)
        for i in range(8): k[36 + i] = 0x1111111111111111 * (i + 1)
        for i in range(16): k[48 + i] = 1000 + i
        k[48 + 12] = 1
    def regs(self, p, i): return self.k[REGS + p * 512 + i]
    def top(self, p): return self.regs(p, 18)
    def look(self, p, a): return self.l.look(self.top(p), a + BASE)
    def read(self, p, a, n):
        """n bytes from place a of p as it would read them, or None if there is a page missing"""
        o = bytearray()
        while n > 0:
            e = self.look(p, a)
            if not e & 1: return None
            check(e & 4, 'a page that programs cannot see'); f = e & 0xffffffffff000
            c = min(n, 4096 - a % 4096)
            check(f + 4096 <= self.bytes, 'a page outside of memory', e)
            o += self.m[f + a % 4096:f + a % 4096 + c]; a += c; n -= c
        return bytes(o)
    def write(self, p, a, b):
        """How much of b could be written at a before a page was missing"""
        done = 0
        while done < len(b):
            e = self.look(p, a + done)
            if e & 3 != 3: return done, e
            f = (e & 0xffffffffff000) + (a + done) % 4096; c = min(len(b) - done, 4096 - (a + done) % 4096)
            self.m[f:f + c] = b[done:done + c]; done += c
        return done, 0
    def word(self, p, a): b = self.read(p, a, 8); return None if b is None else struct.unpack('<Q', b)[0]

class Proc:
    def __init__(self, n): self.n = n; self.state = 0; self.on = None; self.todo = []; self.sheets = []; self.expect = None; self.doomed = None
class Sheet:
    def __init__(self, p, place, long, sort): self.p, self.place, self.long, self.sort, self.of, self.kids, self.how = p, place, long, sort, None, [], 0
class Stall:
    def __init__(self): self.open = 0; self.term = 0; self.owner = 0; self.members = 0; self.most = 0; self.pages = 0; self.purse = [[0, 0] for _ in range(4)]

def up8(n): return n + 7 & -8
class Model:
    """What should happen"""
    def __init__(self, real, r):
        self.real, self.r = real, r
        self.p = [Proc(i) for i in range(128)]; self.servers = [0] * 32; self.vectors = {}; self.now = 0; self.serials = 0; self.run = [None] * CORES
        self.stalls = [Stall() for _ in range(64)]; self.stalls[0].open = 1; self.stalls[0].term = 1; self.stalls[0].most = 128
        self.grants = {}; self.given = 0; self.journal = []; self.chain = bytes(32); self.drained = 0; self.missed = 0
        self.judging = None; self.line = collections.deque(); self.said = b''; self.epoch = 0; self.counts = collections.Counter(); self.pool = []
    def token(self, p): return self.p[p].serial << 8 | p
    def live(self, q): return q.state not in (0, GOES)
    # ---- the journal
    def entry(self, what, stall, who, by, a, b, words=(0, 0, 0, 0)):
        n = len(self.journal) + 1
        e = struct.pack('<12Q', n, self.now, what, stall | self.stalls[stall].term << 8, who, by, a & M64, b & M64, *words)
        self.chain = hashlib.sha256(self.chain + e).digest(); self.journal.append(e + self.chain)
    # ---- answers
    def answer(self, p, value, kind, content=None):
        q = self.p[p]; q.state = READY; q.expect = (value & M64, kind, content)
    def room(self, p, n):
        """Place for n bytes in the heap of p, or None"""
        q = self.p[p]
        # what a program says about its heap counts inside of its heap only
        if n > 0x40000000 or q.top < HEAP or q.top + n + 8 > min(q.end, HEAP + (q.limit << 12)): return None
        a = q.top; q.top = up8(a + n); return a
    def give(self, p, b):
        a = self.room(p, len(b))
        if a is None: self.answer(p, 0, 0)
        else: self.answer(p, a | len(b) << 32, 2, b)
    # ---- what belongs to a process
    def owns(self, p, a):
        q = self.p[p]
        if 0x10000 <= a < FRAMES_END or OUTPUT <= a < OUTPUT + 0x10000000 or STACK <= a < STACK + MB: return True
        if HEAP <= a < HEAP + (q.limit << 12): return True
        return any(s.place <= a < s.place + s.long and s.sort == 1 for s in q.sheets)
    def has(self, p, a, n):
        """All n bytes from a on: there, or its own"""
        x = a
        while x < a + n:
            e = self.real.look(p, x) if x < SPACE else 0
            if e & 1 and any(s.place <= x < s.place + s.long and (s.of or s).sort == 3 for s in self.p[p].sheets): return False      # what a device has is not sent
            if not e & 1 and not self.owns(p, x): return False
            x = (x | 4095) + 1
        return True
    def peek(self, p, a, n):
        """What p has there. Memory it never touched is full of zeros"""
        o = b''
        while n > 0:
            c = min(n, 4096 - a % 4096); b = self.real.read(p, a, c); o += bytes(c) if b is None else b; a += c; n -= c
        return o
    # ---- messages
    def notice(self, p):
        q = self.p[p]
        if q.signs: what, v, w = -1, q.signs, 0; q.signs = 0
        elif q.gones: what, v, w = -2, q.gones & M64, q.gones >> 64; q.gones = 0
        else: return False
        self.give(p, struct.pack('<QqQQQQQQQQQQ', M64, what, v, w, 0, 0x101, 0, 0, 0, 0, 0, 0)); return True
    def deliver(self, q, p):
        """What p asks goes to q. 1 it did, 0 there was no place, 2 p gave something that is not there"""
        a = self.p[p]; head = 96; body = b''; words = []; tail = b''
        if self.servers[1] == q: tail = a.scope[0].ljust(64, b'\0') + a.scope[1].ljust(64, b'\0')
        n = 96 + len(tail)
        if any(k > 2 for k in a.kinds[1:4]): return 2
        for v, k in zip(a.args[1:4], a.kinds[1:4]):
            if k == 2: words.append(n | v >> 32 << 32); n += up8(v >> 32)
            else: words.append(v if k == 1 else 0)
        s = self.stalls[a.stall]
        m = struct.pack('<12Q', self.token(p), a.args[0] >> 16, *words, a.kinds[1] | a.kinds[2] << 8 | a.kinds[3] << 16, (96 | 128 << 32) if tail else 0, a.rights, a.stall | a.term << 8, int(s.term != a.term), a.parent, a.o['part'] + 1 if 'part' in a.o else 0) + tail
        at = self.room(q, n)
        if at is None: self.answer(p, 0, 0); return 0
        for v, k in zip(a.args[1:4], a.kinds[1:4]):
            if k != 2: continue
            if not self.has(p, v & 0xffffffff, v >> 32): return 2
            m += self.peek(p, v & 0xffffffff, v >> 32).ljust(up8(v >> 32), b'\0')
        self.answer(q, at | n << 32, 2, m); return 1
    def ask(self, p, q):
        a = self.p[p]; a.to = q; a.state = ASKS
        if self.p[q].state == WAITS:
            if self.deliver(q, p) == 2: self.end(p, 33)
        else: self.p[q].line.append(p)
    def ask_server(self, p, n):
        q = self.servers[n] if n < 32 else 0
        if not q or q == p: self.answer(p, 0, 0)
        else: self.ask(p, q)
    def wait(self, p, until):
        q = self.p[p]; q.until = until & M64
        late, q.turn = getattr(q, 'turn', False), False
        if not (late and q.line) and self.notice(p): q.turn = True; return
        if late and q.line and (q.signs or q.gones): self.counts['a question before a sign'] += 1
        while q.line:
            a = q.line[0]
            others = [x for x in q.line if not self.p[x].stall]
            if self.p[a].stall and others and q.waited < 8: a = others[0]; q.waited += 1; self.counts['the system first'] += 1
            else: q.waited = 0
            q.line.remove(a); x = self.deliver(p, a)
            if x == 1: return
            if x == 2: self.end(a, 33)
        if self.notice(p): q.turn = True; return
        if until == 0: self.answer(p, 0, 0); return
        q.state = WAITS
    def sign(self, p, bits):
        q = self.p[p]
        if not p or not self.live(q) or q.state == ENDED: return
        q.signs |= bits
        if q.state == WAITS: self.notice(p)
    def asker(self, p, token):
        q = token & 255
        if not 0 < q < 128: return 0
        a = self.p[q]
        return q if a.state == ASKS and a.serial == token >> 8 and a.to == p and q not in self.p[p].line else 0      # who stands in the line was not heard yet
    # ---- sheets
    def record(self, p, n):
        if not 0 < n <= 0x20000000: return None
        n = n + 4095 & -4096; q = self.p[p]; a = PAPER
        # nobody can have more than half of all, a program in a stall 128, and stalls get none when half of them are taken
        if sum(len(x.sheets) for x in self.p[1:]) >= 2047: self.counts['no sheets left'] += 1; return None
        if len(q.sheets) >= 1024: self.counts['too many sheets for one'] += 1; return None
        if q.stall and len(q.sheets) >= 128: self.counts['too many sheets for one in a stall'] += 1; return None
        if q.stall and sum(len(x.sheets) for x in self.p[1:]) >= 1024: self.counts['too few sheets left for stalls'] += 1; return None
        for s in q.sheets:
            if a + n + 4096 <= s.place: break
            a = s.place + s.long + 4096
        if a + n > HEAP: return None
        s = Sheet(p, a, n, 1); q.sheets.append(s); q.sheets.sort(key=lambda s: s.place); return s
    def lose(self, s):
        for c in list(s.kids): self.lose(c)
        if s.of: s.of.kids.remove(s)
        if s.sort == 4: self.pool.remove(s)
        q = self.p[s.p]; q.sheets.remove(s)
        if q.expect and q.expect[0] & 0xffffffff == s.place: q.expect = q.expect[:2] + (None,)      # it was lent, and taken back before q could look
    def sheet_at(self, p, a): return next((s for s in self.p[p].sheets if s.place <= a < s.place + s.long), None)
    # ---- the end
    def end(self, p, reason):
        a = self.p[p]
        if a.state in (0, ENDED, GOES): return
        if a.on is not None and a.on != self.busy: a.doomed = reason; self.shot.append(a.on); return
        if reason: self.dead(a, reason)
        if a.state == ASKS and a.to != JUDGE and p in self.p[a.to].line: self.p[a.to].line.remove(p)
        if a.state == ASKS and a.to == JUDGE: self.line.remove(p)
        a.state = ENDED; a.reason = reason; a.expect = None
        for q in self.p[1:]:
            if q.state == ASKS and q.to == p: self.answer(q.n, 0, 0)
        self.servers = [0 if x == p else x for x in self.servers]; self.vectors = {i: x for i, x in self.vectors.items() if x != p}
        for s in list(a.sheets):
            if s in a.sheets: self.lose(s)
        self.stalls[a.stall].members -= 1
        self.entry(3, a.stall, self.token(p), 0, reason, 0)
        hears = [q for q in self.p[1:128] if q.n != p and q.state not in (0, ENDED, GOES) and q.n != JUDGE and (q.n == a.parent or q.rights & SERVES)]
        for q in self.p[1:127]:
            if q in hears:
                q.gones |= 1 << p
                if q.state == WAITS: self.notice(q.n)
            if q.n != p and self.live(q) and q.parent == p:
                q.parent = 0
                if q.state == ENDED: q.state = GOES
        if not a.parent or not a.flags & 1: a.state = GOES
    def dead(self, a, reason): self.said += b'%s stopped: %d at %d\n' % (a.name, reason, a.value >> 8)
    def journal_of_judge(self): return self.p[self.judging].serial if self.judging else 0

class Test:
    def __init__(self, so, seed):
        r = self.r = random.Random(seed); self.seed = seed
        blob = lambda n: r.randbytes(n)
        self.parts = [('receiver', blob(1432), blob(9000)), ('start', blob(3000), blob(70000)), ('hall', blob(38000), b''), ('app', blob(100), blob(4032)), ('desk', blob(5000), blob(4033)), ('a name with thirty-one letters.', blob(1), blob(1)), ('empty', b'', b'')]
        # the kernel reads the table in two pieces: sometimes there are more than fit into the first, and the parts that are used lie behind
        if seed % 2: self.parts = self.parts[:2] + [(f'another part {i}', b'x', b'') for i in range(r.choice((239, 240, 241, 242, 300, 393)))] + self.parts[2:]
        self.real = Real(so, self.parts); self.m = Model(self.real, r); self.events = 0
        real, m = self.real, self.m
        x = real.l.do_boot(); check(x == 0, 'boot says', x)
        self.free0 = real.k[24]; self.everything(True)
        x = real.l.do_begins(); check(x == 0, 'begins says', x)
        q = m.p[1]; self.born(q, dict(rights=ALL, limit=0x10000, steps=NEVER, level=1, flags=0, name=b'start', scope=[b'', b''], stall=0, inputs=[], part=1), 0)
        m.judging = 1; q.state = LOADED; m.entry(1, 0, 0, 0, 0, 0)
        j = m.p[JUDGE]; j.state = READY; j.level = 1; j.rights = 0; j.parent = 0; j.serial = 0; j.sheets = []; j.stall = 0; j.limit = 0x10000; j.signs = j.gones = 0; j.line = collections.deque(); j.scope = [b'', b'']; j.name = b'receiver'
        self.judge_busy = True
    def born(self, q, o, parent):
        m = self.m; m.serials += 1; q.serial = m.serials; q.parent = parent; q.state = LOADED; q.o = o; q.fresh = True
        q.rights, q.limit, q.level, q.flags, q.name, q.stall = o['rights'], o['limit'], o['level'], o['flags'], o['name'], o['stall']
        q.scope = o['scope']; q.top = HEAP; q.end = HEAP + (q.limit << 12) - 32; q.signs = q.gones = 0; q.turn = False; q.waited = 0; q.line = collections.deque(); q.sheets = []; q.todo = []; q.expect = None; q.on = None; q.doomed = None; q.value = 0; q.until = 0
        q.term = m.stalls[q.stall].term; m.stalls[q.stall].members += 1; q.args = [0] * 4; q.kinds = [0] * 4; q.to = 0; q.kind = 0; q.time = 0; q.reason = 0; q.output = b''
    # ---- one event
    def event(self, core, what, words=()):
        m, k, r = self.m, self.real.k, self.r
        for i, w in enumerate(words): k[CPUS + core * 64 + 8 + i] = w & M64
        m.now += r.choice([0, 1, 50, 1000, 100000, 3000000])
        if not any(m.run) and r.random() < .7: m.now = max(m.now, min([q.until for q in m.p[1:127] if q.state in (WAITS, SLEEPS)] + [m.now + 10 ** 7]))      # nobody runs: on to when somebody does
        m.busy = core; m.shot = []
        p = m.run[core]; m.run[core] = None
        before = self.real.said_n.value; m.said = b''
        return p
    def carried_out(self, core, what, p):
        """The model has decided. Now the kernel, and both are compared"""
        m, real = self.m, self.real; k = real.k; self.events += 1; m.counts[what] += 1
        said = real.said_n.value
        if p: m.p[p].on = None
        for q in m.p[1:127]:
            if q.state in (WAITS, SLEEPS) and q.until <= m.now: m.answer(q.n, 0, 0)
        x = real.l.do_event(core, what, m.now)
        check(real.outside.value == 0, 'the kernel wanted to copy from or to a place outside of memory')
        shot = [real.shots[i] for i in range(real.nshots.value)]
        for c in m.shot: check(c in shot, 'core', c, 'was not called back')
        lib = real.l; text = ctypes.string_at(ctypes.addressof(ctypes.c_char.in_dll(lib, 'said_text')) + said, real.said_n.value - said)
        if m.said and m.said not in text: raise Wrong(f'it said {text!r} and not {m.said!r}')
        if real.said_n.value > 900000: real.said_n.value = 0
        # states
        for i in range(1, 127):
            s = k[PROCS + i * 128]; q = m.p[i].state
            if q == GOES: check(s in (0, GOES), 'process', i, 'should go and is', s); m.p[i].state = 0 if s == 0 else GOES; continue
            check(s == q, 'process', i, 'is in state', s, 'and should be', q)
        check((k[17] or None) == m.judging, 'before the receiver is', k[17], 'and not', m.judging)
        # who runs: nobody who should have been served before it is left waiting, and after its time was over p lets others of its kind go first
        m.run[core] = x or None
        kind = lambda n: 3 if k[PROCS + n * 128 + 26] > 2000000000 else k[PROCS + n * 128 + 1] & 3
        if x:
            others = [q.n for q in m.p[1:127] if q.state == READY and q.on is None and q.n != x]
            check(all(kind(x) <= kind(n) for n in others), 'process', x, 'runs, although one of', others, 'should')
            if what == 1 and p == x and p != JUDGE: check(all(kind(n) > kind(x) for n in others), 'process', x, 'goes on after its time was over, and others wait', others)
        if x:
            q = m.p[x]; check(q.on is None, 'process', x, 'runs on two cores'); q.on = core
            check((x == JUDGE and m.judging) or q.state == READY, 'process', x, 'runs in state', q.state)
            check(k[CPUS + core * 64 + 1] == x and k[PROCS + x * 128 + 28] == core + 1, 'the kernel does not know where', x, 'runs')
            if q.expect and x != JUDGE: self.compare(q)
            if getattr(q, 'fresh', False) and x != JUDGE: self.starts(q)
        else:
            idle = [q.n for q in m.p[1:127] if q.state == READY and q.on is None]
            check(not idle, 'nobody runs on core', core, 'although', idle, 'could'); check(not m.judging or m.p[JUDGE].on is not None, 'the receiver has something to do and does not run')
        if self.events % 64 == 0: self.everything(False)
        if self.events % 4096 == 0: self.everything(True)
    def compare(self, q):
        v, kind, content = q.expect; q.expect = None; real = self.real
        a, d = real.regs(q.n, 0), real.regs(q.n, 3)
        check(d == kind, 'process', q.n, 'got an answer of kind', d, 'and not', kind, 'value', a, 'not', v, 'asked', q.args, q.kinds)
        if v is not None and kind != 0: check(a == v, 'process', q.n, 'got', a, 'and not', v, 'for', q.args, q.kinds)
        if content is not None:
            b = real.read(q.n, a & 0xffffffff, len(content)); check(b is not None, 'process', q.n, 'was told of bytes at', a, 'that are not there, for', q.args, len(content)); check(b == content, 'process', q.n, 'got other bytes than it should for', q.args, [f'{i}: {b[i:i+8].hex()} {content[i:i+8].hex()}' for i in range(0, len(content), 8) if b[i:i + 8] != content[i:i + 8]][:4])
        check(real.word(q.n, 0) == q.top, 'the heap of', q.n, 'ends at', real.word(q.n, 0), 'and not', q.top)
    def starts(self, q):
        """A program sees for the first time what it was given"""
        real, o = self.real, q.o; q.fresh = False; n = q.n
        check([real.regs(n, i) for i in (0, 1, 2, 3, 4, 5, 6, 13, 14, 15, 16, 17)] == [0, 0x10080, 0, 0, 0, 0, 0, o['steps'], BASE, BASE + CODE + 64, 0x202, BASE + STACK + MB - 8], 'the first registers of', n)
        if 'part' in o: _, program, code = self.parts[o['part']]
        else: program, code = o['program'], o['code']
        check(real.read(n, FILE, len(program)) == program, 'the program of', n); check(real.read(n, CODE + 64, len(code)) == code, 'the code of', n)
        check(real.read(n, CODE, 64) == b''.join(struct.pack('<Q', 0x1111111111111111 * (i + 1)) for i in range(8)), 'the ways out of', n)
        for i in range(0, len(code) + 64, 4096): e = real.look(n, CODE + i); check(e & 2 == 0 and e >> 63 == 0, 'the code of', n, 'can be changed or not run')
        values = [0] * 4; kinds = 0
        for i, b in enumerate(o['inputs']):
            if b is None: continue
            values[i] = (i + 1) * INPUT | len(b) << 32; kinds |= 2 << 8 * i; check(real.read(n, (i + 1) * INPUT, len(b)) == b, 'input', i, 'of', n)
        w = struct.unpack('<16Q', real.read(n, 0, 128))
        check(w == (HEAP, HEAP + (o['limit'] << 12) - 32, OUTPUT, OUTPUT + 0x0fffffe0, FRAMES_END, 0, 0, 0, *values, 0, kinds, 0, 0), 'the first values of', n, [hex(x) for x in w])
        check(real.word(n, STACK + MB - 8) == BASE + CODE + 8, 'where the first function of', n, 'returns to')
        for a in (FILE, 0, STACK + MB - 8): e = real.look(n, a); check(e >> 63 == 1, 'data of', n, 'can be run')
    # ---- what always has to hold
    def everything(self, frames):
        real, m, k = self.real, self.m, self.real.k
        lines = []
        for l in range(4):
            q, last = k[2 * l], 0; seen = 0
            while q: lines.append(q); last = q; q = k[PROCS + q * 128 + 2]; seen += 1; check(seen < 128, 'a queue without an end')
            if last: check(k[2 * l + 1] == last, 'the end of queue', l)
        if self.events: ready = sorted([q.n for q in m.p[1:127] if q.state == READY and q.on is None] + ([JUDGE] if m.judging and m.p[JUDGE].on is None else [])); check(sorted(lines) == ready, 'in the queues are', sorted(lines), 'and not', ready)
        for i in range(64):
            s = m.stalls[i]; a = 57344 + i * 64
            check([k[a], k[a + 1], k[a + 3]] == [s.open, s.term, s.members], 'stall', i, [k[a], k[a + 1], k[a + 3]], [s.open, s.term, s.members])
        check(k[46] == len(m.journal), 'the journal has', k[46], 'entries and not', len(m.journal))
        if m.journal:
            for back in {0, self.r.randrange(min(1000, len(m.journal)))}:
                n = len(m.journal) - back; a = 61440 + (n & 1023) * 16; e = struct.pack('<16Q', *k[a:a + 16]); check(e == m.journal[n - 1], 'entry', n, 'of the journal', struct.unpack('<16Q', e), struct.unpack('<16Q', m.journal[n - 1]))
        if not frames: return
        # frames: free, or in exactly one page
        whose = {}; tables = (ctypes.c_uint8 * 4096)(); out = (U8 * (2 * 70000))(); lent = []; tables[0] = 1
        for i in range(1, 128):
            state = k[PROCS + i * 128]; root = k[PROCS + i * 128 + 29]
            if state == 0 and i != JUDGE or not root: continue
            if not self.events and i == JUDGE and not root: continue
            if state != GOES: check(real.t[root * 512 + 14] == k[374], 'process', i, 'does not see what all share')
            top = k[25] + (k[PROCS + i * 128 + 30] << 12); real.l.tables(top, tables); n = real.l.pages(top, out, 70000); check(n < 70000, 'too many pages'); own = 0
            for j in range(n):
                a, e = out[2 * j], out[2 * j + 1]; f = (e & 0xffffffffff000) >> 12
                check(BASE <= a < BASE + SPACE, 'a page of', i, 'at', a); check(not (e & 2 and e >> 63 == 0), 'a page of', i, 'can be written and run')
                if e & 0x200: lent.append((i, a - BASE, e)); continue
                own += 1; check(f not in whose, 'frame', f, 'belongs to', i, 'and', whose.get(f)); whose[f] = i
            if state != GOES: check(k[PROCS + i * 128 + 13] == own, 'process', i, 'has', own, 'pages and is said to have', k[PROCS + i * 128 + 13])
        free = set()
        words = struct.unpack('<%dQ' % (self.real.region // 64 + 200), bytes(memoryview(k)[1 << 18:(1 << 18) + self.real.region // 64 + 200]))
        for i, w in enumerate(words):
            if w == M64: free.update(range(i * 64, i * 64 + 64))
            elif w: free.update(i * 64 + b for b in range(64) if w >> b & 1)
            check((k[200704 + (i >> 6)] >> (i & 63) & 1) == (w != 0), 'the bits above the free frames', i)
        check(len(free) == k[23], len(free), 'frames are free and the kernel says', k[23])
        for f in whose: check(f not in free, 'frame', f, 'of', whose[f], 'is free')
        check(len(free) + len(whose) == self.free0 or not self.events, len(free), 'free and', len(whose), 'used frames are not', self.free0)
        if not self.events:
            pool = range(k[27], k[27] + k[28]); should = set()
            for kind, f, n in real.map:
                if kind in (3, 4, 7): should.update(range(max(f, 256), min(f + n, real.parcel)))
            check(free == should - set(pool), 'the free frames at the start'); check(set(pool) <= should and k[27] + k[28] <= 1 << 20, 'the pool'); self.pool = set(pool)
            tables[0] = 0; real.l.tables(k[25], tables); self.common = bytearray(4096)
            # tables behind the upper half
            def under(n, deep):
                self.common[n] += 1
                if deep == 0: return
                for i in range(512):
                    e = real.t[n * 512 + i]
                    if e & 1 and not e & 0x80 and (deep < 3 or i >= 256): under(((e & 0xffffffffff000) - k[25]) >> 12, deep - 1)
            under(0, 3)
            ranges = [(k[640 + 2 * i], k[641 + 2 * i]) for i in range(k[367])]
            mine = set(); [mine.update(range(a, b)) for a, b in ranges]; ours = set()
            for kind, f, n in real.map:
                if kind in (1, 2, 3, 4, 5, 6, 7): ours.update(range(f, f + n))
            ours.add(0xfee00); check(mine == ours, 'what belongs to the system')
        h = (k[374] - k[25]) >> 12; tables[h] += 1; l = (real.t[h * 512] - k[25]) >> 12; tables[l] += 1; check(k[374] & 7 == 7 and all(real.t[h * 512 + i] == 0 for i in range(1, 512)), 'the way to what all share')
        for i in range(512):
            want = (k[29] + real.hall[0] + i * 4096 | 0x205) if i * 4096 < real.hall[1] else 0; check(real.t[l * 512 + i] == want, 'page', i, 'of what all share', hex(real.t[l * 512 + i]), 'and not', hex(want))
        used = [i for i in range(4096) if tables[i] and i]; check(all(tables[i] == 1 for i in used), 'a table is used twice')
        for i in range(4096):
            isfree = k[512 + (i >> 6)] >> (i & 63) & 1; check(isfree == (not tables[i] and not self.common[i]), 'table', i, 'is', 'free' if isfree else 'taken', 'and', tables[i], self.common[i])
        if self.events: self.shared(lent)
    def shared(self, lent):
        """Pages that belong to somebody else lie where the model says, and nowhere else"""
        m = self.m; want = {}
        for q in m.p[1:127]:
            if not m.live(q) or q.state == ENDED: continue
            for s in q.sheets:
                if s.sort == 1: continue
                for o in range(0, s.long, 4096): want[q.n, s.place + o] = s, o
        for i, a, e in lent:
            if m.p[i].state == GOES: continue
            check((i, a) in want, 'process', i, 'sees something at', a, 'that it should not'); s, o = want.pop((i, a)); f = (e & 0xffffffffff000) >> 12
            if s.sort == 2: x = self.real.look(s.of.p, s.of.place + o); check((x ^ e) & 0xffffffffff000 == 0, 'a lent page leads elsewhere'); check(bool(e & 2) == (s.how != 1), 'the right to write of a lent page')
            if s.sort == 4: check(f in self.pool, 'a piece for devices is not from the pool')
            if s.sort == 3: check(f == (s.phys + o) >> 12 and bool(e & 2) == bool(s.flags & 1) and (e & 0x18 == 0x18) == bool(s.flags & 2) and bool(e & 0x80) == bool(s.flags & 4), 'memory of a device', f, s.flags, e)
        check(not want, 'missing pages', list(want)[:3])
        seen = {}
        for q in m.p[1:127]:
            for s in q.sheets:
                if s.sort == 4 and m.live(q): f = self.real.look(q.n, s.place) >> 12 & 0xffffffffff; [check(seen.setdefault(f + j, s) is s, 'a frame of the pool is given twice') for j in range(s.long >> 12)]
sys.path.insert(0, HERE)
CORES = 3
if __name__ == '__main__':
    import acts
    a = [x for x in sys.argv[1:] if not x.startswith('--')]; canary = a[0]; events = int(a[1]); seed = int(a[2]) if len(a) > 2 else 1
    d = tempfile.mkdtemp(); module = sys.argv[sys.argv.index('--module') + 1] if '--module' in sys.argv else d + '/kernel.canary'
    if '--module' in sys.argv: a = [x for x in a if x != module]; canary = a[0]; events = int(a[1]); seed = int(a[2]) if len(a) > 2 else 1
    else: subprocess.run(['sh', HERE + '/../../kernel/make.sh', canary, module], check=True, stdout=subprocess.DEVNULL)
    subprocess.run([canary, 'object', module, '-o', d + '/kernel.o'], check=True); open(d + '/kernel.h', 'wb').write(subprocess.run([canary, 'header', module], check=True, stdout=subprocess.PIPE).stdout)
    subprocess.run(['gcc', '-O2', '-g', '-fPIC', '-shared', '-I' + d, HERE + '/harness.c', d + '/kernel.o', '-o', d + '/kernel.so'], check=True)
    sys.exit(acts.go(d + '/kernel.so', events, seed))
