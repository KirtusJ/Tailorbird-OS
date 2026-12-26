#!/usr/bin/env python3
"""The gallery brings a model: from a server that points elsewhere, breaks off in the middle, sends too much, or something else than was announced.
One has 180 MB, more than the memory of the part that brings it.
gallery.py HUMBOLDT KERNEL.canary        builds a system of its own, with a gallery whose addresses lead here"""
import hashlib, http.server, os, re, subprocess, sys, threading, time
from vm import VM, OUT, disk
H, K = map(os.path.abspath, sys.argv[1:3]); R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); bad = []
os.makedirs(R + '/tests/tmp', exist_ok=True)
D = {n: os.urandom(1 << 16) * (s >> 16) + os.urandom(s & 65535) for n, s in (('good', 9000001), ('breaks', 7340032), ('wrong', 3000000), ('more', 5000064), ('small', 100), ('large', 180000000))}; asked = []; cut = {'breaks': 3}
class S(http.server.BaseHTTPRequestHandler):
    def log_message(s, *a): pass
    def do_GET(s):
        n = s.path.split('/')[-1]; r = s.headers.get('Range', ''); asked.append((s.path, r))
        if s.path.startswith('/from/'): s.send_response(302); s.send_header('Location', '/at/' + n if n == 'good' else 'http://10.0.2.2:8083/at/' + n); s.send_header('Content-Length', '0'); s.end_headers(); return
        if n not in D: s.send_error(404); return
        d = D[n]; a = int(re.match(r'bytes=(\d+)-', r)[1]) if r else 0; b = d[a:]
        if n == 'wrong': b = b[:-1] + bytes([b[-1] ^ 1])
        if n == 'more': b += b'x' * 5000
        s.send_response(206); s.send_header('Content-Length', str(len(b))); s.end_headers()
        if cut.get(n): cut[n] -= 1; b = b[:1500000]
        try: s.wfile.write(b); s.wfile.flush()
        except OSError: pass
        s.close_connection = True
threading.Thread(target=http.server.ThreadingHTTPServer(('0.0.0.0', 8083), S).serve_forever, daemon=True).start()
line = lambda n, size=None: f'{n}|here|Test {n}|{size or len(D[n])}|{hashlib.sha256(D[n]).hexdigest()}|http://10.0.2.2:8083/from/{n}|1|a test\n'
open(R + '/tests/tmp/gallery.txt', 'w').write('# test\n' + ''.join(line(n) for n in D) + line('huge', 1).replace('|here|Test huge|1|', '|here|Test huge|900000000000|') if 0 else '# test\n' + ''.join(line(n) for n in D) + 'huge|here|Too large|900000000000|00|http://10.0.2.2:8083/at/good|1|a test\nnobody|here|Nobody|1000|00|http://10.0.2.2:8083/at/nobody|1|a test\nfar|openai|Far|https://far.example/v1|m|100|a test\n')
l = open(R + '/system.txt').read().replace('file gallery.txt assets/gallery.txt', 'file gallery.txt tests/tmp/gallery.txt') + 'file new/settings/start tests/console/start\nfile new/settings/models tests/console/models\n'; open(R + '/gallery.list', 'w').write(l); subprocess.run(['cp', K, R + '/kernel.canary'])
i = OUT + 'gallery.img'; r = subprocess.run([H, 'run', 'build.txt', 'gallery.list', '--read', '.', '--allow', 'programs', '--allow', 'log', '--memory', '1800000000', '--steps', '1000000000000', '--output', i], cwd=R, capture_output=True, text=True); os.remove(R + '/gallery.list'); r.returncode and sys.exit(r.stdout[-300:] + r.stderr[-300:])
keep = OUT + 'gallery.disk'; subprocess.run(['cp', i, keep]); os.truncate(keep, os.path.getsize(i) + (500 << 20)); v = VM(disk(keep, keep=True), name='gallery'); v.until('console ready', 90) or sys.exit('no start'); v.connect(); v.until('network: Connected', 20)
def check(ok, w): print('good ' if ok else 'WRONG', w, flush=True); ok or bad.append(w)
def get(n, want, most=90):
    at = len(v.told()); v.line('get ' + n); end = time.time() + most; t = ''
    while time.time() < end and not re.search(want, t): v.line('gallery'); time.sleep(.7); t = v.told()[at:].replace('\r', '')
    m = re.search(want, t); check(bool(m), f'{n}: {m[0].strip() if m else t[-300:]!r}'); return m
get('good', r'good: it is here'); get('large', r'large: it is here', 300); get('breaks', r'breaks: it is here'); check(sum(p == '/at/breaks' for p, r in asked) == 4 and any(r == 'bytes=1500000-' or int(r[6:-1]) > 1000000 for p, r in asked if p == '/at/breaks' and r), 'it went on where it was: ' + ', '.join(r for p, r in asked if p == '/at/breaks'))
get('more', r'more: it is here'); get('small', r'small: it is here'); get('wrong', r'wrong: ! what came is not what the gallery names.*'); get('huge', r'huge: ! it needs 900(\.0)? GB, and only [\d.]+ MB are free.*'); get('nobody', r'nobody: ! .*404', 120); get('nothing', r'! there is no such model in the gallery'); at = len(v.told()); v.line('get far'); v.line('models'); time.sleep(1); t = v.told()[at:]
check('good|local|/models/good.gguf|Test good|1500|no' in t and 'far|openai|https://far.example/v1|m|100|no' in t and 'wrong|' not in t, 'the list of models: ' + repr(t[-420:])); at = len(v.told()); v.line('list /models'); time.sleep(1); t = v.told()[at:]; check(all(f'{n}.gguf  {len(D[n])}' in t for n in ('good', 'breaks', 'more', 'small', 'large')) and 'wrong' not in t and 'huge' not in t, 'the folder: ' + repr(t)); first = [x for x in v.log().splitlines() if 'stopped:' in x]; v.line('off'); time.sleep(3); v.end()
b = open(keep, 'rb').read(); check(all(D[n][:4096] in b and D[n][-3000:-1] in b for n in ('good', 'more', 'large')), 'the bytes are on the disk')
v = VM(disk(keep, keep=True), name='gallery2'); v.until('console ready', 90); v.connect(); at = len(v.told()); v.line('list /models'); time.sleep(1.5); t = v.told()[at:]; check(all(f'{n}.gguf  {len(D[n])}' in t for n in ('good', 'breaks', 'more', 'small', 'large')), 'and still after a new start'); s = first + [x for x in v.log().splitlines() if 'stopped:' in x]; v.end(); print('parts that stopped:', s); print(f'{len(bad)} wrong'); sys.exit(bool(bad or s))
