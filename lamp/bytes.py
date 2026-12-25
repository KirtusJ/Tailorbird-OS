#!/usr/bin/env python3
"""Puts the bytes of loops.s into heads.txt and prints the result, for make.sh. The assembler is GNU as for now: the one of Humboldt does not know
the instructions with VEX yet."""
import os, re, subprocess, sys, tempfile
H = os.path.dirname(os.path.abspath(__file__)); o = tempfile.mktemp(); b = o + '.bin'
subprocess.run(['as', '--64', H + '/loops.s', '-o', o], check=True); subprocess.run(['objcopy', '-O', 'binary', '-j', '.text', o, b], check=True)
at = sorted((int(l.split()[0], 16), l.split()[2]) for l in subprocess.run(['nm', o], capture_output=True, text=True, check=True).stdout.splitlines()); d = open(b, 'rb').read()
where = {n: d[a:at[i + 1][0]] for i, (a, n) in enumerate(at[:-1])}; os.remove(o); os.remove(b)
def put(m): x = where[m[2]].hex(); return '\n'.join(m[1] + x[i:i + 128] for i in range(0, len(x), 128))
sys.stdout.write(re.sub(r'^( +on x86-64 )@(\w+)$', put, open(H + '/heads.txt').read(), flags=re.M))
