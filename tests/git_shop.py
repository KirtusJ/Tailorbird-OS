#!/usr/bin/env python3
"""A person installs git from the shop and uses it in the Terminal: with keys, and pictures to look at. The password that is typed must not be seen anywhere.
    flock /tmp/qemu.lock python3 tests/git_shop.py HUMBOLDT KERNEL.canary [dark]"""
import functools, http.server, os, shutil, subprocess, sys, threading, time
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R + '/tests'); os.environ.setdefault('OUT', '/tmp/git/shop')
from vm import VM, OUT, disk, USER
import git as judge
H, K = map(os.path.abspath, sys.argv[1:3]); D = OUT + 'shop/'; shutil.rmtree(D, ignore_errors=True); os.makedirs(D); bad = []
def say(ok, w): print('good ' if ok else 'WRONG', w, flush=True); ok or bad.append(w)
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(s, *a): pass
shop = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=R + '/store')); threading.Thread(target=shop.serve_forever, daemon=True).start()
srv = judge.Server(D + 'srv'); w = D + 'srv/ours'; os.makedirs(w); G = {'PATH': os.environ['PATH'], 'HOME': D}
subprocess.run(['git', 'clone', '-q', '--bare', os.environ.get('REPO', '/tmp/git/w/hum'), w + '/r.git'], env=G); subprocess.run(['git', '-C', w + '/r.git', 'config', 'http.receivepack', 'true'])
open(R + '/git.shop', 'w').write(f'http://10.0.2.2:{shop.server_port}/')
try:
    open(R + '/with.list', 'w').write(open(R + '/system.txt').read() + 'file new/settings/shop git.shop\n'); shutil.copy(K, R + '/kernel.canary') if K != R + '/kernel.canary' else 0
    r = subprocess.run([H, 'run', 'build.txt', 'with.list', *'--read . --allow programs --allow log --memory 1800000000 --steps 1000000000000 --output'.split(), D + 'tb.img'], cwd=R, capture_output=True)
    if r.returncode: sys.exit('build: ' + (r.stdout + r.stderr).decode()[-600:])
finally: os.remove(R + '/with.list'); os.remove(R + '/git.shop')
v = VM(disk(D + 'tb.img'), more=USER, memory=2000); say(v.until('ready after', 200), 'it starts'); time.sleep(8)
if 'dark' in sys.argv: v.open('settings')
v.open('terminal'); time.sleep(3); n = 0
def cmd(t, wait, ready=None):
    global n
    v.type(t + '\n'); e = time.time() + wait
    while time.time() < e and not (ready and ready()): time.sleep(.5)
    time.sleep(1.5); n += 1; v.picture().save(f'{D}{n}.png')
asked = lambda s: lambda: any(s in a[1] and a[2] for a in srv.asked)
u = f'http://10.0.2.2:{srv.server_port}/closed/r.git'
cmd('shop install git', 45); cmd('git', 5); cmd('git config --global user.name Rosa', 3); cmd('git config --global user.email rosa@example.org', 3)
cmd('git clone ' + u, 8); cmd('rosa', 2); v.type('tok/en=1'); time.sleep(.5); v.picture().save(D + 'typed.png'); cmd('', 40, asked('upload-pack')); time.sleep(12)
cmd('cd r', 1); cmd('git status', 5); cmd('write new.txt from the terminal', 2); cmd('git add new.txt', 3); cmd('git commit -m "From the Terminal"', 5); cmd('git log -n 2 --stat', 5); cmd('git diff HEAD~1', 4); cmd('git push', 6); cmd('rosa', 2); cmd('tok/en=1', 10)
h = subprocess.run(['git', '-C', w + '/r.git', 'log', '-1', '--format=%s %an', 'main'], capture_output=True, text=True).stdout.strip(); say(h == 'From the Terminal Rosa', f'the commit is on the server: {h}')
say('tok/en' not in v.log(), 'the password is not in the log of the system'); v.end(); print(f'{len(bad)} wrong. Pictures: {D}'); sys.exit(bool(bad))
