"""The guest that is tried (guest.txt: lib/wifi_station.txt and what it uses, in the humboldt command), seen from outside: what it wants from its radio, and what it
hears. Time is given to it, so a test can use the real one or make a minute pass at once."""
import os, shutil, socket, struct, subprocess, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__)); MS = 1000000; S = 1000 * MS
LOOK, TUNE, SEND, JOINED, KEY, LEAVE, KEEP, SAY = range(1, 9)
STATES = ['NONE', 'OFF', 'ALONE', 'LOOKS', 'JOINS', 'IN']; WHY = ['', 'NO_CARD', 'NO_FIRMWARE', 'CARD_FAILED', 'OFF', 'NONE_KNOWN', 'KEY', 'REFUSED', 'SILENT', 'THROWN', 'LOST', 'WEAKER', 'KILLED', 'LIED', 'UNSAFE', 'WANTS_KEY', 'OPEN']
HT = bytes([45, 26]) + bytes.fromhex('2c01' '03' 'ff' + '00' * 15 + '0000' '00000000' '00')
class Guest:
    built = {}; count = 0
    def __init__(s, humboldt, mac=b'\x02\x11\x22\x33\x44\x55', seals=0, ht=HT, say=False):
        s.mac = mac; s.talk = say; s.d = Guest.built.get(humboldt)
        if not s.d:
            s.d = Guest.built[humboldt] = tempfile.mkdtemp()
            lib = os.path.abspath(os.environ.get('LIB', HERE + '/../../lib'))
            for f in os.listdir(lib): os.symlink(lib + '/' + f, s.d + '/' + f)
            shutil.copy(HERE + '/guest.txt', s.d + '/guest_.txt'); r = subprocess.run([humboldt, 'make', 'guest_.txt', 'guest.hb'], cwd=s.d, capture_output=True, text=True); r.returncode and sys.exit(r.stdout + r.stderr)
            subprocess.run(['gcc', '-O2', '-static', '-o', s.d + '/bridge', HERE + '/bridge.c'], check=True)
        Guest.count += 1; n = Guest.count; f = f'{s.d}/s{n}'; s.l = socket.socket(socket.AF_UNIX); s.l.bind(f); s.l.listen(1)
        open(s.d + f'/setup{n}', 'wb').write(mac + bytes([seals]) + ht)
        open(s.d + f'/bridge{n}', 'w').write(f'{s.d}/bridge\0{f}')
        s.p = subprocess.Popen([humboldt, 'run', s.d + '/guest.hb', s.d + f'/bridge{n}', s.d + f'/setup{n}', '--allow', 'commands', '--allow', 'random', '--allow', 'functions', '--allow', 'log', '--steps', str(10**15), '--memory', '400000000'], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        s.events = b''; s.done = []; s.lines = []; s.kept = {}; s.keys = []; s.packets = []; s.answers = {}; s.c = None; s.channel = 0; s.first = s.receive()
    def receive(s):
        s.l.settimeout(20)
        try: s.c, _ = s.l.accept()
        except socket.timeout: raise Exception('the guest is silent; it said: ' + (s.p.stderr.read().decode() if s.p.poll() is not None else 'nothing'))
        b = b''
        while len(b) < 4 or len(b) < 4 + struct.unpack('<I', b[:4])[0]:
            d = s.c.recv(1 << 20)
            if not d: raise Exception('the bridge broke')
            b += d
        b = b[4:]; r = []
        while b: k, n = struct.unpack('<BI', b[:5]); r.append((k, b[5:5 + n])); b = b[5 + n:]
        for k, d in r:
            if k == SAY: s.lines.append(d.decode(errors='replace')); s.talk and print('   ', s.lines[-1])
            if k == KEEP: n, p = d[1:].split(b'\0', 1); s.kept[n] = (d[0], p)
            if k == KEY: s.keys.append((d[0], int.from_bytes(d[1:7], 'little'), d[7:]))
            if k == TUNE: s.channel = d[0]
            if k == 20:
                while d: n = struct.unpack('<H', d[:2])[0]; s.packets.append(d[2:2 + n]); d = d[2 + n:]
            if k > 20: s.answers[k] = d
        return r
    def event(s, k, d=b''): s.events += struct.pack('<BI', k, len(d)) + d
    def heard(s, frame, channel, signal=-50, opened=0): s.event(1, bytes([channel, signal & 255, opened]) + frame)
    def looked(s): s.event(2)
    def join(s, name, pw=b'', hides=0): s.event(4, bytes([hides]) + name + b'\0' + pw)
    def turn(s, t):
        'gives it all events and the time, and returns what it wants: a list of (what, bytes)'
        b = struct.pack('<Q', t) + s.events; s.events = b''
        try: s.c.sendall(struct.pack('<I', len(b)) + b)
        except OSError: pass
        s.c.close(); return s.receive()
    def state(s, t):
        s.event(7); r = s.turn(t); a = s.answers[22]; s.now = dict(state=STATES[a[0]], why=WHY[a[1]], percent=a[2], bars=a[3], channel=a[4], kind=a[5], name=a[29:], box=a[18:24], listed=a[24]); return r
    def odd(s, t): s.event(13); r = s.turn(t); return r, struct.unpack('<16Q', s.answers[24])
    def end(s):
        if s.p.poll() is None:
            s.event(12); b = bytes(8) + s.events
            try: s.c.sendall(struct.pack('<I', len(b)) + b); s.c.close(); s.p.wait(5)
            except Exception: s.p.kill()
        s.said = s.p.stderr.read().decode(); return s.p.returncode
