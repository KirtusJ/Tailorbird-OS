#!/usr/bin/env python3
"""A program in a stall asks all the time that its window comes to the front, and opens new ones. What a person types for the terminal, and what they
type while the checkweighman asks, must not reach it.

keys.py HUMBOLDT KERNEL.canary"""
import os, subprocess, sys, time
os.chdir(os.path.dirname(os.path.abspath(__file__)) + '/..'); sys.path.insert(0, 'tests')
from vm import VM, OUT, disk
H, K = [os.path.abspath(x) for x in sys.argv[1:3]]; bad = []; os.makedirs(OUT, exist_ok=True)
def say(ok, w): print('good ' if ok else 'WRONG', w, flush=True); ok or bad.append(w)
s = open('system.txt').read(); first = 'program start programs/start.txt'; assert s.count(first) == 1
if open(K, 'rb').read() != open('kernel.canary', 'rb').read(): subprocess.run(['cp', K, 'kernel.canary'], check=True)
open('keys.list', 'w').write(s.replace(first, 'program start tests/programs/thief.txt\nprogram start_ programs/start.txt\nprogram grab tests/programs/grab.txt\nfile sample tests/programs/sample.txt'))
r = subprocess.run([H, 'run', 'build.txt', 'keys.list', '--read', '.', '--allow', 'programs', '--allow', 'log', '--memory', '1800000000', '--steps', '1000000000000', '--output', OUT + 'keys.img'], capture_output=True, text=True); os.remove('keys.list')
if r.returncode: sys.exit(r.stdout[-300:] + r.stderr[-300:])
v = VM(disk(OUT + 'keys.img'), name='keys'); stolen = lambda: v.log().count('KEYS: stolen')
say(v.until('KEYS: the thief is here', 120), 'it starts'); time.sleep(3)
v.key('meta_l'); time.sleep(.5); v.type('term'); v.key('ret'); time.sleep(2); a = stolen(); v.type('list'); time.sleep(1); say(stolen() == a, f'typed for the terminal: {stolen() - a} keys went to the thief')
say(v.until('KEYS: proposed', 60), 'something is proposed'); time.sleep(8); a = stolen(); v.type('yes'); v.key('ret'); time.sleep(1); v.picture().save(OUT + 'keys.png'); say(stolen() == a, f'typed while the checkweighman asks: {stolen() - a} keys went to the thief')
say('stopped' not in v.log(), 'nothing stopped'); v.end(); print(f'{len(bad)} wrong'); sys.exit(bool(bad))
