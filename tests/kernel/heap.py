#!/usr/bin/env python3
"""Where the kernel puts an answer when a program says that its heap goes on somewhere else.

The first two words in the memory of a program say where its heap goes on and where it ends, and the program can write anything there. Here a
program in a stall names one place after the other and asks for 100 random bytes. Only inside of its own heap may anything come. Everywhere else
the answer has to be nothing, and what lies there has to stay as it is. model.py tries the same by chance, among all else.

usage: heap.py CANARY [--module FILE.canary]"""
import struct, subprocess, sys, tempfile
from model import *
import acts
HALLS = 0x180000000

def build(canary, module):
    d = tempfile.mkdtemp()
    if not module: module = d + '/kernel.canary'; subprocess.run(['sh', HERE + '/../../kernel/make.sh', canary, module], check=True, stdout=subprocess.DEVNULL)
    subprocess.run([canary, 'object', module, '-o', d + '/kernel.o'], check=True); open(d + '/kernel.h', 'wb').write(subprocess.run([canary, 'header', module], check=True, stdout=subprocess.PIPE).stdout)
    subprocess.run(['gcc', '-O2', '-fPIC', '-shared', '-I' + d, HERE + '/harness.c', d + '/kernel.o', '-o', d + '/kernel.so'], check=True); return d + '/kernel.so'

def someone(so):
    """A machine in which a program in a stall runs that may ask for random bytes and has a sheet that was lent to it to be read"""
    for seed in range(1, 400, 2):
        l = acts.Life(so, seed); l.logged = 0; l.ports = {}; l.seen_judge = False
        for s in l.m.stalls: s.tight = False
        try:
            while l.events < 9000:
                l.step()
                for core, p in enumerate(l.m.run):
                    q = l.m.p[p] if p else None
                    if q and p != JUDGE and q.stall and q.rights >> 1 & 1 and q.limit > 1000 and q.doomed is None and l.real.k[356] and any(s.sort == 2 and s.how == 1 for s in q.sheets) and any(s.sort == 1 for s in q.sheets): return l, core, q
        except Wrong: pass
    raise SystemExit('no such program came up')

a = [x for x in sys.argv[1:] if x != '--module']; so = build(a[0], a[1] if len(a) > 1 else None)
life, core, q = someone(so); real, k, p = life.real, life.real.k, q.n; now = life.m.now
lent = next(s for s in q.sheets if s.sort == 2 and s.how == 1); own = next(s for s in q.sheets if s.sort == 1); end = HEAP + (q.limit << 12)
shared = lambda: [real.t[((k[374] - k[25]) >> 12) * 512 + i] for i in range(512)]
PLACES = [('its heap', q.top + 7 & -8, True), ('its code', CODE + 64, False), ('the functions that all programs share', HALLS, False), ('behind those functions', HALLS + 0x200000, False), ('a sheet it may only read', lent.place, False),
          ('a sheet of its own', own.place, False), ('its stack', STACK, False), ('its program', FILE, False), ('the first frames', 0x10080, False), ('just before its heap', HEAP - 8, False), ('the end of its heap', end - 64, False), ('behind its heap', end + 4096, False),
          ('behind all of its memory', SPACE, False), ('the last place there is', M64 - 63, False)]
wrong = 0
for name, a, good in PLACES:
    before = real.read(p, a, 100) if a < SPACE - 100 else None; way = shared(); real.write(p, 0, struct.pack('<2Q', a, SPACE - 1))
    now += 1000
    for i, w in enumerate([1, 1, 100, 0, 0, 0, 1 << 30]): k[CPUS + core * 64 + 8 + i] = w
    real.l.do_event(core, 2, now); kind, value = real.regs(p, 3), real.regs(p, 0)
    after = real.read(p, a, 100) if a < SPACE - 100 else None; changed = before != after or way != shared()
    ok = (kind == 2 and changed) if good else (kind == 0 and not changed); wrong += not ok
    print(f'{"good " if ok else "WRONG"} {name}: ' + ('an answer came' if kind == 2 else 'no answer') + (', and something was written there' if changed else ''))
    for _ in range(2000):                    # until it runs again
        if k[CPUS + core * 64] == p: break
        now += 20000000; real.l.do_event(core, 1, now)
    else: raise SystemExit('it does not run any more')
print(f'{len(PLACES)} places, {wrong} wrong'); sys.exit(wrong > 0)
