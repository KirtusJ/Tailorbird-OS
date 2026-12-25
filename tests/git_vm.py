#!/usr/bin/env python3
"""git inside of Tailorbird OS, in an emulated computer, with a server on this one behind the real git, and a USB stick that is looked at from outside afterwards.
    flock /tmp/qemu.lock python3 tests/git_vm.py HUMBOLDT KERNEL.canary
What the system says comes over the serial port (tests/programs/git_try.txt). The judges are git fsck and git log here, on what was pushed and on what lies on the stick."""
import os, re, shutil, subprocess, sys, time
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R + '/tests'); os.environ.setdefault('OUT', '/tmp/git/vm')
from vm import VM, OUT, disk, USER
import git as judge
D = OUT + 'git/'; shutil.rmtree(D, ignore_errors=True); os.makedirs(D); bad = []
def say(ok, w): print('good ' if ok else 'WRONG', w, flush=True); ok or bad.append(w); return ok
sh = lambda *a, **k: subprocess.run(a, capture_output=True, **k)
G = {'GIT_CONFIG_NOSYSTEM': '1', 'HOME': D, 'PATH': os.environ['PATH'], 'GIT_AUTHOR_NAME': 'Karl', 'GIT_AUTHOR_EMAIL': 'k@example.org', 'GIT_COMMITTER_NAME': 'Karl', 'GIT_COMMITTER_EMAIL': 'k@example.org'}
def git(d, *a): return sh('git', '-C', d, '-c', 'safe.directory=*', *a, env=G)
# the server: a repository with a real history, of this system itself, and one that wants a password
srv = judge.Server(D + 'srv'); w = D + 'srv/ours'; os.makedirs(w)
sh('git', 'clone', '-q', '--bare', '--single-branch', '-b', 'main', os.environ.get('REPO', '/tmp/git/w/hum'), w + '/r.git', env=G); git(w + '/r.git', 'config', 'http.receivepack', 'true')
at = f'http://10.0.2.2:{srv.server_port}'
# the same over https, with an authority that only this image trusts
import datetime, ssl
from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import hashes, serialization as X
from cryptography.hazmat.primitives.asymmetric import ec
def cert(name, key, by, bykey, ca):
    n = datetime.datetime.now(datetime.timezone.utc); who = lambda t: x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, t)])
    c = x509.CertificateBuilder().subject_name(who(name)).issuer_name(who(by)).public_key(key.public_key()).serial_number(x509.random_serial_number()).not_valid_before(n - datetime.timedelta(5)).not_valid_after(n + datetime.timedelta(60)).add_extension(x509.BasicConstraints(ca, None), True)
    if not ca: c = c.add_extension(x509.SubjectAlternativeName([x509.DNSName(name)]), False)
    return c.sign(bykey, hashes.SHA256()).public_bytes(X.Encoding.PEM)
k0, k1 = ec.generate_private_key(ec.SECP256R1()), ec.generate_private_key(ec.SECP256R1())
open(D + 'root.crt', 'wb').write(cert('Judge', k0, 'Judge', k0, True)); open(D + 'srv.pem', 'wb').write(cert('judge.test', k1, 'Judge', k0, False) + k1.private_bytes(X.Encoding.PEM, X.PrivateFormat.PKCS8, X.NoEncryption()))
r = sh(sys.executable, R + '/tests/library/roots.py', D + 'roots', D + 'root.crt'); r.returncode and sys.exit(r.stderr.decode())
tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); tls.load_cert_chain(D + 'srv.pem'); srv2 = judge.Server(D + 'srv', tls); at2 = f'https://judge.test:{srv2.server_port}'
script = f'''git version
git config --global user.name Rosa~Kohl
git config --global user.email rosa@example.org
git clone {at}/r.git /notes/r
cd /notes/r
git status
git log --oneline -n 5
git fsck
write /notes/r/new.txt a~new~file~from~the~system
write /notes/r/README.md changed
git status --porcelain
git diff --stat
git add -A
git commit -m work~in~Tailorbird~OS
git switch -c side
write /notes/r/side.txt side
git add side.txt
git commit -m on~the~side
git switch main
write /notes/r/main.txt main
git add .
git commit -m on~main
git merge side
git push
git log --oneline -n 6
git pull
git gc
git status
answer rosa
answer tok/en=1
git push {at}/closed/r.git side
copy /notes/r /disks/OUT/copy
git clone {at}/r.git /disks/OUT/direct
cd /disks/OUT/direct
write /disks/OUT/direct/stick.txt on~the~stick
git add .
git commit -m on~the~stick
git push
git status
git clone http://10.0.2.2:1/r.git /notes/none
write /settings/names 10.0.2.2~judge.test
git clone {at2}/r.git /notes/tls
cd /notes/tls
git fsck
write /notes/tls/tls.txt over~https
git add .
git commit -m over~https
git push
git clone {at2}/page/r.git /notes/none
'''
open(R + '/git.try', 'w').write(script)
H, K = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]); L = R + '/with.list'
try:
    t = open(R + '/system.txt').read().replace('program start programs/start.txt', 'program start tests/programs/git_try.txt\nprogram start_ programs/start.txt\nprogram git_ store/git/git.txt')
    shutil.copy(D + 'roots', R + '/git.roots'); open(L, 'w').write(t.replace('file roots assets/roots', 'file roots git.roots') + 'file git.try git.try\n')
    r = sh(H, 'run', 'build.txt', 'with.list', '--read', '.', '--allow', 'programs', '--allow', 'log', '--memory', '1800000000', '--steps', '1000000000000', '--output', D + 'tb.img', cwd=R)
    if r.returncode: sys.exit('build: ' + (r.stdout + r.stderr).decode()[-800:])
finally: os.remove(L); os.remove(R + '/git.try'); os.remove(R + '/git.roots')
out = D + 'stick'; open(out, 'wb').truncate(200 << 20); sh('mkfs.vfat', '-F', '32', '-n', 'OUT', out)
v = VM(disk(D + 'tb.img'), more=USER + f' -device qemu-xhci,id=x -drive if=none,id=s1,file={out},format=raw,cache=writethrough -device usb-storage,bus=x.0,drive=s1', memory=2000)
t0 = time.time(); ok = v.until('TRY ends', int(os.environ.get('LONG', 900))); log = v.log(); open(D + 'log', 'w').write(log); v.picture().save(D + 'end.png'); v.end(); srv.shutdown(); srv2.shutdown()
say(ok, f'the whole list was done in {time.time() - t0:.0f} s')
parts = re.split(r'TRY> ', log)[1:]
def after(c, n=0): return [p for p in parts if p.startswith(c)][n]
def fine(c, words='', n=0, code='0 0'):
    try: p = after(c, n)
    except IndexError: return say(0, f'{c}: was never done')
    e = re.search(r'TRY= (\d+ \d+) (\d+) ms, (\d+)', p); say(bool(e) and e[1].startswith(code) and words in p, f'{c[:60].strip()}  ({e and e[2]} ms, {e and e[3]} of them work)' + ('' if e and e[1].startswith(code) and words in p else '\n' + p[-700:]))
fine('git clone ' + at + '/r.git /notes/r', 'Finished'); fine('git status', 'Every file is as in the last commit'); fine('git log', ''); fine('git status --porcelain', ' M README.md'); fine('git diff --stat', 'README.md'); fine('git add -A')
fine('git commit -m work', 'work in Tailorbird OS'); fine('git merge side', 'Joined'); fine('git push', 'sent'); fine('git pull', 'Nothing new'); fine('git gc', 'in one file'); fine('git status', 'Every file is as in the last commit', 2)
fine('git push ' + at + '/closed', 'new:'); fine('git clone ' + at + '/r.git /disks/OUT/direct', 'Finished'); fine('git push', 'sent', 2); fine('git status', 'Every file is as in the last commit', 3); fine('git clone http://10.0.2.2:1', 'no connection', code='43 ')
fine('git clone ' + at2 + '/r.git /notes/tls', 'Finished'); fine('git push', 'sent', 3); fine('git clone ' + at2 + '/page', 'is a website', code='43 '); fine('git fsck', 'is sound'); fine('git fsck', 'is sound', 1)
say('tok/en' not in log.replace('TRY> answer tok/en=1', ''), 'the password is nowhere in what was said')
f = git(w + '/r.git', 'fsck', '--strict'); say(f.returncode == 0, 'what was pushed is sound: git fsck --strict ' + f.stderr.decode()[-300:])
l = git(w + '/r.git', 'log', '--format=%s', '-8', 'main').stdout.decode().split('\n'); say(l[:2] == ['over https', 'on the stick'] and "Merge branch 'side'" in l, f'the history on the server: {l[:5]}')
S = D + 'out'; os.makedirs(S)
r = sh('mcopy', '-s', '-n', '-i', out, '::*', S); say(r.returncode == 0 and sh('fsck.vfat', '-n', out).returncode == 0, 'the stick is sound: fsck.vfat')
for d in ('copy', 'direct'):
    f = git(f'{S}/{d}', 'fsck', '--strict'); s = git(f'{S}/{d}', 'status', '--porcelain').stdout.decode(); say(f.returncode == 0 and s.strip() == '', f'{d} on the stick: git fsck --strict, and git status shows no difference {f.stderr.decode()[-200:]}{s[:200]}')
print(f'{len(bad)} wrong; the log is {D}log'); sys.exit(bool(bad))
