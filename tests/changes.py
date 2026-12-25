#!/usr/bin/env python3
"""What a person is shown when something is changed (lib/changes.txt): with it and the old text the new one can be made again, exactly.
changes.py HALL.humboldt [HOW MANY] [SEED]      HALL.humboldt: see hall/make.sh"""
import os, random, shutil, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); H = os.path.abspath(sys.argv[1]); HOW = int(sys.argv[2]) if len(sys.argv) > 2 else 300; r = random.Random(int(sys.argv[3]) if len(sys.argv) > 3 else 1); d = tempfile.mkdtemp()
for f in ('changes', 'words'): shutil.copy(f'{ROOT}/lib/{f}.txt', d)
t = open(d + '/changes.txt').read().replace('use words, os', 'use words').replace('w = sheet(k * 8)', 'w = bytes(k * 8)').replace('    drop(w)\n', ''); open(d + '/changes.txt', 'w').write(os.environ.get('FAULT') and t.replace(*os.environ['FAULT'].split('=>')) or t)
open(d + '/t.txt', 'w').write('use changes\nfn main(a, b) { o = changes(a, b) if kind(o) == 0 { put("none") return 0 } put(decimal(o[1]), " ", decimal(o[2]), " ", decimal(o[3]), "\\n", o[0]) }\n')
lines = lambda t: t.split('\n')[:-1] if t.endswith('\n') else t.split('\n') if t else []
wrong = most = 0
for n in range(HOW):
    size = r.choice([0, 1, 3, 8, 30, 200]); pool = ['x', '', '  y = 3', '- odd', '+ odd', '@ 7', 'schön'] + ['line %d' % i for i in range(r.choice([1, 5, 400]))]
    a = [r.choice(pool) for _ in range(size)]; b = list(a)
    for _ in range(r.randrange(7)):
        i = r.randrange(len(b) + 1); b[i:i + r.randrange(3)] = [r.choice(pool) for _ in range(r.randrange(4))]
    # now and then nearly all of a large file: more than 400,000 bytes to show
    if n % 100 == 50: a = [f'old line {i} ' + 'x' * r.randrange(60, 90) for i in range(3500)]; b = [x.replace('old', 'new') if r.random() < .99 else x for x in a]
    ta, tb = ('\n'.join(x) + '\n' * bool(x and (r.random() < .7 or x[-1] == '')) for x in (a, b))
    for f, t in (('a', ta), ('b', tb)): open(d + '/' + f, 'w').write(t)
    p = subprocess.run([H, 'run', 't.txt', 'a', 'b', '--allow', 'functions', '--allow', 'random', '--steps', '10000000000', '--memory', '900000000'], cwd=d, capture_output=True, text=True)
    if p.returncode or not p.stdout: print('stopped', p.stderr[:300]); wrong += 1; break
    head, _, o = p.stdout.partition('\n'); new, gone, _ = map(int, head.split()); l = o.split('\n')[:-1]; a, b = lines(ta), lines(tb); out = []; i = 0; bad = None
    for x in l:
        c, x = x[0], x[1:]
        if c == '@': k = int(x) - 1 - len(out); out += a[i:i + k]; i += k; continue
        if c in ' -':
            # what is left out before the first change is only named if there is more than the two lines before it
            if i >= len(a) or a[i] != x: bad = f'line {i} of the old text is not {x!r}'; break
            i += 1
        if c in ' +': out.append(x)
    out += a[i:]; most = max(most, len(l))
    if not bad and out != b: bad = 'something else comes out'
    if not bad and (sum(x[0] == '+' for x in l), sum(x[0] == '-' for x in l)) != (new, gone): bad = 'the numbers do not fit'
    if bad: wrong += 1; print(n, bad, repr(ta[:200]), repr(tb[:200]), o[:300]); 
    if wrong > 3: break
shutil.rmtree(d); print(f'{n + 1} pairs, up to {most} lines shown, {wrong} wrong'); sys.exit(wrong > 0)
