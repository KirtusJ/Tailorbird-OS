#!/usr/bin/env python3
"""The rules of the firewall (lib/wall.txt) against a second reading of them in Python, also with lines that end in 13 and 10. wall.py [ROUNDS] [SEED]"""
import os, random, re, shutil, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); H = os.environ.get('HUMBOLDT', ROOT + '/../humboldt/humboldt')
R = int(sys.argv[1]) if len(sys.argv) > 1 else 200; random.seed(int(sys.argv[2]) if len(sys.argv) > 2 else 1)
d = tempfile.mkdtemp(); [shutil.copy(f'{ROOT}/lib/{f}.txt', d) for f in ('wall', 'words')]; shutil.copy(ROOT + '/tests/programs/wall.txt', d + '/t.txt')
subprocess.run([H, 'make', d + '/t.txt', '--output', d + '/t.hb'], check=True, stdout=subprocess.DEVNULL)
SIDES = ['*', '10.*', '10.0.2.2', '10.0.*', 'example.org', '*.example.org', 'EXAMPLE.org', '10.evil.example', 'a.example.org', 'notexample.org', '1*', '', '192.168.1.7', '*7', 'web*']
PORTS = ['*', 'ping', '80', '443', '0', '99999', '123456', 'http', '-1', '']; WHO = ['*', 'web', 'terminal', 'stall', 'system', 'we*', '*b', 'WEB']
def rule():
    f = [random.choice(['allow', 'deny'] * 8 + ['Allow', '#']), random.choice(['in', 'out'] * 8 + ['both']), random.choice(WHO + ['*'] * 8), random.choice(SIDES + ['*'] * 6), random.choice(PORTS + ['*'] * 10)]
    if random.random() < .06: f.append('more')
    if random.random() < .06: f.pop()
    return random.choice(['', ' ', '\t']) + random.choice([' ', '  ', '\t']).join(f) + random.choice(['', ' ', '\r', ' \r'])
def fit(p, w):
    p, w = p.lower(), w.lower()
    if p == '*': return True
    if p[0] == '*': return w.endswith(p[1:])
    if p[-1] == '*': return w.startswith(p[:-1]) and not (p[0].isdigit() and re.search(r'[^0-9.]', w))
    return p == w
def judge(rules, q):
    for n, l in enumerate(rules, 1):
        f = re.split(r'[ \t\r]+', l.strip(' \t\r'))
        if len(f) != 5 or f[0] not in ('allow', 'deny') or f[1] not in ('in', 'out') or not re.fullmatch(r'\*|ping|[0-9]{1,5}', f[4]): continue
        if f[1] == q[0] and all(fit(a, b) for a, b in zip(f[2:], q[1:])): return n if f[0] == 'allow' else -n
    return 0
wrong = asked = 0; seen = {-1: 0, 0: 0, 1: 0}
for _ in range(R):
    rules = [rule() for _ in range(random.randrange(9))]
    qs = [(random.choice(['in', 'out']), random.choice(['web', 'terminal', 'stall', 'system']), random.choice([s for s in SIDES if s and '*' not in s]), random.choice(['ping', '80', '443', '0', '99999'])) for _ in range(40)]
    open(d + '/a', 'w', newline='').write('\n'.join(rules)); open(d + '/b', 'w').write('\n'.join(' '.join(q) for q in qs))
    out = subprocess.run([H, 'run', d + '/t.hb', d + '/a', d + '/b'], capture_output=True).stdout.split()
    for q, o in zip(qs, out):
        w = judge(rules, q); asked += 1; seen[(w > 0) - (w < 0)] += 1
        if int(o) != w: wrong += 1; print('wrong:', rules, q, o, w)
print(f'{asked} questions, {seen[1]} allowed, {seen[-1]} denied, {seen[0]} without a rule: {wrong} wrong'); sys.exit(wrong > 0 or asked != R * 40)
