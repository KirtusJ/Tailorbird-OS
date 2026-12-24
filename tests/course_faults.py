#!/usr/bin/env python3
"""Mistakes put into copies of engine/course.txt. The judge has to notice all of them. course_faults.py CANARY"""
import os, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); t = open(ROOT + '/engine/course.txt').read(); d = tempfile.mkdtemp(); missed = 0
for name, a, b in [('programs are not tried', '    if x > 2 -> good\n', ''), ('tools without end', '    n -= 1\n    s[USES] = n\n', ''), ('repairs without end', '    n -= 1\n    s[TRIES] = n\n', ''),
    ('stop is not heard while it is weighed', '    if p >= DONE -> no\n    if p == 0 -> no\n    x = next(s, STOPPED)', '    if p >= WEIGH -> no\n    if p == 0 -> no\n    x = next(s, STOPPED)'), ('no is taken for yes', '    if a != 1 -> unwanted\n', ''),
    ('the critic is not heard', '    if a == 1 -> bad\n  link pass', '  link pass'), ('words below nothing', '    x = y if n < x else 0\n', '    x = y\n'), ('asked without words', '    if n < FEWEST -> dry\n', ''),
    ('the earlier one is forgotten', '    if x == 0 -> none\n    s[GOOD] = 0\n', '    -> none\n    s[GOOD] = 0\n'), ('something elsewhere sends asks a model to repair', '    if x != 1 -> none\n    n = s[TRIES]', '    n = s[TRIES]'), ('an answer is weighed', '    x = next(s, TELL)', '    x = next(s, WEIGH)'),
    ('a kind that does not exist', '    if sort > 8 -> what\n', '')]:
    if t.count(a) != 1: print('this text is not there once:', name); missed += 1; continue
    open(d + '/c.txt', 'w').write(t.replace(a, b)); r = subprocess.run([sys.executable, ROOT + '/tests/course.py', sys.argv[1]], env=dict(os.environ, COURSE=d + '/c.txt'), capture_output=True, text=True)
    l = (r.stderr.strip().splitlines() or ['?'])[-1]; print('noticed:' if r.returncode else 'NOT NOTICED:', name, '--', l[:110]); missed += not r.returncode
sys.exit(missed > 0)
