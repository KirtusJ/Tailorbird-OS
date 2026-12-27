#!/usr/bin/env python3
"""Files of settings that are cut off, full of noise, empty or huge: the system has to start all the same, no part may stop, and it has to answer.
damaged_settings.py HUMBOLDT KERNEL.canary [HOW MANY] [SEED]"""
import os, random, re, shutil, subprocess, sys, tempfile, time
from vm import VM, disk
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); H, K = (os.path.abspath(x) for x in sys.argv[1:3]); HOW = int(sys.argv[3]) if len(sys.argv) > 3 else 6; seed = int(sys.argv[4]) if len(sys.argv) > 4 else 1; d = tempfile.mkdtemp()
GOOD = {'desk': b'theme\0dark\0zone\0-480\0layout\0us\0', 'models': b'home|openai|http://10.0.2.2:8080/v1/chat/completions|test|8000\n', 'firewall': b'allow in mcp 10.0.2.2 7332\ndeny out web * 80\n', 'made': b'/notes/plan.txt|text|Plan\n/apps/x|app|X\n',
        'voice': b'plain', 'mcp': b'token=0123456789abcdef\n', 'taylor': b'stay', 'rounds': b'30', 'names': b'10.0.2.2 home\n', '../kept/index': b'1|/notes/plan.txt|text|Plan|1766600000000\n'}
def damaged(r, b):
    k = r.randrange(9)
    if k == 0: return b''
    if k == 1: return b[:r.randrange(len(b))]
    if k == 2: return bytes(r.randrange(256) for _ in range(r.randrange(1, 300)))
    if k == 3: return bytes(r.choice(b'\0\n|:=/ ') for _ in range(r.randrange(1, 60)))
    if k == 4: b = bytearray(b); b[r.randrange(len(b))] = r.randrange(256); return bytes(b)
    if k == 5: return b * r.randrange(2, 400)
    if k == 6: return b'x' * r.choice([1, 63, 64, 65, 255, 256, 5000, 70000])
    if k == 7: return b.replace(r.choice([b'\n', b'|', b'\0', b' ']), b'')
    return b + b.rstrip(b'\n\0')
bad = 0; os.chdir(R); shutil.copyfile(K, 'kernel.canary') if os.path.abspath('kernel.canary') != K else None
for n in range(HOW):
    r = random.Random(seed * 1000 + n); files = {f: damaged(r, b) for f, b in GOOD.items()}; l = open('system.txt').read()
    for i, (f, b) in enumerate(files.items()): open(f'{d}/{i}', 'wb').write(b); shutil.copyfile(f'{d}/{i}', f'tests/console/tmp{i}'); l += f"file {'new/settings/' + f if '..' not in f else 'new/kept/index'} tests/console/tmp{i}\n"
    open('damaged.list', 'w').write(l); q = subprocess.run([H, 'run', 'build.txt', 'damaged.list', '--read', '.', '--allow', 'programs', '--allow', 'log', '--memory', '1800000000', '--steps', '1000000000000', '--output', d + '/i.img'], capture_output=True, text=True)
    if q.returncode: print(q.stdout[-300:], q.stderr[-300:]); bad += 1; break
    v = VM(disk(d + '/i.img'), name='damaged'); up = v.until('ready after', 60); time.sleep(2); v.open('settings'); time.sleep(1); v.open('tailorbird'); time.sleep(2); [(v.click(116 + x, 112), time.sleep(.7)) for x in (707, 787, 862, 944, 624)]; v.click(416, 699); v.type('take it back\n'); time.sleep(1); v.type('a timer\n'); time.sleep(2); p = v.picture().convert('RGB'); v.end()
    s = [x for x in v.log().splitlines() if 'stopped' in x and 'backdrop stopped: 43' not in x]      # the desk ends that one itself when the colours change
    shown = len(set(p.resize((64, 40)).get_flattened_data())) > 40
    if not up or s or not shown: bad += 1; print(f'seed {seed}, {n}: started {bool(up)}, {s[:3]}, shown {shown}'); [print('  ', f, len(b), b[:90]) for f, b in files.items()]
for f in os.listdir('tests/console'):
    if f.startswith('tmp'): os.remove('tests/console/' + f)
os.remove('damaged.list'); shutil.rmtree(d); print(f'{n + 1} systems with damaged settings, {bad} wrong'); sys.exit(bad > 0)
