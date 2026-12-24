#!/usr/bin/env python3
"""Every instruction that needs the rights of the processor, in the bytes that go into the image. usage: rights.py HUMBOLDT [LIST]
HUMBOLDT is the command that builds, kernel.canary has to be here. Two witnesses that share nothing with Humboldt's assembler: GNU as makes the gate from the same
text, and has to come to the same bytes; Capstone reads the bytes of the image. LIST (gate/rights.txt) has a line for each: `what | where | how often | why`.
What is found has to be what stands there, no more and no less. Without LIST it prints what it found."""
import collections, os, re, struct, subprocess, sys, tempfile
import capstone as cs, capstone.x86 as x
os.chdir(os.path.dirname(os.path.abspath(__file__)) + '/../..'); H = os.path.abspath(sys.argv[1]); D = tempfile.mkdtemp()
run = lambda *a: subprocess.run(a, capture_output=True, text=True)
r = run(H, 'run', 'build.txt', 'system.txt', '=gate', '--read', '.', '--allow', 'programs', '--allow', 'log', '--memory', '1800000000', '--steps', '1000000000000', '--output', D + '/gate'); r.returncode and sys.exit(r.stderr)
G = open(D + '/gate', 'rb').read(); K = open('kernel.canary', 'rb').read(); u = lambda o: struct.unpack_from('<I', K, o)[0]
nd, nf, nt, nl, code, data, notes, names = (u(i) for i in range(8, 40, 4)); r64 = lambda n: (n + 63) // 64 * 64; first = r64(64 + 4 * nd + 16 * nf + 24 * nt + 8 * nl); klen = r64(code) + data
at = r64(r64(first + r64(code) + data) + notes); F = []
for i in range(nf):
    n = K[at]; name = K[at + 1:at + 1 + n].decode(); at += 1 + n; k = K[at]; at += 1
    for _ in range(k): at += 1 + K[at]
    F.append((u(64 + 4 * nd + 16 * i), name))
F.sort(); O = {n: a for a, n in F}
# ---- The first witness: the same bytes from GNU
# GNU reads the blanks in the inputs of a macro otherwise, and wants to know numbers before they are used: the macro is written out, and the names that are set come first
s = open('gate/gate.s').read(); need = re.findall(r'O_(\w+)', s); s = re.sub(r'(?m)^(\s+)big(\s+)(\w+), ([^#\n]+)', r'\1movabs\2\3, OFFSET (\4)', s); s = re.sub(r'(?m)(mov\s+qword ptr .*), REGIONS$', r'\1, OFFSET REGIONS', s); start, stop_ = struct.unpack_from('<QQ', G, 16)
s = s.replace('.set STACKS, DATAEND - top', f'.set STACKS, {stop_}').replace('(DATABASE - top) / 4096', str(start // 4096)).replace('(DATAEND - top) / 8', str(stop_ // 8)); open(D + '/g.s', 'w').write(s)      # three places it cannot know by itself
r = run('as', '--64', '-o', D + '/o', D + '/g.s', f'--defsym=KLEN={klen}', *[f'--defsym=O_{n}={O[n]}' for n in dict.fromkeys(need) if n in O]); r.returncode and sys.exit(r.stderr)
r = run('ld', '-T', 'gate/gate.ld', '-o', D + '/elf', D + '/o'); run('objcopy', '-O', 'binary', '-j', '.text', '-j', '.data', D + '/elf', D + '/bin'); B = bytearray(open(D + '/bin', 'rb').read()); B[4096:4096 + klen] = K[first:first + klen]
n = min(len(B), len(G)); bad = [i for i in range(n) if B[i] != G[i]]
S = sorted((int(a, 16), s) for a, t, s in (l.split() for l in run('nm', D + '/elf').stdout.splitlines() if len(l.split()) == 3) if t in 'tT'); T = {s: a for a, s in S}
print(f'GNU as and Humboldt: {n} bytes compared, {len(bad)} differ' + (f', first at {bad[0]:#x}' if bad else ''), '' if len(B) == len(G) else f'(lengths {len(B)} and {len(G)}; the rest is zero: {not any(B[n:]) and not any(G[n:])})')
# ---- The second: which instructions are there?
RIGHTS = {'hlt', 'lgdt', 'lidt', 'lldt', 'ltr', 'lmsw', 'clts', 'invd', 'wbinvd', 'wbnoinvd', 'invlpg', 'invpcid', 'rdmsr', 'wrmsr', 'xsetbv', 'xsaves', 'xrstors', 'swapgs', 'sysret', 'sysretq', 'sysexit', 'cli', 'sti', 'in', 'out', 'insb', 'insw', 'insd', 'outsb', 'outsw', 'outsd', 'clac', 'stac', 'iret', 'iretd', 'iretq', 'rdpmc', 'monitor', 'mwait', 'rsm', 'vmcall', 'vmlaunch', 'vmxon', 'getsec', 'encls', 'retfq', 'sgdt', 'sidt', 'sldt', 'smsw', 'str', 'syscall', 'sysenter', 'int', 'int1', 'int3', 'rdtsc', 'rdtscp', 'pushfq', 'popfq'}
# of these some do not need rights, but change or tell something that programs should not have: they are listed too
def reads(b, base, bits=cs.CS_MODE_64):
    c = cs.Cs(cs.CS_ARCH_X86, bits); c.detail = True; return list(c.disasm(b, base))
def special(i):
    ops = [i.reg_name(o.reg) for o in i.operands if o.type == x.X86_OP_REG]; m = i.mnemonic.replace('lock ', '').replace('rep ', '').split()[-1]
    if m.startswith('mov') and any(re.fullmatch(r'(cr|dr)\d+', o) for o in ops): c = next(k for k, o in enumerate(ops) if re.fullmatch(r'(cr|dr)\d+', o)); return ('mov to ' if c == 0 else 'mov from ') + ops[c]
    if m == 'mov' and i.operands and i.operands[0].type == x.X86_OP_REG and ops[0] in ('ss', 'ds', 'es', 'fs', 'gs'): return 'mov to ' + ops[0]
    if m in RIGHTS or cs.CS_GRP_PRIVILEGE in i.groups: return m
end = next(a for a, s in S if s == 'KMOD') + klen; found = collections.Counter(); odd = []; read = 0
goes = set()
def sweep(b, base, where, bits=cs.CS_MODE_64):
    global read
    b = b.rstrip(b'\xcc')                                # what fills the gaps
    got = reads(b, base, bits); done = got[-1].address + got[-1].size - base if got else 0
    if done < len(b) and b[done:].strip(b'\0\xcc\x90'): odd.append((where, hex(base + done), b[done:done + 8].hex()))
    for i in got:
        s = special(i); read += 1
        if i.operands and i.operands[0].type == x.X86_OP_IMM and (cs.CS_GRP_JUMP in i.groups or cs.CS_GRP_CALL in i.groups): goes.add(i.operands[0].imm)
        if s: found[s, where] += 1
F.append((code, ''))
for (a, name), (b, _) in zip(F, F[1:]): sweep(G[4096 + a:4096 + b], 4096 + a, 'kernel ' + name)
kernel = sum(found.values()); kread = read
text = [(a, s) for a, s in S if a >= end or s == 'top']; stop = struct.unpack_from('<Q', G, 16)[0]; low, high = T['FIRSTSTEPS'], T['FIRSTEND']; f32 = T['FIRST32']; f64 = T['FIRST64']; gdt = T['FIRSTGDT']
# Texts and tables that stand behind the code. That nothing jumps into them is looked at below
DATA = {'DOORAT', 'GOPID', 'RNGID', 'ACPIID', 'SILENT', 'SERIAL', 'HELLO', 'FIVE', 'SMALL', 'NOBOOT', 'NOFIRST', 'NOANSWER', 'GATEFAULT', 'OOPS', 'EXITS', 'GDT'}; tables = []
for (a, s), (b, _) in zip(text, text[1:] + [(stop, '')]):
    if s == 'top': sweep(G[a:a + 5], a, 'top'); continue
    if low <= a < high: continue
    if s in DATA: tables.append((a, min(b, stop))); continue
    sweep(G[a:min(b, stop)], a, s)
sweep(G[low:f32], low, 'FIRSTSTEPS', cs.CS_MODE_16); sweep(G[f32:f64], f32, 'FIRSTSTEPS', cs.CS_MODE_32); sweep(G[f64:gdt], f64, 'FIRSTSTEPS')
into = [hex(g) for g in goes if any(a <= g < b for a, b in tables)]; assert not into, into
print(f'{read} instructions read, {kread} of them in the {nf} functions of the kernel, where {kernel} need rights. Places that are no code: {odd or "none"}')
# ---- Bytes that would be one of these if somebody jumped into the middle of an instruction: counted, since only a jump that goes astray leads there
hid = sum(1 for i in range(4096, stop) for c in [reads(G[i:i + 15], i)[:1]] if c and special(c[0])) - sum(found.values()); print(f'{hid} more places where the middle of something else reads like one')
lines = collections.defaultdict(int)
for (w, s), k in found.items(): lines[w, s] += k
if len(sys.argv) < 3: [print(f'{w} | {s} | {k} |') for (w, s), k in sorted(lines.items())]; sys.exit()
said = {}
for l in open(sys.argv[2]):
    if l.strip() and l[0] != '#': w, s, k, why = (p.strip() for p in l.split('|')); assert why, l; assert (w, s) not in said, l; said[w, s] = int(k)
wrong = [f'found and not listed: {k} {v}' for k, v in lines.items() if said.get(k) != v] + [f'listed and not found: {k}' for k in said if k not in lines]
print('\n'.join(wrong) or f'the list is right: {len(said)} lines, {sum(said.values())} instructions'); sys.exit(bool(wrong or bad or kernel or odd))
