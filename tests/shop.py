#!/usr/bin/env python3
"""The shop: installing, updating, going back, uninstalling, and a server that does everything wrong that a server can do wrong.
shop.py HUMBOLDT KERNEL.canary      builds a system of its own whose shop lies here. What is installed is compared with what this file made"""
import hashlib, http.server, json, os, re, subprocess, sys, threading, time
from vm import VM, OUT, disk, USER
H, K = map(os.path.abspath, sys.argv[1:3]); R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); bad = []; PORT = 8091
sha = lambda b: hashlib.sha256(b).hexdigest(); F = {}; asked = []; cut = {}; serial = 5
def package(name, version, program, kind='command', rights='own', files={}, say=None, listed=None, **more):
    "puts a package on the server and gives its line for the list. say: what package.json says instead, listed: the same for the list"
    fs = {'main.txt': program.encode(), **files}; d = dict(index=1, name=name, title=name.capitalize() + ' Test', version=version, kind=kind, about='a test', rights=rights, memory=32, program='main.txt', by='tests', licence='none',
             files=[dict(path=p, size=len(b), sha256=sha(b)) for p, b in fs.items()], **more); d.update(say or {}); j = json.dumps(d).encode()
    for p, b in fs.items(): F[f'{name}/{p}'] = b
    F[f'{name}/package.json'] = j; e = {k: v for k, v in d.items() if k not in ('files', 'index')}; e.update(size=sum(map(len, fs.values())), package=dict(size=len(j), sha256=sha(j)), rights=rights); e.update(listed or {}); return e
HELLO = 'use os, files\nfn main(w, f) {\n    for i in 0 .. len(w) { if w[i] == 0 { w = w[0 : len(w)] } }\n    log("working\\n")\n    is_saved("/packages/hello/files/kept", join(w, "|VERSION"))\n    return join("hello VERSION ", w, "|", f)\n}\n'
NOSY = '''use os, files, net, shop
fn main(w, f) {
    o = "nosy"
    if kind(read("/notes/secret.txt")) == 2 { o = join(o, " READ-NOTES") }
    if kind(read("/settings/desk")) == 2 { o = join(o, " READ-SETTINGS") }
    if kind(read("/packages/list")) == 2 { o = join(o, " READ-LIST") }
    if kind(read("/packages/nosy/files/../../list")) == 2 { o = join(o, " READ-DOTS") }
    if kind(ask(FILES | LIST << 8, "/", nil, nil)) == 2 { o = join(o, " LIST-ROOT") }
    if is_saved("/notes/planted.txt", "x") { o = join(o, " WROTE-NOTES") }
    if is_saved("/packages/hello/1.0/program", "x") { o = join(o, " WROTE-OTHER") }
    if is_saved("/packages/list", "x") { o = join(o, " WROTE-LIST") }
    if kind(ask(FILES | REMOVE << 8, "/packages", 1, nil)) == 1 { o = join(o, " REMOVED") }
    if is_saved("/packages/nosy/files/mine", "x") { o = join(o, " own-file") }
    return o
}
'''
BIG = os.urandom(3_000_000)
packages = lambda: [package('hello', '1.0', HELLO.replace('VERSION', '1')), package('window', '0.3', 'use os, gui\nfn main() { g = ui("Window Test", 300, 200, 0) while step(g, EVER) { clear(g) show(g) } }\n'.replace('os, gui', 'os, gui, words'), kind='app'),
    package('nosy', '1', NOSY), package('breaks', '1', 'fn main() { return 1 }\n', files={'files/big.bin': BIG}), package('slow', '1', 'fn main() { return 1 }\n', files={'big.bin': BIG[:2_000_000]}),
    package('wrong', '1', 'fn main() { return 1 }\n', files={'data.bin': b'a' * 5000}), package('greedy', '1', 'fn main() { return 1 }\n', say={'rights': 'files net'}), package('power', '1', 'fn main() { return 1 }\n', rights='own devices'),
    package('path', '1', 'fn main() { return 1 }\n', files={'../../../settings/desk': b'x'}), package('syntax', '1', 'fn main() { return 1 +* }\n'), package('gone', '1', 'fn main() { return 1 }\n', files={'missing.bin': b'x' * 100}),
    package('other', '1', 'fn main() { return 1 }\n', say={'name': 'hello'}, listed={'name': 'other'}), package('huge', '1', 'fn main() { return 1 }\n', listed={'package': dict(size=900_000_000_000, sha256='0' * 64)}), package('short', '1', 'fn main() { return 1 }\n', listed={'package': dict(size=10, sha256='12')}),
    package('imported', '1', 'use base\nfn main() { return join("base says ", from_base()) }\n', files={'base.txt': b'fn from_base() { return "yes" }\n'}), package('lib', '1', 'use nothere\nfn main() { return 1 }\n')]
def index(): return json.dumps(dict(index=1, serial=serial, packages=packages()), ensure_ascii=False).encode()
INDEX = index(); F['wrong/data.bin'] = b'b' * 5000; del F['gone/missing.bin']; cut['breaks/files/big.bin'] = 3
class S(http.server.BaseHTTPRequestHandler):
    def log_message(s, *a): pass
    def do_GET(s):
        global INDEX, serial
        n = s.path.lstrip('/'); r = s.headers.get('Range', ''); asked.append((n, r))
        if n == 'index.json': b = INDEX; w = len([x for x in asked if x[0] == n]); 
        else: b = F.get(n)
        if n == 'index.json' and w == 2: b = b.replace(b'"serial": 5', b'"serial": 3')
        if n == 'index.json' and w == 3: b = b[:len(b) // 2]
        if n == 'index.json' and w == 4: b = b'<html>Please sign in</html>'
        if n == 'index.json' and w >= 5:
            serial = 6; e = package('hello', '2.0', HELLO.replace('VERSION', '2')); d = json.loads(INDEX); d['serial'] = 6; d['packages'][0] = e; b = json.dumps(d).encode()
        if b is None: s.send_error(404); return
        a = int(re.match(r'bytes=(\d+)-', r)[1]) if r else 0; s.send_response(206 if r else 200); b = b[a:]; s.send_header('Content-Length', str(len(b))); s.end_headers()
        if cut.get(n): cut[n] -= 1; b = b[:900000]
        try:
            if n == 'slow/big.bin':
                for i in range(0, len(b), 20000): s.wfile.write(b[i:i + 20000]); s.wfile.flush(); time.sleep(.05)
            else: s.wfile.write(b)
        except OSError: pass
        s.close_connection = True
threading.Thread(target=http.server.ThreadingHTTPServer(('0.0.0.0', PORT), S).serve_forever, daemon=True).start()
STEPS = '''do look
list
do add hello
list
run hello one two
read /packages/hello/files/kept
do add window
launch +window
do add nosy
run nosy
list
do add breaks
do add slow
do add wrong
do add greedy
do add power
do add path
do add syntax
do add gone
do add other
do add huge
do add short
do add lib
do add nothing
do add ../../settings
do add imported
run imported
list
do look
do look
do look
do add hello
list
do look
do add hello
run hello three
list
do back hello
run hello four
list
do back hello
run hello five
write /packages/hello/2.0/code
run hello six
do add hello
run hello seven
do remove hello
run hello eight
read /packages/hello/files/kept
do add hello
do erase hello
read /packages/hello/files/kept
do back window
list
'''
def main():
    os.makedirs(R + '/tests/tmp', exist_ok=True); open(R + '/tests/tmp/shop_try', 'w').write(STEPS); open(R + '/tests/tmp/shop', 'w').write(f'http://10.0.2.2:{PORT}/\n'); open(R + '/tests/tmp/secret', 'w').write('secret')
    l = open(R + '/system.txt').read().replace('program start programs/start.txt', 'program start tests/programs/shop_try.txt\nprogram start_ programs/start.txt') + 'file new/settings/shop_try tests/tmp/shop_try\nfile new/settings/shop tests/tmp/shop\nfile new/notes/secret.txt tests/tmp/secret\n'
    open(R + '/shop.list', 'w').write(l); (open(K, 'rb').read() == open(R + '/kernel.canary', 'rb').read()) or subprocess.run(['cp', K, R + '/kernel.canary']); i = OUT + 'shop.img'
    r = subprocess.run([H, 'run', 'build.txt', 'shop.list', '--read', '.', '--allow', 'programs', '--allow', 'log', '--memory', '1800000000', '--steps', '1000000000000', '--output', i], cwd=R, capture_output=True, text=True); os.remove(R + '/shop.list'); r.returncode and sys.exit(r.stdout[-300:] + r.stderr[-300:])
    keep = OUT + 'shop.disk'; subprocess.run(['cp', i, keep]); os.truncate(keep, os.path.getsize(i) + (200 << 20)); v = VM(disk(keep, keep=True), name='shop', memory=2000, more=USER); v.until('SHOP DONE', 400); L = v.log().replace('\r', ''); v.picture().save(OUT + 'shop.png'); v.end()
    got = re.findall(r'^SHOP (.*)$', L, re.M); '-v' in sys.argv and print('\n'.join(got)); at = 0
    def see(want, what):
        "the next answer has to fit"
        nonlocal at
        while at < len(got) and got[at].startswith('live '): at += 1
        ok = at < len(got) and re.search(want, got[at]) is not None; print('good ' if ok else 'WRONG', what, '' if ok else f'  {got[at] if at < len(got) else "nothing"!r}', flush=True); ok or bad.append(what); at += 1
    none = r'Nothing was installed'
    for want, what in ((r'^do look: \+$|^look: \+$', 'the newest list comes'), (r'^list: $', 'nothing is installed'), (r'^add hello: \+Hello Test 1\.0 is installed.*type hello', 'a command is installed'), (r'^list: hello 1\.0, $', 'it stands in the list'),
        (r'^run hello: 0 hello 1 one two\|/notes$', 'it gets its words and the folder'), (r'kept: one two\|1$', 'it keeps something'), (r'^add window: \+Window Test 0\.3 is installed.*list of programs', 'a program with a window is installed'), (r'^launch \+window: started', 'and the desk starts it'),
        (r'^add nosy: \+', 'a nosy one is installed'), (r'^run nosy: 0 nosy own-file$', 'and gets nowhere but into its own folder'), (r'^list: hello 1\.0, window 0\.3, nosy 1, $', 'the list is as it was'), (r'^add breaks: \+', 'one whose download breaks three times'),
        (r'^add slow ?: Stopped\. Nothing', 'one that is stopped in the middle'), (r'^add wrong: .*checksum is a different one', 'other bytes than were announced'), (r'^add greedy: .*asks for more than', 'wants more than the list says'), (r'^add power: .*no program from the shop gets', 'wants what nobody gets'),
        (r'^add path: .*name that is not allowed', 'wants to write elsewhere'), (r'^add syntax: It could not be prepared for this system', 'does not compile'), (r'^add gone: .*does not have this file any more.*404', 'a file is missing on the server'), (r'^add other: .*does not fit', 'calls itself something else'),
        (r'^add huge: .*damaged here', 'an impossible size'), (r'^add short: .*damaged here', 'a checksum that is none'), (r'^add lib: It needs a part that is not there: nothere', 'a library that is not there'), (r'^add nothing: The shop has no program', 'a name nobody knows'), (r'^add \.\./\.\./settings: This is no name', 'a name that leads elsewhere'),
        (r'^add imported: \+', 'one with a library of its own'), (r'^run imported: 0 base says yes', 'and it uses it'), (r'^list: hello 1\.0, window 0\.3, nosy 1, breaks 1, imported 1, $', 'nothing that failed is in the list'),
        (r'^look: What came is older', 'an older list is refused'), (r'^look: What came is no list', 'half a list is refused'), (r'^look: What came is no list', 'a page to sign in is no list'), (r'^add hello: \+.*1\.0 is installed', 'installing the same once more'), (r'^list: window', 'the list'),
        (r'^look: \+$', 'a newer list comes'), (r'^add hello: \+Hello Test 2\.0', 'the new version'), (r'^run hello: 0 hello 2 three', 'runs'), (r'hello 2\.0, $', 'and stands in the list'), (r'^back hello: \+Hello Test is version 1\.0 again', 'back to the one before'), (r'^run hello: 0 hello 1 four', 'runs'), (r'hello 1\.0, $', 'list'),
        (r'^back hello: \+Hello Test is version 2\.0 again', 'and forward'), (r'^run hello: 0 hello 2 five', 'runs'), (r'^write .*: 1$', 'somebody changes its machine code'), (r'^run hello: (\d+ |Its files)', 'what was changed is not started as it was'), (r'^add hello: \+', 'installing again repairs it'), (r'^run hello: 0 hello 2 seven', 'runs'),
        (r'^remove hello: \+.*uninstalled.*kept', 'uninstalled'), (r'^run hello: not installed', 'gone'), (r'kept: seven\|2', 'what it saved is there'), (r'^add hello: \+', 'installed again'), (r'^erase hello: \+.*deleted', 'uninstalled with everything'), (r'kept: nothing', 'nothing of it is there'), (r'^back window: There is no version', 'nothing to go back to'), (r'^list: window 0\.3, nosy 1, breaks 1, imported 1, $', 'the list at the end')): see(want, what)
    live = [x for x in got if x.startswith('live hello: working')]; ok = len(live) >= 5; print('good ' if ok else 'WRONG', 'what a command logs is seen while it runs'); ok or bad.append('live')
    r = [x for n, x in asked if n == 'breaks/files/big.bin']; ok = len(r) == 4 and all(x for x in r[1:]); print('good ' if ok else 'WRONG', 'the broken download went on where it was', r); ok or bad.append('range')
    b = open(keep, 'rb').read(); ok = BIG[:4096] in b and BIG[-4000:] in b; print('good ' if ok else 'WRONG', 'its bytes are on the disk'); ok or bad.append('disk')
    m = re.search(r'^(?!SHOP|@@).*stopped: .*$', L, re.M); st = [x for x in re.findall(r'^.*stopped: .*$', L, re.M) if 'SHOP' not in x and not re.match(r'(shopper stopped: 43|hello stopped: 1) ', x)]; print('parts that stopped, but for the one that was told to and the one that was changed:', st); print(f'{len(bad)} wrong'); return bool(bad or st)
if __name__ == '__main__': sys.exit(main())
