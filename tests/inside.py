#!/usr/bin/env python3
"""Work in a stall asks every server for everything, with values of every kind. Nobody else may stop. inside.py HUMBOLDT KERNEL.canary"""
import os, re, sys
H, K = map(os.path.abspath, sys.argv[1:3]); os.environ['HUMBOLDT'] = H; sys.argv = ['run.py']; os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, 'tests')
from run import image
from vm import VM, disk, USER
i = image('inside', instead={'start': 'tests/programs/insides.txt', 'builder': 'tests/programs/inside.txt'}, add=['program start_ programs/start.txt'])
v = VM(disk(i), name='inside', memory=2000, more=USER); v.until('INSIDE DONE|NOTHING BEGAN|gate is shut|too often|builder stopped: 44', 540); l = v.log().replace('\r', ''); v.end()
m = re.search('INSIDE DONE: .*', l); bad = sorted({x for x in l.split('\n') if re.search('stopped|started again|gate is shut|too often|could not', x) and not x.startswith('builder stopped')})
print(m[0] if m else 'it did not come to its end: ' + l[-600:]); print('\n'.join(bad) or 'nobody else stopped'); sys.exit(bool(bad) or not m)
