#!/usr/bin/env python3
"""A conversation with the model that a release brings, in the whole system, without a network.
lamp_talk.py IMAGE [MEMORY in MiB] [CORES] [SECONDS] [KVM]     IMAGE from: with_model.sh ... console"""
import os, re, sys, time
from vm import VM, disk
image = sys.argv[1]; mem = int(sys.argv[2]) if len(sys.argv) > 2 else 3000; cores = int(sys.argv[3]) if len(sys.argv) > 3 else 2; most = float(sys.argv[4]) if len(sys.argv) > 4 else 500
v = VM(disk(image, os.environ.get('DISK', 'nvme')), more='-nic none', memory=mem, cores=cores, name='lamp')
if not v.until('console ready', 120): print(v.log()[-800:]); sys.exit('it did not start')
v.connect(); a = time.time(); v.line('network'); v.line('model lamp'); v.line(os.environ.get('ASK', 'what is a canary?')); seen = 0; lit = None; step = 10
while time.time() - a < most:
    t = v.told(); n = len(t)
    if n != seen: print(f'{time.time() - a:6.1f} s', repr(t[seen:])[:600], flush=True); seen = n
    if lit is None and 'lamp: lit' in v.log(): lit = time.time() - a
    if re.search(r'(?m)^(?:You asked|! ).*|\+ /notes', t) and 'later' not in t: time.sleep(2); break
    time.sleep(1)
    if time.time() - a > step: step += 20; v.line('lamp')
    # nothing more is written, and it has written before: the answer is over
    if lit and re.search(r'lamp: writing', t) and re.search(r'lamp: resting\s*(> )?$', t): break
l = v.log(); print('lit after', lit); print([x for x in l.splitlines() if 'stopped' in x or 'lamp:' in x or 'mistake' in x]); v.end()
