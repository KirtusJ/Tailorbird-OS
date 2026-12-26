#!/usr/bin/env python3
"""Has gate/gate.s the picture that tools/last_message.txt draws? last_message.py [HUMBOLDT] [make]
The tool is in Humboldt. This only lays its two libraries beside it, since `humboldt run` looks for them there. With `make` gate/gate.s is written."""
import os, shutil, subprocess, sys, tempfile
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); a = [x for x in sys.argv[1:] if x != 'make']; H = os.path.abspath(a[0] if a else os.environ.get('HUMBOLDT', R + '/../humboldt/humboldt')); d = tempfile.mkdtemp()
for f in ('tools/last_message.txt', 'lib/font.txt', 'lib/words.txt'): shutil.copy(R + '/' + f, d)
r = subprocess.run([H, 'run', d + '/last_message.txt', '=make' if 'make' in sys.argv else '=check', '--read', '.', '--write', 'gate', '--steps', '20000000000'], cwd=R, capture_output=True, text=True); shutil.rmtree(d)
print((r.stdout + r.stderr).strip()); sys.exit(r.returncode or 'other words' in r.stdout)
