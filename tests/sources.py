#!/usr/bin/env python3
"""system.txt ends with the sources of the system, so that it can be read and built on itself. This brings that list up to date. With --check it only says whether every source is in it.
The Shop is left out of the image on purpose, and so are its texts: acr/joined/README.md says why.
What is no program, library or part of the gate (pictures, texts, the kernel) stays as it stands there."""
import os, sys
SHOP = {'programs/shop.txt', 'programs/shopper.txt', 'programs/shopline.txt', 'programs/store.txt', 'lib/shop.txt', 'lib/bring.txt'}
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); head, tail = open('system.txt').read().split('# sources\n'); have = tail.splitlines()
want = [f'file {d}/{f} {d}/{f}' for d in ('lib', 'programs', 'gate') for f in sorted(os.listdir(d)) if f.endswith('.txt') and f != 'rights.txt' or f in ('gate.s', 'gate.ld')]
want = [l for l in want if l.split()[1] not in SHOP]
missing = [l for l in want if l not in have]; gone = [l for l in have if l.startswith('file ') and (not os.path.exists(l.split()[2]) or l.split()[1] in SHOP) and l.split()[2] != 'kernel.canary']
if '--check' in sys.argv: sys.exit('\n'.join(['system.txt is not up to date: run tests/sources.py'] + ['missing: ' + l for l in missing] + ['no such file: ' + l for l in gone]) if missing or gone else 0)
open('system.txt', 'w').write(head + '# sources\n' + '\n'.join([l for l in have if l not in gone] + missing) + '\n')
