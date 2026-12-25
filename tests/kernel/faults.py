#!/usr/bin/env python3
"""Whether model.py would notice a mistake: each of these is put into a copy of the kernel, one at a time. What the checker refuses is said too.
usage: faults.py CANARY [EVENTS] [words of the names of some]"""
import os, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); CANARY = sys.argv[1]; N = sys.argv[2] if len(sys.argv) > 2 else '150000'
FAULTS = [
 ('an old term is good enough for a grant', 'stalls.txt', '    y = k[i + GSEASON]\n    if x != y -> next', '    y = k[i + GSEASON]'),
 # That a halted stall cannot act has two guards: whoever asked is gone with it, and commit looks again. Without the second alone nothing can be noticed
 ('a grant is never used up', 'stalls.txt', '    x -= 1\n    k[i + GUSES] = x', '    k[i + GUSES] = x'),
 ('the folder /work allows /workshop', 'stalls.txt', '    if y == 47 -> yes\n  link no', '    -> yes\n  link no'),
 ('contents are not compared', 'stalls.txt', '    x = same_contents(k, i)\n    if x == 0 -> next\n', ''),
 ('a purse has no end', 'stalls.txt', '    if n > c -> no\n    b += 1', '    b += 1'),
 ('somebody else can answer', 'stalls.txt', '    x = k[r + TO]\n    if x != p -> none\n', ''),
 ('somebody who was not heard yet gets an answer', 'stalls.txt', '    if y == q -> none\n', ''),
 ('a short program is taken for a name', 'begin.txt', '    if x == 2 -> itself\n', ''),
 ('rights are not cut to those of the parent', 'begin.txt', '    y = k[y + RIGHTS]\n    x &= y\n', '    y = k[y + RIGHTS]\n'),
 ('a program in a stall can be a server', 'begin.txt', '    x &= 0x1ffffff\n', ''),
 ('out of a stall into another', 'begin.txt', '    if x != 0 -> no\n    y = k[r + RIGHTS]\n    y &= OPENS\n    if y == 0 -> no\n', ''),
 ('the receiver is not asked', 'begin.txt', '    if yes != 1 -> refused\n', ''),
 ('code can be changed', 'begin.txt', '    x |= PRESENT\n    x |= USERS\n', '    x |= PRESENT\n    x |= USERS\n    x |= WRITES\n'),
 ('something is left for the next one before the receiver', 'begin.txt', '    less(k, t, JUDGE, HEAP, x)\n', ''),
 ('a lent sheet can be written although it was lent to be read', 'lend.txt', '    x = WRITES if how != 1 else 0', '    x = WRITES if how != 3 else 0'),
 ('whoever a sheet was lent to keeps it', 'end.txt', '    lose(k, t, g, d)\n    m += 1', '    m += LEAFMAX'),
 ('frames are lost', 'end.txt', '    f = x >> 12\n    f &= 0xffffff\n    unframe(k, f)', '    f = x >> 12\n    f &= 0xffffff'),
 ('a driver can see the memory of others', 'devices.txt', '    if x != 0 -> none\n    n = k[LENDER]', '    n = k[LENDER]'),
 ('a core is not called back', 'end.txt', '    x = g.shoot(y)\n    return 1', '    return 1'),
 ('the memory a process has is not cleared', 'memory.txt', '    x = g.zero(w)\n', ''),
 ('a folder begins with that of the parent, and that is enough', 'begin.txt', '    if d == 0 -> done\n    if d == 47 -> done\n', '    -> done\n'),
 ('no journal of an end', 'end.txt', '    x = entry_of(k, s, y, 0, reason, 0)\n', ''),
 ('one waiter is forgotten when time is over', 'process.txt', '    soon = soon if', '    soon = soon if'),
 ('signs keep questions away', 'power.txt', '    k[r + TURN] = 1\n', ''),
 ('stalls wait for ever', 'power.txt', '    if x >= WAITEDMAX -> front\n', ''),
 ('what all share is taken apart with the first process that ends', 'end.txt', '    t[i + 14] = 0\n', ''),
 ('what all share can be changed', 'boot.txt', '    x |= USERS\n    x |= PRESENT\n    t[j] = x', '    x |= 7\n    t[j] = x'),
 ('one in a stall can have all sheets', 'sheets.txt', '    if x >= HELDSTALL -> none\n', ''),
 ('stalls can take the last sheets', 'sheets.txt', '    if x >= LEAFSTALLS -> none\n', ''),
 ('a sheet given back still counts', 'sheets.txt', '    x -= 1\n    k[r + HELD] = x', '    k[r + HELD] = x'),
 ('the last of a level is served first', 'event.txt', '    behind(k, p)\n    return\n  link goes_on', '    ahead(k, p)\n    return\n  link goes_on'),
 ('the kernel believes what a program says about its heap', 'message.txt', '    e = x if x < e else e\n', ''),
 ('what a program calls its heap can begin anywhere', 'message.txt', '    if a < HEAP -> none\n', ''),
 ('programs in stalls start although the journal is full', 'begin.txt', '    if y > 832 -> no\n', ''),
 ('a refusal is written although the journal is full', 'stalls.txt', '    if x > 960 -> full\n    i = s << 6', '    i = s << 6'),
 ('the grants of whoever had the stall before can be read', 'rooms.txt', '    x = k[b + 1]\n    y = k[r + TERM]\n    if x == y -> yes\n    -> no\n', '    -> yes\n'),
 ('an old token gets the result of another process', 'power.txt', '    x = k[r + SERIAL]\n    y = a >> 8\n    if x != y -> no\n', ''),
 ('a driver can see the interrupt controller of the processor', 'boot.txt', '    range(k, x, y)\n    map_read(k)', '    map_read(k)'),
 ('a driver can see what UEFI still needs', 'boot.txt', '    if x == 6 -> ours\n', ''),
 ('a folder written with / at its end is not one', 'begin.txt', '    if c == 47 -> done\n    n = x + i', '    n = x + i'),
 ('an interrupt goes to nobody', 'event.txt', '    sign(k, t, g, p, b)\n  link done\n    return\n\n# what: 0', '  link done\n    return\n\n# what: 0'),
]
noticed = missed = refused = 0
# With no mistake in it, all has to be well. Otherwise what is noticed below may be a mistake of the test
r = subprocess.run([sys.executable, HERE + '/model.py', CANARY, '20000', '7'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
if r.returncode: print('the kernel as it is does not pass:', r.stdout.strip()[-300:]); sys.exit(1)
for name, file, old, new in FAULTS:
    if len(sys.argv) > 3 and not any(w in name for w in sys.argv[3:]): continue
    if old == new: continue
    d = tempfile.mkdtemp(); shutil.copytree(HERE + '/../../kernel', d + '/kernel'); p = d + '/kernel/' + file; s = open(p).read()
    if s.count(old) != 1: print(f'this text is not there once ({s.count(old)}): {name}'); missed += 1; continue
    open(p, 'w').write(s.replace(old, new)); r = subprocess.run(['sh', d + '/kernel/make.sh', CANARY, d + '/k.canary'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if not os.path.exists(d + '/k.canary'): refused += 1; print('refused by the checker:', name, '--', r.stdout.strip().splitlines()[0][:150])
    else:
        # chance decides what is tried, so one beginning is not enough
        for seed in ('7', '8', '21', '83', '93', '5', '90', '72', '3'):
            r = subprocess.run([sys.executable, HERE + '/model.py', CANARY, N, seed, '--module', d + '/k.canary'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True); l = (r.stdout.strip().splitlines() or [f'signal {-r.returncode}'])[-1]
            if r.returncode: break
        if r.returncode: noticed += 1; print('noticed:', name, '--', l[:150])
        else: missed += 1; print('NOT NOTICED:', name)
    shutil.rmtree(d); sys.stdout.flush()
print(f'{noticed} noticed by the model, {refused} refused by the checker, {missed} missed'); sys.exit(missed > 0)
