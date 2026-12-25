"""pages.py IMAGE [TIMES]: looks from outside at what each program can reach. While the system is used, the emulator is stopped
several times and all of its memory is read. From there the page tables of every program are followed as the processor would.
At no moment may there be a page that a program can write and run, a page of the gate, the kernel or a page table that a program can
touch, or a page that two programs see, except where lent sheets lie, and the functions in Canary that all share, which nobody can write. Where the kernel keeps its list of
processes is found by looking for their names; the places in it are from kernel/layout.txt."""
import collections, mmap, random, struct, sys
from vm import *
HIGH, PROCS, STATE, NAME, TOP, STALL = 0xffffffff80000000, 8192, 0, 32, 30, 27; REGISTERS = 131072; BASE = 0x200000000; SHEETS = range(BASE + 0x80000000, BASE + 0xa0000000); MEMORY = 768; M = 0xffffffffff000
def look(ram, cr3):
    """Every process: its pages as virtual address -> (physical address, a program can use, write, run it), all page tables, and the pages of gate and kernel"""
    tables = set()
    def walk(table, level, base, bits, out):
        tables.add(table & M)
        for i, e in enumerate(struct.unpack_from('<512Q', ram, table & M)):
            if not e & 1: continue
            u, w, x = bits[0] and e >> 2 & 1, bits[1] and e >> 1 & 1, bits[2] and not e >> 63; a = base + (i << 12 + 9 * level)
            if level == 0 or e >> 7 & 1 and level < 3: out.append((a if a < 1 << 47 else a | 0xffff << 48, e & M & -1 << 12 + 9 * level, u, w, x, 1 << 9 * level))
            else: walk(e, level - 1, a, (u, w, x), out)
    now = []; walk(cr3, 3, 0, (1, 1, 1), now); own = {a: p for a, p, u, w, x, n in now if a >= HIGH and n == 1}; own |= {a + i * 4096: p + i * 4096 for a, p, u, w, x, n in now if a >= HIGH and 1 < n < 1 << 18 for i in range(n)}
    word = lambda k, i: struct.unpack_from('<Q', ram, own[k + (i * 8 & -4096)] + (i * 8 & 4095))[0] if k + (i * 8 & -4096) in own else 0
    at = [k for k in own if word(k, PROCS + 128 + NAME) == int.from_bytes(b'start', 'little') and any(word(k, PROCS + q * 128 + NAME) == int.from_bytes(b'screen', 'little') for q in range(2, 12))]; assert len(at) == 1, at; k = at[0]; cells = {}
    for q in range(1, 128):
        r = PROCS + q * 128
        if word(k, r + STATE) not in (0, 7) and word(k, r + TOP): cells[q] = []; walk(word(k, REGISTERS + q * 512 + 18), 3, 0, (1, 1, 1), cells[q])
    names = {q: b''.join(struct.pack('<Q', word(k, PROCS + q * 128 + NAME + i)) for i in range(4)).split(b'\0')[0].decode() for q in cells}
    return cells, tables, set(own.values()), names
v = VM(disk(sys.argv[1]), name='pages', memory=MEMORY); v.until('ready after'); time.sleep(1); v.open('term'); time.sleep(1); random.seed(3); bad = collections.Counter(); seen = hall = both = most = lent = pages = 0; TIMES = int(sys.argv[2]) if len(sys.argv) > 2 else 12
for n in range(TIMES):
    if n < 6: v.open(('clock', 'system', 'files', 'text', 'web', 'pictures')[n])
    for _ in range(random.randrange(20)): random.choice([lambda: v.move(random.randrange(1200), random.randrange(700)), lambda: v.key(random.choice(['a', 'down', 'ret', 'alt-tab'])), lambda: time.sleep(random.random() * .05)])()
    if n % 3 == 2: v.key('meta_l-t'); time.sleep(.4 + random.random() * .3)      # a program starts at this moment
    v.do('stop'); r = v.do('info registers'); f = v.name + '.ram'; v.do(f'pmemsave 0 {MEMORY << 20} "{f}"'); v.do('cont'); reg = lambda k: int(re.search(k + r'=(\w+)', r)[1], 16)
    with open(f, 'rb') as o, mmap.mmap(o.fileno(), 0, prot=mmap.PROT_READ) as ram: cells, tables, gate, names = look(ram, reg('CR3'))
    os.remove(f); seen += 1; most = max(most, len(cells)); users = collections.defaultdict(list)
    for c, l in cells.items():
        for a, p, u, w, x, size in l:
            if w and x: bad['writable and executable'] += 1; print('writable and executable', c, hex(a))
            if not u: continue
            if a >= 1 << 47: bad['the upper half is open'] += 1
            for q in range(p, p + size * 4096, 4096) if size == 1 else (): users[q].append((c, a, w, x)); pages += 1
            if size > 1 and any(p <= t < p + size * 4096 for t in tables | gate): bad['a large page over the gate or a table'] += 1
    for q, l in users.items():
        if q in tables or q in gate: bad['the gate or a table'] += 1; print('the gate or a table', hex(q), l)
        if len({c for c, *_ in l}) > 1:
            if all(a in SHEETS for _, a, _, _ in l): lent += 1; both += sum(w for *_, w, _ in l) > 1
            elif len({c for c, *_ in l}) == len(cells) and len({a for _, a, _, _ in l}) == 1 and not any(w for *_, w, _ in l): hall += 1      # the functions that all share
            else: bad['seen by two'] += 1; print('seen by two', hex(q), [(names[c], hex(a), w, x) for c, a, w, x in l]) if bad['seen by two'] < 9 else 0
v.end(); print('CR0.WP', reg('CR0') >> 16 & 1, 'SMEP', reg('CR4') >> 20 & 1, 'SMAP', reg('CR4') >> 21 & 1, 'UMIP', reg('CR4') >> 11 & 1, 'NX', reg('EFER') >> 11 & 1)
print(seen, 'moments, up to', most, 'programs,', f'{pages:,} pages of programs looked at,', f'{lent:,} seen by two because they are lent,', f'{both:,} of those written by both, {hall:,} the shared functions. Wrong:', dict(bad) or 0); sys.exit(bool(bad) or most < 15 or not reg('CR0') >> 16 & 1 or not reg('CR4') >> 20 & 1)
