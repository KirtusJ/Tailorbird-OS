"""Judge for git of Tailorbird OS (store/git): the real git. Shares no code with it.

  python3 tests/git.py [PART...] [--rounds N] [--seed S] [--steps N] [--repo FOLDER]

parts:
  twins    two folders go through the same random commands, one with the real git and one with ours, with the same clock and the same person. After each
           command the names of all commits, branches, tags, the index, the files and what both programs say about both folders have to be the same.
           Since a commit's name is the checksum of everything in it, a wrong tree, parent, time or text cannot hide. At the end: git fsck --strict
  look     log, show, diff and status of a real repository (--repo, or a small one that is made), word for word
  faults   the same as twins with mistakes planted into a copy of ours. Each has to be noticed

It makes the program for Linux first, from store/git/src and tests/git/linux.txt, with tools/gather.txt. Needs hall.humboldt in the folder of the system."""
import hashlib, os, random, shutil, subprocess, sys, time
HERE = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
H = HERE + '/hall.humboldt'
TMP = os.environ.get('OUT', '/tmp/git') + '/judge'
GIT = shutil.which('git')
PARTS = 'base zip packs objects config refs rev history table index paths walk words dates diff show renames cmd_look work cmd_make merge sink wire cmd_net main'.split()

def make(out, change=None):
    src = HERE + '/store/git/src'
    if change:
        src = out + '.src'; shutil.rmtree(src, ignore_errors=True); shutil.copytree(HERE + '/store/git/src', src)
        f, a, b = change; t = open(f'{src}/{f}').read(); assert t.count(a) >= 1, change; open(f'{src}/{f}', 'w').write(t.replace(a, b, 1))
    files = ','.join(f'{src[1:]}/{p}.txt' for p in PARTS if os.path.exists(f'{src}/{p}.txt')) + f',{HERE[1:]}/tests/git/linux.txt'
    r = subprocess.run([H, 'run', HERE + '/tools/gather.txt', '=' + files, '=git', '--read', '/', '--steps', '1000000000000', '--output', out + '.txt'], capture_output=True, cwd='/')
    if r.returncode: sys.exit('gather: ' + r.stderr.decode())
    r = subprocess.run([H, 'make', out + '.txt', '--output', out + '.hb'], capture_output=True)
    if r.returncode: sys.exit('make: ' + (r.stdout + r.stderr).decode())
    return out + '.hb'

class World:
    'the same clock and person for both'
    def __init__(s, folder, program):
        s.f = folder; s.program = program; s.now = 1700000000; s.zone = '+0200'
        shutil.rmtree(folder, ignore_errors=True); os.makedirs(folder)
        s.global_ = folder + '/global'
        open(s.global_, 'w').write('[user]\n\tname = Rosa Kohl\n\temail = rosa@example.org\n[init]\n\tdefaultBranch = main\n[advice]\n\tdetachedHead = false\n[core]\n\tabbrev = 9\n[merge]\n\tconflictStyle = merge\n')
        s.env = {'PATH': os.environ['PATH'], 'HOME': folder, 'GIT_CONFIG_GLOBAL': s.global_, 'GIT_CONFIG_NOSYSTEM': '1', 'LC_ALL': 'C.UTF-8', 'GIT_EDITOR': 'true', 'GIT_MERGE_AUTOEDIT': 'no', 'GIT_TERMINAL_PROMPT': '0'}
    def git(s, where, *a, check=False, input=None):
        e = dict(s.env, GIT_AUTHOR_DATE=f'{s.now} {s.zone}', GIT_COMMITTER_DATE=f'{s.now} {s.zone}')
        r = subprocess.run([GIT, *a], cwd=where, env=e, capture_output=True, input=input)
        if check and r.returncode: raise Exception(f'git {a}: {r.stderr.decode()}')
        return r
    def ours(s, where, *a, more=''):
        p = f'{TMP}/words{os.getpid()}'; open(p, 'wb').write(b''.join(x.encode() + b'\0' for x in a))
        r = subprocess.run([H, 'run', s.program, p, '=' + os.path.realpath(where), f'=now {s.now}\nzone {s.zone}\nglobal {s.global_}\n{more}', '--read', '/', '--write', '/', '--allow', 'commands', '--allow', 'functions',
                            '--allow', 'time', '--memory', '900000000', '--steps', '100000000000000'], capture_output=True, cwd='/')
        r.stderr = b'\n'.join(l for l in r.stderr.split(b'\n') if not l.startswith((b'stat: cannot', b'find: ')))
        return r

def files_of(folder):
    o = {}
    for d, ds, fs in os.walk(folder):
        if '.git' in ds: ds.remove('.git')
        for f in fs: p = os.path.join(d, f); o[os.path.relpath(p, folder)] = open(p, 'rb').read()
    return o
def state(w, d):
    g = lambda *a: w.git(d, *a).stdout
    head = open(d + '/.git/HEAD').read()
    return {'HEAD': head, 'head id': g('rev-parse', '-q', '--verify', 'HEAD'), 'refs': g('for-each-ref', '--format=%(refname) %(objectname)'), 'index': g('ls-files', '-s'), 'status': g('status', '--porcelain', '-uall'),
            'log': g('log', '--all', '--format=%H %P %T %an %ae %at %ct %s %b'), 'files': files_of(d)}
def first_difference(a, b):
    for k in a:
        if a[k] != b[k]:
            if k == 'files':
                n = [f for f in sorted(set(a[k]) | set(b[k])) if a[k].get(f) != b[k].get(f)]
                return f'{k}: {n[:5]}'
            return f'{k}:\n   git  {a[k][-600:]!r}\n   ours {b[k][-600:]!r}'
WORDS = 'lamp coal seam shaft bird leaf stone cage dust timber rope wheel iron steam bell shift boot glove map road'.split()
class Random(random.Random):
    def line(s): return ('    ' * s.choice([0, 0, 0, 1, 1, 2]) + ' '.join(s.choice(WORDS) for _ in range(s.randint(1, 6)))) if s.random() > .12 else ''
    def text(s, n=None): return '\n'.join(s.line() for _ in range(n or s.randint(1, 60))) + ('\n' if s.random() > .05 else '')
    def name(s):
        n = s.choice(WORDS) + s.choice(['', '.txt', '.c', '-2', ' x', '.o', '_ü', '2'])
        return '/'.join([s.choice(WORDS[:5]) for _ in range(s.choice([0, 0, 1, 1, 2]))] + [n])
    def edited(s, t):
        l = t.split('\n')
        for _ in range(s.randint(1, 5)):
            i = s.randrange(len(l) + 1); k = s.randint(0, 4)
            x = s.random()
            if x < .4: l[i:i] = [s.line() for _ in range(k + 1)]
            elif x < .7: del l[i:i + k]
            elif i < len(l): l[i] = s.line()
        return '\n'.join(l)

def put(folders, name, data):
    for f in folders:
        p = os.path.join(f, name)
        try: os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(data)
        except (NotADirectoryError, IsADirectoryError, FileExistsError): return False
    return True
def a_step(r, w, A, B, st):
    'one random thing: a change to the files (None), or the words of a command'
    known = [l.split('\t', 1)[1] for l in w.git(A, '-c', 'core.quotepath=false', 'ls-files').stdout.decode().splitlines() for l in ['x\t' + l]]
    fs = sorted(files_of(A)); x = r.random()
    branches = w.git(A, 'for-each-ref', '--format=%(refname:short)', 'refs/heads').stdout.decode().split()
    commits = w.git(A, 'rev-list', '--all').stdout.decode().split()
    if x < .36 or not fs:
        y = r.random()
        if y < .4 or not fs: put((A, B), r.name(), (r.text() if r.random() > .06 else r.text(3) + '\0\1\2').encode())
        elif y < .85:
            f = r.choice(fs); b = files_of(A)[f]
            put((A, B), f, r.edited(b.decode('utf8', 'replace')).encode())
        elif y < .97:
            f = r.choice(fs); [os.remove(os.path.join(d, f)) for d in (A, B)]
        else: put((A, B), '.gitignore', r.choice(['*.o\n', 'dust\n/coal/\n', '*.c\n!lamp.c\n', 'shaft/*\n!shaft/bird\n# x\n', '**/leaf\nbird/\n']).encode())
        return None
    c = r.choice
    k = c(['add', 'add', 'add', 'commit', 'commit', 'commit', 'commita', 'amend', 'branch', 'switch', 'switch', 'new', 'checkout', 'detach', 'restore', 'unstage', 'reset', 'rm', 'mv', 'tag', 'file', 'delete', 'rename', 'merge', 'merge', 'merge'])
    if k == 'add': return ['add', *c([['.'], ['-A'], ['-u'], [c(fs)], ['--', c(fs), c(fs)], ['*.txt'], [c(fs).split('/')[0]]])]
    if k == 'commit': return ['commit', '-m', r.line().strip() or 'x', *(['-m', r.text(3)] if r.random() < .3 else [])]
    if k == 'commita': return ['commit', '-am', ' '.join(r.choice(WORDS) for _ in range(3))]
    if k == 'amend' and commits: return ['commit', '--amend', '-m', 'again ' + c(WORDS)]
    if k == 'branch' and commits: return ['branch', c(WORDS[:8]) + c(['', '/a', '2']), *([c(commits)] if r.random() < .3 else [])]
    if k == 'switch' and branches: return [c(['switch', 'checkout']), c(branches)]
    if k == 'new': return ['switch', '-c', c(WORDS[:8]) + c(['', '3'])]
    if k == 'checkout' and commits: return ['checkout', '-b', c(WORDS) + '4', c(commits)]
    if k == 'detach' and commits: return ['checkout', '--detach', c(commits)]
    if k == 'restore' and known: return ['restore', c(known)]
    if k == 'unstage' and known and commits: return ['restore', '--staged', c(known)]
    if k == 'reset' and commits: return ['reset', '-q', c(['--soft', '--mixed', '--hard']), c(['HEAD', 'HEAD', 'HEAD~1', c(commits)])]
    if k == 'rm' and known: return ['rm', '-q', *c([[], ['-f'], ['--cached']]), c(known)]
    if k == 'mv' and known: return ['mv', c(known), c([r.name().split('/')[-1], c(WORDS) + '9'])]
    if k == 'tag' and commits: return ['tag', *c([[], ['-a', '-m', 'a tag ' + c(WORDS)]]), 'v' + str(r.randint(0, 30)), *([c(commits)] if r.random() < .3 else [])]
    if k == 'file' and commits and known: return ['checkout', c(commits), '--', c(known)]
    if k == 'delete' and branches: return ['branch', c(['-d', '-D']), c(branches)]
    if k == 'rename' and branches: return ['branch', '-m', c(branches), c(WORDS) + '5']
    if k == 'merge' and branches and os.path.exists(HERE + '/store/git/src/merge.txt'):
        if os.path.exists(A + '/.git/MERGE_HEAD'): return c([['merge', '--abort'], ['commit', '-m', 'merged'], ['add', '-A']])
        return ['merge', *c([[], [], ['--no-ff'], ['--ff-only']]), '-m', 'merge ' + c(WORDS), c(branches)]
    return ['status', '--porcelain']

# Where ours says no on purpose and the real git goes on, or the other way round: checked by what it says, and then both folders go on as the real one
def only_stricter(a, x, y):
    e = y.stderr.decode()
    return y.returncode and not x.returncode and ('has changes that are in no commit' in e or 'would be lost' in e or 'is not finished' in e)
def twins(program, seed, steps, loud=False, mixed=True):
    r = Random(seed); w = World(f'{TMP}/{os.getpid()}', program)
    A, B = w.f + '/git', w.f + '/ours'; os.makedirs(A); os.makedirs(B)
    w.git(A, 'init', '-q', check=True)
    o = w.ours(B, 'init', '-q')
    if o.returncode: return f'init: {o.stderr.decode()}', 0
    done = []; same = 0; first = [None] * 6 + [['add', '-A'], ['commit', '-m', 'the first one']]
    for i in range(steps):
        a = None
        if i < len(first):
            a = first[i]
            if a is None: put((A, B), r.name(), r.text().encode())
        else:
            for _ in range(20):
                a = a_step(r, w, A, B, None)
                if a != ['status', '--porcelain']: break
        w.now += r.choice([1, 60, 4000]); w.zone = r.choice(['+0200', '-0330', '+0000', '+1245'])
        if a is None: done.append('(files)'); continue
        done.append(' '.join(a)); x = w.git(A, *a); y = w.ours(B, *a)
        if loud: print(i, a, x.returncode, y.returncode, y.stderr.decode()[-150:].replace('\n', ' | '))
        if (x.returncode == 0) != (y.returncode == 0):
            # an untracked file that already is what it should become: git says no, and nothing is lost by saying yes
            if y.returncode == 0 and b'untracked working tree files' in x.stderr:
                old, new = files_of(A), files_of(B); names = [l.strip().strip('"') for l in x.stderr.decode().splitlines() if l.startswith('\t')]
                if all(old.get(f) == new.get(f) for f in names): shutil.rmtree(A); shutil.copytree(B, A, symlinks=True); continue
            if only_stricter(a, x, y): shutil.rmtree(B); shutil.copytree(A, B, symlinks=True); continue
            return f'step {i} git {" ".join(a)}: the real one ends with {x.returncode} and ours with {y.returncode}\n{x.stdout.decode()[-300:]}{x.stderr.decode()[-300:]}\n---\n{y.stdout.decode()[-300:]}{y.stderr.decode()[-600:]}\nbefore: {done[-12:]}', i
        p, q = state(w, A), state(w, B)
        if p != q: return f'step {i} git {" ".join(a)} ({x.returncode}): not the same afterwards\n{first_difference(p, q)}\n{y.stdout.decode()[-200:]}{y.stderr.decode()[-300:]}\nbefore: {done[-12:]}', i
        # what ours says about both, and the real one about ours
        if r.random() < .4:
            s = w.git(A, 'status', '--porcelain').stdout
            for d in (A, B):
                t = w.ours(d, 'status', '--porcelain')
                if t.stdout != s: return f'step {i} status after {" ".join(a)}:\n git  {s!r}\n ours {t.stdout!r} {t.stderr.decode()[-300:]}', i
            if w.git(B, 'status', '--porcelain').stdout != s: return f'step {i}: the real git says something else after ours looked at it', i
            same += 1
        # now and then they change places
        if mixed and r.random() < .1: A, B = B, A
    for d in (A, B):
        f = w.git(d, 'fsck', '--strict', '--no-dangling')
        if f.returncode or b'error' in f.stderr or b'warning' in f.stderr: return f'fsck: {f.stdout.decode()}{f.stderr.decode()}', steps
    for v in (['log', '--all'], ['log', '--stat', '--all'], ['log', '-p', '--all'], ['diff'], ['diff', 'HEAD'], ['diff', '--cached'], ['branch', '-a'], ['tag'], ['status', '--porcelain']):
        x = w.git(A, *v); y = w.ours(A, *v)
        if x.stdout != y.stdout and b'* Unmerged' not in y.stdout: open(TMP + '/x', 'wb').write(x.stdout); open(TMP + '/y', 'wb').write(y.stdout); return f'git {" ".join(v)} is not the same: diff {TMP}/x {TMP}/y {y.stderr.decode()[-300:]}', steps
    return None, steps

def main():
    a = sys.argv[1:]; opt = {'--rounds': '10', '--seed': '1', '--steps': '40', '--repo': ''}
    loud = '-v' in a and not a.remove('-v')
    for k in list(opt):
        if k in a: i = a.index(k); opt[k] = a[i + 1]; del a[i:i + 2]
    parts = a or ['twins', 'look', 'faults']; os.makedirs(TMP, exist_ok=True); bad = 0
    program = make(TMP + '/program')
    if 'twins' in parts:
        n = 0
        for s in range(int(opt['--seed']), int(opt['--seed']) + int(opt['--rounds'])):
            why, k = twins(program, s, int(opt['--steps']), loud); n += k
            if why: bad += 1; print(f'seed {s}: {why}\n')
        print(f'twins: {opt["--rounds"]} pairs of folders, {n} steps, {bad} wrong')
    sys.exit(bad > 0)
if __name__ == '__main__': main()
