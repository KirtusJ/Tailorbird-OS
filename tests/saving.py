#!/usr/bin/env python3
"""Saving, as a person does it: with Ctrl and S, and the window where the name stands. Surfbird saves pages, pictures and files that it does not show;
Mockingbird a text, Drawing and Macaw a picture, the Terminal what it was told and what it fetched. Everything that was saved is copied to a stick, and
mtools reads it there: it has to be what the server gave, byte for byte. A disk without room, a name that is taken, and Cancel have to leave the program
running. Reported by Kirtus Justus on 25 December 2026: Surfbird was gone after Save.    usage: saving.py IMAGE [web|others]"""
import http.server, io, os, random, re, subprocess, sys, threading, time
from vm import VM, OUT, disk
from PIL import Image
iso = os.path.abspath(sys.argv[1]); only = sys.argv[2:]; bad = []; r = random.Random(7); PORT = int(os.environ.get('PORT', 8090))
def say(ok, w): print('good ' if ok else 'WRONG', w, flush=True); ok or bad.append(w)
def picture(n): f = io.BytesIO(); im = Image.new('RGB', (n, n)); im.putdata([(x * 7 % 256, y * 5 % 256, x * y % 256) for y in range(n) for x in range(n)]); im.save(f, 'PNG'); return f.getvalue()
P = {'/small.html': ('text/html', b'<title>Small</title><h1>Small</h1><p>One line.</p>\r\n'),
     '/large.html': ('text/html', b'<title>Large</title>' + b''.join(b'<p>Line %06d of a long page, with &amp; and \xc3\xa4.</p>\n' % i for i in range(20000))),
     '/pictures.html': ('text/html', b'<title>With pictures</title><p>Two:</p><img src="/one.png"><img src="/two.png"><p>after them</p>'),
     '/one.png': ('image/png', picture(90)), '/two.png': ('image/png', picture(160)),
     '/plain.txt': ('text/plain', b'a < b\nand \x00 in it, no line at the end'), '/file.bin': ('application/octet-stream', r.randbytes(3_000_001)),
     '/empty.txt': ('text/plain', b''), '/taken.html': ('text/html', b'<p>the first one'), '/huge.bin': ('application/octet-stream', r.randbytes(45_000_000)), '/again.html': ('text/html', b'<p>still here</p>'), '/': ('text/html', b'<p>no name</p>')}
asked = []
class W(http.server.BaseHTTPRequestHandler):
    def log_message(s, *a): pass
    def do_GET(s):
        p = s.path.split('?')[0]; k, b = P.get(p, ('text/plain', b'nothing')); asked.append(p); s.send_response(200); s.send_header('Content-Type', k); s.send_header('Content-Length', str(len(b))); s.end_headers(); s.wfile.write(b)
threading.Thread(target=http.server.ThreadingHTTPServer(('0.0.0.0', PORT), W).serve_forever, daemon=True).start()
def start(n):
    img = OUT + n + '.stick'; subprocess.run(f'rm -f {img}; truncate -s 64M {img}; mkfs.vfat -F 32 -n SAVED {img} > /dev/null', shell=True, check=True)
    v = VM(disk(iso), name=n, more=f' -netdev user,id=n0 -device virtio-net-pci,netdev=n0 -device qemu-xhci,id=u -drive format=raw,file={img},if=none,id=s1 -device usb-storage,bus=u.0,drive=s1'); v.until('ready after', 120); time.sleep(5); v.img = img; return v
def alive(v, w): x = re.findall(r'(\w+ stopped: (?!0\b|43\b)\d+[^\r\n]*)', v.log()); say(not x, f'{w}: no program stopped {x or ""}'); return not x
def copied(v, names):
    'to the stick, with the Terminal, and from there with mtools'
    v.open('terminal'); time.sleep(1)
    for i, n in enumerate(names): v.type(f'cp {n} /disks/SAVED/{i}.x\n'); time.sleep(1.5)
    time.sleep(3); v.picture().save(OUT + v.name.split('/')[-1] + '-end.png'); v.end(); o = {}
    for i, n in enumerate(names): q = subprocess.run(['mtype', '-i', v.img, f'::/{i}.x'], capture_output=True); o[n] = q.stdout if q.returncode == 0 else None
    return o
def same(got, want, w): say(got == want, w + ('' if got == want else f': {None if got is None else len(got)} bytes and not {len(want)}, or others'))
if not only or 'web' in only:
    v = start('saving-web'); v.open('web'); time.sleep(1)
    def go(p, t=2.5):
        n = len(asked); v.key('ctrl-l'); time.sleep(.2); v.type(f'http://10.0.2.2:{PORT}{p}\n'); end = time.time() + 20
        while p not in asked[n:] and time.time() < end: time.sleep(.1)
        say(p in asked[n:], f'{p} was asked for'); time.sleep(t)
    def save(*k):
        v.key('ctrl-s'); time.sleep(1.5)
        for x in k or ['ret']: v.key(x); time.sleep(1.2)
    pages = ['/small.html', '/large.html', '/pictures.html', '/one.png', '/plain.txt', '/file.bin']
    for p in pages:
        go(p, 6 if p in ('/large.html', '/file.bin') else 2.5); save(); v.picture().save(OUT + 'saving' + p.replace('/', '-') + '.png')
        if not alive(v, p): v.end(); print(f'{len(bad)} wrong'); sys.exit(1)
    go('/'); save(); go('/empty.txt'); save(); v.key('esc'); alive(v, 'an empty page')
    go('/taken.html'); save(); P['/taken.html'] = ('text/html', b'<p>the second one, which is longer</p>'); go('/taken.html'); save('ret', 'esc'); P['/again.html'] = P['/again.html']
    go('/huge.bin', 12); save('ret'); time.sleep(4); v.picture().save(OUT + 'saving-full.png'); alive(v, 'a disk without room')
    go('/again.html'); save('esc'); v.picture().save(OUT + 'saving-cancel.png'); alive(v, 'Cancel')
    P['/last.html'] = ('text/html', b'<p>after all of that</p>'); go('/last.html'); save(); alive(v, 'the last one')
    names = ['/notes' + p for p in pages] + ['/notes/page.html', '/notes/taken.html', '/notes/huge.bin', '/notes/again.html', '/notes/last.html', '/notes/empty.txt']; got = copied(v, names)
    for p in pages: same(got['/notes' + p], P[p][1], f'{p} is saved, {len(P[p][1]):,} bytes')
    same(got['/notes/page.html'], P['/'][1], 'an address without a name becomes page.html'); same(got['/notes/taken.html'], b'<p>the first one', 'a name that is taken: asked first, and with Cancel the old one stays')
    say(got['/notes/huge.bin'] is None, 'what has no room leaves no file'); say(got['/notes/again.html'] is None, 'Cancel leaves no file'); say(got['/notes/empty.txt'] is None, 'nothing is saved of an empty page'); same(got['/notes/last.html'], P['/last.html'][1], 'after all of that it still saves')
    # once more, and this time it is replaced
    v = start('saving-over'); v.open('web'); time.sleep(1); P['/taken.html'] = ('text/html', b'<p>the first one'); go('/taken.html'); save(); P['/taken.html'] = ('text/html', b'<p>the second one, which is longer</p>'); go('/taken.html'); save('ret', 'ret'); alive(v, 'replacing')
    same(copied(v, ['/notes/taken.html'])['/notes/taken.html'], P['/taken.html'][1], 'said twice, the new one replaces it')
if not only or 'others' in only:
    v = start('saving-others'); v.open('text'); time.sleep(1); v.type('a text\nwith two lines'); v.key('ctrl-s'); time.sleep(1.5); v.type('x.txt'); v.key('ret'); time.sleep(1.5); v.picture().save(OUT + 'saving-text.png'); alive(v, 'Mockingbird')
    v.open('drawing'); time.sleep(1.5); v.drag(500, 400, 700, 500); time.sleep(.5); v.key('ctrl-s'); time.sleep(1.5); v.key('ret'); time.sleep(3); v.picture().save(OUT + 'saving-drawing.png'); alive(v, 'Drawing')
    v.open('macaw'); time.sleep(4); v.key('ctrl-s'); time.sleep(2); v.picture().save(OUT + 'saving-macaw1.png'); v.key('ret'); time.sleep(4); v.picture().save(OUT + 'saving-macaw2.png'); alive(v, 'Macaw')
    v.open('terminal'); time.sleep(1); v.type(f'write /notes/t.txt hello there\nget http://10.0.2.2:{PORT}/file.bin /notes/got.bin\n'); time.sleep(8); v.type('ls /notes\nls /pictures\n'); time.sleep(1.5); v.picture().save(OUT + 'saving-terminal.png'); alive(v, 'Terminal')
    got = copied(v, ['/notes/t.txt', '/notes/got.bin', '/pictures/Drawing.png']); say((got['/notes/t.txt'] or b'').strip() == b'hello there', 'the Terminal writes a line'); same(got['/notes/got.bin'], P['/file.bin'][1], 'the Terminal saves what it fetched')
    try: im = Image.open(io.BytesIO(got['/pictures/Drawing.png'] or b'')); im.load(); say(len(im.convert('RGB').getcolors(1 << 24)) > 1, f'Drawing saves a picture that another program reads: {im.size}')
    except Exception as e: say(False, f'the picture of Drawing: {e}')
print(f'{len(bad)} wrong'); sys.exit(bool(bad))
