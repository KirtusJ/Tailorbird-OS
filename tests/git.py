"""Judge for git of Tailorbird OS (store/git): the real git. Shares no code with it.

  python3 tests/git.py [PART...] [--rounds N] [--seed S] [--steps N] [--repo FOLDER]

parts:
  twins    two folders go through the same random commands, one with the real git and one with ours, with the same clock and the same person. After each
           command the names of all commits, branches, tags, the index, the files and what both programs say about both folders have to be the same.
           Since a commit's name is the checksum of everything in it, a wrong tree, parent, time or text cannot hide. At the end: git fsck --strict
  look     log, show, diff and status of a real repository (--repo, or a small one that is made), word for word
  server   the same with a server between them: two people with the real git and two with ours clone, commit, push and pull the same things, each pair with a
           server folder of its own behind git http-backend. After each step all of that has to be the same in both worlds. And servers that break off, lie,
           send elsewhere or want a password
  cuts     the lights go out after the first write of a command, after the second, and so on. Each time the repository has to be sound, no file of the person may be
           lost, and the same command, given once more, has to bring what it brings without a cut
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
            # the real git does not add a file it knows if its folder is ignored. Ours does
            if y.returncode == 0 and a[0] == 'add' and b'are ignored by' in x.stderr: shutil.rmtree(A); shutil.copytree(B, A, symlinks=True); continue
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
        if v[0] == 'branch' and not w.git(A, 'branch', '--show-current').stdout: continue      # what stands there without a branch is said in other words
        x = w.git(A, *v); y = w.ours(A, *v)
        if x.stdout != y.stdout and b'* Unmerged' not in y.stdout: open(TMP + '/x', 'wb').write(x.stdout); open(TMP + '/y', 'wb').write(y.stdout); return f'git {" ".join(v)} is not the same: diff {TMP}/x {TMP}/y {y.stderr.decode()[-300:]}', steps
    return None, steps

# ---- A server: git http-backend. Whoever calls itself tailorbird gets another folder than the real git, under the same address, because the address stands in
# the text of a merge
import http.server, threading, base64, urllib.parse, re
class Server(http.server.ThreadingHTTPServer):
    daemon_threads = True
    def __init__(s, root, tls=None):
        s.root = root; s.trouble = None; s.asked = []; super().__init__(('127.0.0.1', 0), Handler)
        if tls: s.socket = tls.wrap_socket(s.socket, server_side=True)
        threading.Thread(target=s.serve_forever, daemon=True).start()
    def url(s, name): return f'http://127.0.0.1:{s.server_port}/{name}'
    def handle_error(s, *a): pass
class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    def log_message(s, *a): pass
    def do_GET(s): s.work()
    def do_POST(s): s.work()
    def plain(s, code, head=(), body=b'', kind='text/html'):
        s.send_response(code); [s.send_header(*h) for h in head]; s.send_header('Content-Type', kind); s.send_header('Content-Length', str(len(body))); s.end_headers(); s.wfile.write(body)
    def work(s):
        t = s.server.trouble; path, _, query = s.path.partition('?'); n = int(s.headers.get('Content-Length') or 0); body = s.rfile.read(n)
        if s.headers.get('Transfer-Encoding') == 'chunked':
            body = b''
            while True:
                k = int(s.rfile.readline().split(b';')[0], 16); x = s.rfile.read(k); s.rfile.readline()
                if not k: break
                body += x
        auth = s.headers.get('Authorization'); s.server.asked.append((s.command, s.path, auth, s.headers.get('User-Agent')))
        if path.startswith('/moved/'): return s.plain(301, [('Location', s.server.url('') + s.path[len('/moved/'):])])
        if path.startswith('/circle/'): return s.plain(302, [('Location', s.path)])
        if path.startswith('/page/'): return s.plain(200, (), b'<html>hello</html>')
        if t and t[0] == 'status' and t[2] in path + query: return s.plain(t[1], (), b'no')
        user = None
        if path.startswith('/closed/'):
            if auth != 'Basic ' + base64.b64encode(b'rosa:tok/en=1').decode(): return s.plain(401, [('WWW-Authenticate', 'Basic realm="git"')])
            user = 'rosa'; path = path[len('/closed'):]
        world = 'ours' if 'tailorbird' in (s.headers.get('User-Agent') or '') else 'git'
        e = {'PATH': os.environ['PATH'], 'GIT_PROJECT_ROOT': f'{s.server.root}/{world}', 'GIT_HTTP_EXPORT_ALL': '1', 'REQUEST_METHOD': s.command, 'PATH_INFO': path, 'QUERY_STRING': query, 'CONTENT_TYPE': s.headers.get('Content-Type') or '',
             'CONTENT_LENGTH': str(len(body)), 'REMOTE_USER': user or 'somebody', 'REMOTE_ADDR': '127.0.0.1', 'GIT_CONFIG_NOSYSTEM': '1', 'HOME': s.server.root, 'GIT_COMMITTER_NAME': 'x', 'GIT_COMMITTER_EMAIL': 'x'}
        if s.headers.get('Git-Protocol'): e['GIT_PROTOCOL'] = s.headers['Git-Protocol']
        if s.headers.get('Content-Encoding'): e['HTTP_CONTENT_ENCODING'] = s.headers['Content-Encoding']
        o = subprocess.run([GIT, 'http-backend'], env=e, input=body, capture_output=True).stdout
        head, _, data = o.partition(b'\r\n\r\n'); head = [tuple(l.split(': ', 1)) for l in head.decode().split('\r\n')]; code = 200
        for k, v in head:
            if k == 'Status': code = int(v.split()[0])
        cut = None
        if t and t[0] == 'flip' and b'PACK' in data: i = data.index(b'PACK') + t[1]; data = data[:i] + bytes([data[i] ^ 0x40]) + data[i + 1:]
        if t and t[0] == 'cut' and b'PACK' in data: cut = data.index(b'PACK') + t[1]
        s.send_response(code); [s.send_header(*h) for h in head if h[0] not in ('Status',)]; s.send_header('Transfer-Encoding', 'chunked'); s.end_headers()
        for i in range(0, len(data), 7001):
            x = data[i:i + 7001]
            if cut is not None and i + len(x) > cut: s.wfile.flush(); s.connection.shutdown(socket.SHUT_RDWR); s.close_connection = True; return
            s.wfile.write(b'%x\r\n' % len(x) + x + b'\r\n')
        s.wfile.write(b'0\r\n\r\n')
import socket

def talks(program, seed, steps, loud=False):
    r = Random(seed); w = World(f'{TMP}/s{os.getpid()}', program); root = w.f + '/srv'
    for k in ('git', 'ours'):
        w.git(w.f, 'init', '-q', '--bare', f'{root}/{k}/r.git', check=True); w.git(f'{root}/{k}/r.git', 'config', 'http.receivepack', 'true')
    srv = Server(root); url = srv.url('r.git'); done = []; box = f'box {os.getpid()}'
    F = {(k, p): f'{w.f}/{k}/{p}' for k in ('git', 'ours') for p in ('rosa', 'karl')}
    for f in F.values(): os.makedirs(os.path.dirname(f), exist_ok=True)
    def both(p, *a, cwd=None):
        done.append(p + ': ' + ' '.join(a)); w.now += r.choice([5, 70, 5000]); A, B = (cwd and (w.f + '/git', w.f + '/ours')) or (F['git', p], F['ours', p])
        x = w.git(A, *a); y = w.ours(B, *a, more=box)
        if loud: print(p, a, x.returncode, y.returncode, y.stderr.decode()[-200:].replace('\n', ' | '))
        return x, y
    def wrong(x, y, p):
        if (x.returncode == 0) != (y.returncode == 0): return f'the real one ends with {x.returncode} and ours with {y.returncode}\n{x.stderr.decode()[-500:]}\n---\n{y.stdout.decode()[-300:]}{y.stderr.decode()[-500:]}'
        s, t = [w.git(f'{root}/{k}/r.git', 'for-each-ref', '--format=%(refname) %(objectname)').stdout for k in ('git', 'ours')]
        if s != t: return f'the servers are not the same:\n{s.decode()}\n{t.decode()}'
        if p and os.path.exists(F['git', p]):
            s, t = state(w, F['git', p]), state(w, F['ours', p])
            if s != t: return 'not the same afterwards: ' + first_difference(s, t)
    try:
        for p in ('rosa', 'karl'):
            x, y = both(p, 'clone', '-q', url, p, cwd=1)
            why = wrong(x, y, p)
            if why: return f'clone: {why}', 0
            if p == 'rosa':
                put((F['git', p], F['ours', p]), 'a.txt', r.text(40).encode())
                for a in (['add', '-A'], ['commit', '-m', 'the first one'], ['push', '-q', '-u', 'origin', 'main']):
                    x, y = both(p, *a); why = wrong(x, y, p)
                    if why: return f'{a}: {why}', 0
        for i in range(steps):
            p = r.choice(['rosa', 'karl']); A, B = F['git', p], F['ours', p]; x = r.random()
            b = w.git(A, 'branch', '--show-current').stdout.decode().strip()
            if x < .4:
                fs = sorted(files_of(A))
                for _ in range(r.randint(1, 3)):
                    if fs and r.random() < .7: f = r.choice(fs); put((A, B), f, r.edited(files_of(A)[f].decode('utf8', 'replace')).encode())
                    else: put((A, B), r.name(), r.text().encode())
                both(p, 'add', '-A'); a = ['commit', '-m', 'work of ' + p + ' ' + r.choice(WORDS)]
            elif x < .58: a = ['push', '-q', *r.choice([[], [], ['origin', b or 'main'], ['-u', 'origin', b or 'main']])]
            elif x < .78: a = ['pull', '-q', '--no-rebase', *r.choice([[], [], [], ['origin', 'main'], ['--ff-only']])]
            elif x < .84: a = ['fetch', '-q', *r.choice([[], ['--prune'], ['--tags']])]
            elif x < .88: a = ['switch', '-q', *r.choice([['-c', r.choice(WORDS) + '7'], ['main'], [r.choice(WORDS) + '7']])]
            elif x < .92: a = ['tag', '-a', '-m', 'a tag', 'v' + str(r.randint(0, 99))]
            elif x < .95: a = ['push', '-q', '--tags', 'origin']
            elif x < .97: a = ['push', '-q', '--delete', 'origin', r.choice(WORDS) + '7']
            else: a = ['push', '-q', '--force', 'origin', r.choice(['HEAD:refs/heads/other', '+HEAD~1:refs/heads/other'])]
            x, y = both(p, *a); why = wrong(x, y, p)
            if why: return f'step {i} {p}: git {" ".join(a)}: {why}\nbefore: {done[-10:]}', i
            if os.path.exists(A + '/.git/MERGE_HEAD'):
                for f, t in files_of(A).items():
                    if b'<<<<<<<' in t: put((A, B), f, b'\n'.join(l for l in t.split(b'\n') if not l.startswith((b'<<<<', b'====', b'>>>>'))))
                for a in (['add', '-A'], ['commit', '-m', 'joined']):
                    x, y = both(p, *a); why = wrong(x, y, p)
                    if why: return f'step {i} {p}: git {" ".join(a)}: {why}\nbefore: {done[-10:]}', i
        for d in [*F.values(), root + '/ours/r.git']:
            f = w.git(d, 'fsck', '--strict', '--no-dangling')
            if f.returncode or b'error' in f.stderr: return f'fsck {d}: {f.stderr.decode()}', steps
        # everything that one side has, the other one can fetch: the real git clones what ours pushed, and ours what the real one pushed
        w.git(w.f, 'clone', '-q', root + '/ours/r.git', 'last', check=True)
        return None, steps
    finally: srv.shutdown(); srv.server_close()

def rough(program):
    'servers that do not do what they should. Each has to end in a sentence, and leave the repository as it was'
    w = World(f'{TMP}/r{os.getpid()}', program); root = w.f + '/srv'; r = Random(5); bad = []; box = f'box {os.getpid()}'
    for k in ('git', 'ours'): w.git(w.f, 'init', '-q', '--bare', f'{root}/{k}/r.git', check=True); w.git(f'{root}/{k}/r.git', 'config', 'http.receivepack', 'true')
    a = w.f + '/a'; w.git(w.f, 'clone', '-q', root + '/ours/r.git', a)
    for i in range(12): put((a,), f'f{i % 5}', r.text(60).encode()); w.git(a, 'add', '-A'); w.git(a, 'commit', '-m', str(i)); w.now += 9
    w.git(a, 'push', '-q', 'origin', 'main', check=True); srv = Server(root); n = 0
    def says(name, words, *cmd, trouble=None, more='', cwd=None, ok=False):
        nonlocal n; n += 1; srv.trouble = trouble; y = w.ours(cwd or w.f, *cmd, more=box + '\n' + more); srv.trouble = None; e = (y.stderr + y.stdout).decode()
        if (y.returncode == 0) != ok or words not in e: bad.append(f'{name}: ends with {y.returncode}, says {e[-400:]!r}, expected {words!r}')
        return e
    c = w.f + '/c'
    def nothing(name):
        if os.path.exists(c): bad.append(f'{name}: something was left: {os.listdir(c)}'); shutil.rmtree(c)
    for name, words, url, t in (('a page', 'is a website', 'page/r.git', None), ('no repository', 'no repository at', 'x.git', None), ('a circle', 'circles', 'circle/r.git', None), ('its own problem', 'problem of its own', 'r.git', ('status', 500, 'info/refs')),
                                ('too often', '429', 'r.git', ('status', 429, 'upload-pack')), ('the pack breaks off', '', 'r.git', ('cut', 900)), ('a byte is wrong', 'damaged', 'r.git', ('flip', 500)), ('the first bytes are wrong', 'damaged', 'r.git', ('flip', 6)),
                                ('closed, and nobody types anything', 'wants to know who you are', 'closed/r.git', None)):
        says(name, words, 'clone', srv.url(url), 'c', trouble=t); nothing(name)
    says('ssh', 'only addresses that begin with https://', 'clone', 'git@github.com:a/b.git', 'c'); nothing('ssh')
    says('a password in the address', 'There is a password in this address', 'clone', 'https://me:secret@github.com/a/b', 'c'); nothing('password')
    says('nobody is there', 'no connection', 'clone', 'http://127.0.0.1:1/r.git', 'c'); nothing('nobody')
    says('wrong password', 'does not accept', 'clone', srv.url('closed/r.git'), 'c', more='secret rosa wrong'); nothing('wrong password')
    srv.asked.clear(); says('moved', '', 'clone', srv.url('moved/r.git'), 'c', ok=True)
    if files_of(c) != files_of(a): bad.append('moved: other files')
    # what breaks while something is there already changes nothing
    put((a,), 'f1', r.text(500).encode()); w.git(a, 'commit', '-am', 'more'); w.git(a, 'push', '-q', 'origin', 'main', check=True); before = state(w, c)
    for t in (('cut', 300), ('flip', 200), ('status', 503, 'info')): says(f'pull with {t}', '', 'pull', trouble=t, cwd=c); (state(w, c) != before) and bad.append(f'pull with {t}: something changed')
    left = [f for f in os.listdir(c + '/.git/objects/pack') if f.startswith('tmp')]
    says('pull at last', '', 'pull', cwd=c, ok=True)
    if files_of(c) != files_of(a): bad.append('pull: other files')
    if [f for f in os.listdir(c + '/.git/objects/pack') if f.startswith('tmp')]: bad.append(f'something was left among the packs: {left}')
    shutil.rmtree(c)
    # the password goes only to the one who asks, is never written down and never shown
    e = says('with a password', '', 'clone', srv.url('closed/r.git'), 'c', more='secret rosa tok/en=1', ok=True)
    put((c,), 'new', b'x\n'); w.ours(c, 'add', 'new'); w.ours(c, 'commit', '-m', 'mine'); e += says('push with a password', 'sent', 'push', more='secret rosa tok/en=1', cwd=c, ok=True)
    if w.git(f'{root}/ours/r.git', 'rev-parse', 'main').stdout != w.git(c, 'rev-parse', 'HEAD').stdout: bad.append('push with a password: it did not arrive')
    for d, _, fs in os.walk(c):
        for f in fs:
            b = open(os.path.join(d, f), 'rb').read()
            if b'tok/en' in b or base64.b64encode(b'rosa:tok/en=1') in b: bad.append(f'the password lies in {d}/{f}')
    if 'tok/en' in e: bad.append('the password was shown')
    # who has not seen the newest commits cannot throw them away
    put((a,), 'f2', b'other\n'); w.git(a, 'pull', '-q', '--no-rebase'); w.git(a, 'commit', '-am', 'newer'); w.git(a, 'push', '-q')
    put((c,), 'new', b'y\n'); w.ours(c, 'commit', '-am', 'mine too'); says('push what is behind', 'not here', 'push', more='secret rosa tok/en=1', cwd=c)
    srv.shutdown(); srv.server_close()
    for d in (c, f'{root}/ours/r.git'):
        f = w.git(d, 'fsck', '--strict')
        if f.returncode: bad.append('fsck: ' + f.stderr.decode())
    return bad, n

def cuts(program):
    'what a power cut leaves behind'
    w = World(f'{TMP}/c{os.getpid()}', program); r = Random(9); A = w.f + '/a'; bad = []; n = 0
    w.git(w.f, 'init', '-q', A); g = lambda *a: w.git(A, *a, check=True)
    for i in range(6): put((A,), f'd{i % 2}/f{i}', r.text(30).encode())
    g('add', '-A'); g('commit', '-qm', 'one'); g('switch', '-qc', 'side')
    put((A,), 'd0/f0', r.text(30).encode()); put((A,), 'new/x', b'x\n'); os.remove(A + '/d1/f1'); w.now += 9; g('add', '-A'); g('commit', '-qm', 'two'); g('switch', '-q', 'main')
    g('switch', '-qc', 'clash'); put((A,), 'd1/f3', b'theirs\n'); put((A,), 'new/y', b'y\n'); g('add', '-A'); g('commit', '-qm', 'clash'); g('switch', '-q', 'main')
    put((A,), 'd1/f3', r.text(30).encode()); w.now += 9; g('commit', '-qam', 'three'); put((A,), 'd0/f2', b'mine, in no commit\n'); put((A,), 'unknown', b'nobody knows me\n')
    for cmd in (['add', '-A'], ['commit', '-am', 'four'], ['switch', 'side'], ['merge', '-m', 'joined', 'side'], ['merge', '-m', 'trouble', 'clash'], ['gc'], ['branch', '-m', 'main', 'other'], ['tag', '-a', 'v1', '-m', 'x'], ['switch', '-c', 'third'], ['rm', 'd1/f5'], ['reset', '--hard', 'HEAD~1']):
        w.now += 50; B = w.f + '/b'
        def fresh(): shutil.rmtree(B, ignore_errors=True); shutil.copytree(A, B, symlinks=True)
        fresh(); y = w.ours(B, *cmd)
        clash = cmd[-1] == 'clash'
        if (y.returncode != 0) != clash: bad.append(f'{cmd}: {y.stderr.decode()[-300:]}'); continue
        end = state(w, B); before = state(w, A)
        for k in range(200):
            fresh(); y = w.ours(B, *cmd, more=f'cut {k}'); n += 1
            if b'the lights went out' not in y.stderr: break
            f = w.git(B, 'fsck', '--strict')
            if f.returncode: bad.append(f'{cmd} cut after {k} writes: fsck: {f.stderr.decode()[-300:]}'); break
            h = w.git(B, 'rev-parse', 'HEAD').stdout
            if h not in (before['head id'], end['head id']): bad.append(f'{cmd} cut after {k}: HEAD is neither the old nor the new commit'); break
            if cmd[0] != 'reset':
                for x in ('unknown', 'd0/f2'):
                    if not os.path.exists(f'{B}/{x}') or open(f'{B}/{x}', 'rb').read() != open(f'{A}/{x}', 'rb').read(): bad.append(f'{cmd} cut after {k}: {x} was lost')
            y = w.ours(B, *cmd)
            # a merge with conflicts that was cut off can be given up, and then begins anew
            if cmd[0] == 'merge' and b'not finished' in y.stderr: w.ours(B, 'merge', '--abort'); y = w.ours(B, *cmd)
            now = state(w, B)
            # a commit that was made twice, or a branch that was renamed already, may say no the second time
            if now['files'] != end['files'] or now['status'] != end['status']: bad.append(f'{cmd} cut after {k}, then done again: {first_difference(now, end)} {y.stderr.decode()[-200:]}'); break
    return bad, n

FAULTS = [('table.txt', 'if is_folder(mode) { return \'/\' } return 0', 'return 0'), ('history.txt', 'if x != y { return x > y }', 'if x != y { return x < y }'), ('index.txt', 'if ms >= get8(r[R_STOOD], 9) { return -1 }', ''),
          ('work.txt', 'if x < 0 { if file_id(r, n) == id_at(t, k) { return 0 } }', 'return 0'), ('merge.txt', 'if get4(a, i) <= to {', 'if get4(a, i) < to {'), ('objects.txt', 'e = n + (len(b) - n & -64)', 'e = n + (len(b) - n & -64)') , ('cmd_make.txt', 'if empty > 0 and n > 0 {', 'if empty > 1 and n > 0 {'),
          ('paths.txt', 'if x >= 0 { return x } }\n        i -= 1', 'if x > 0 { return x } }\n        i -= 1'), ('walk.txt', 'set8(s, i * 8, p | len(x) + 1 << 32)', 'set8(s, i * 8, p | len(x) << 32)'), ('diff.txt', 'if k > before { p += 14', 'if k < before { p += 14'), ('sink.txt', 'if s == 0 { s = 65536 }', ''),
          ('refs.txt', 'note(r, name, join(old, id), why)', ''), ('renames.txt', 'if s < WHOLE / 2 { continue }', 'if s < WHOLE / 3 { continue }')]

def look(program, repo):
    'the same words as the real git about a repository with a history'
    w = World(f'{TMP}/l{os.getpid()}', program); d = repo
    if not d:
        d = w.f + '/r'; os.makedirs(d); r = Random(77); w.git(d, 'init', '-q')
        for i in range(40):
            for _ in range(r.randint(1, 4)):
                fs = sorted(files_of(d))
                if fs and r.random() < .6: f = r.choice(fs); put((d,), f, r.edited(files_of(d)[f].decode('utf8', 'replace')).encode())
                elif fs and r.random() < .3: f = r.choice(fs); put((d,), r.name(), files_of(d)[f]); os.remove(os.path.join(d, f))
                else: put((d,), r.name(), r.text().encode())
            w.now += 5000; w.git(d, 'add', '-A'); w.git(d, 'commit', '-m', r.line() + 'x\n\n' + r.text(4))
            if i % 9 == 4: w.git(d, 'switch', '-qc', 'b' + str(i), 'HEAD~2')
            if i % 9 == 8: w.git(d, 'merge', '-q', '-m', 'joined', '-X', 'ours', 'b' + str(i - 4 - 9) if i > 9 else 'main')
        w.git(d, 'tag', '-a', 'v1', '-m', 'the first tag'); put((d,), 'lamp', b'x\n')
    bad = []; n = 0
    for l in 'log|log --oneline --all|log --stat|log -p -8|log --oneline -- lamp coal|log --reverse --oneline|log --no-merges --format=%H_%P_%s_%an_%at|log --oneline HEAD~8..HEAD|show|show v1|show HEAD~2 --stat|diff|diff HEAD~5|diff HEAD~9 HEAD --stat|diff HEAD~9...HEAD --name-status|status --porcelain -b|branch -a|tag|show HEAD^{tree}|ls-files -s|rev-parse HEAD~3 v1'.split('|'):
        a = l.split(); x = w.git(d, *a); y = w.ours(d, *a); n += 1
        if x.returncode == 0 and x.stdout != y.stdout:
            p, q = x.stdout.split(b'\n'), y.stdout.split(b'\n'); i = next((i for i, (g, o) in enumerate(zip(p, q)) if g != o), min(len(p), len(q))); bad.append(f'git {l}: line {i}: {p[i:i + 2]} and ours {q[i:i + 2]} {y.stderr.decode()[-200:]}')
    return bad, n

def main():
    a = sys.argv[1:]; opt = {'--rounds': '10', '--seed': '1', '--steps': '40', '--repo': ''}
    loud = '-v' in a and not a.remove('-v')
    for k in list(opt):
        if k in a: i = a.index(k); opt[k] = a[i + 1]; del a[i:i + 2]
    parts = a or ['twins', 'server', 'cuts', 'look', 'faults']; os.makedirs(TMP, exist_ok=True); bad = 0
    program = make(TMP + '/program')
    if 'twins' in parts:
        n = 0
        for s in range(int(opt['--seed']), int(opt['--seed']) + int(opt['--rounds'])):
            why, k = twins(program, s, int(opt['--steps']), loud); n += k
            if why: bad += 1; print(f'seed {s}: {why}\n')
        print(f'twins: {opt["--rounds"]} pairs of folders, {n} steps, {bad} wrong')
    if 'cuts' in parts: why, n = cuts(program); bad += len(why); print(f'cuts: {n} times the lights went out, {len(why)} wrong'); [print('  ' + x) for x in why]
    if 'look' in parts: why, n = look(program, opt['--repo']); bad += len(why); print(f'look: {n} commands, {len(why)} not the same'); [print('  ' + x) for x in why]
    if 'faults' in parts:
        k = 0
        for f in FAULTS:
            if f[1] == f[2]: continue
            k += 1; p = make(TMP + '/faulty', f); found = None
            for s in range(1, 7):
                found, i = twins(p, s, 60)
                if found: break
            if not found: why, i = look(p, ''); found = why and why[0]
            print(f'fault {k} in {f[0]}: ' + ('noticed: ' + found[:110].replace('\n', ' ') if found else 'NOT NOTICED: ' + f[1])); bad += not found
        print(f'faults: {k} planted')
    if 'server' in parts:
        n = k = 0
        for s in range(int(opt['--seed']), int(opt['--seed']) + int(opt['--rounds'])):
            why, i = talks(program, s, int(opt['--steps']), loud); n += i
            if why: k += 1; print(f'seed {s}: {why}\n')
        why, m = rough(program); bad += k + len(why)
        print(f'server: {opt["--rounds"]} pairs of worlds, {n} steps, {k} wrong. {m} questions to rough servers, {len(why)} wrong'); [print('  ' + x) for x in why]
    sys.exit(bad > 0)
if __name__ == '__main__': main()
