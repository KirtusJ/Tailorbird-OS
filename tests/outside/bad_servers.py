#!/usr/bin/env python3
"""The whole system against servers that break one rule each, and a man in the middle without a key. usage: bad_servers.py, with HUMBOLDT and kernel.canary as for run.py
First OpenSSL, as a client, against the same servers: --openssl. It says whether the servers are what they are meant to be."""
import json, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/..'); control = '--openssl' in sys.argv
from run import *
d = OUT + 'outside'; p = subprocess.Popen([PY, 'tests/outside/liar.py', d], stdout=subprocess.PIPE, stderr=open(OUT + 'liar.log', 'w'), text=True); w = p.stdout.readline().split(); C = json.load(open(d + '/cases')); body = {int(w[2]), int(w[3])}; got = {}
try:
    if control:
        import socket, ssl
        for n in range(len(C)):
            x = ssl.create_default_context(cafile=d + '/root.crt'); x.minimum_version = ssl.TLSVersion.TLSv1_3; b = b''
            try:
                s = x.wrap_socket(socket.create_connection(('127.0.0.1', 9100 + n), 10), server_hostname='a.test', suppress_ragged_eofs=False); s.sendall(b'GET / HTTP/1.1\r\nHost: a.test\r\n\r\n'); 
                while 1:
                    r = s.recv(65536)
                    if not r: break
                    b += r
                h, _, b = b.partition(b'\r\n\r\n'); whole = b''
                if b'chunked' in h:
                    while b: k, _, b = b.partition(b'\r\n'); k = int(k, 16); whole += b[:k]; b = b[k + 2:]; fin = k == 0
                    b = whole; assert fin, 'chunks without an end'
                got[n] = (200, len(b), '')
            except Exception as e: got[n] = (0, 0, re.sub(r'\(_ssl.*', '', str(e))[:90] or repr(e))
    else:
        subprocess.run([PY, 'tests/library/roots.py', TMP + 'roots', d + '/root.crt'], check=True, stdout=subprocess.DEVNULL); open(TMP + 'names', 'w').write('10.0.2.2 a.test\n'); open(TMP + 'many', 'w').write(str(len(C)))
        open(TMP + 'bad_servers.txt', 'w').write(open('tests/outside/bad_servers.txt').read()); i = image('bad_servers', '../tmp/bad_servers', instead={'roots': TMP + 'roots', 'new/settings/names': TMP + 'names'}, add=[f'file many {TMP}many']); v = VM(disk(i)); v.until('end of test', 400); l = v.log(); v.end()
        got = {int(a): (int(b), int(c), e.strip()) for a, b, c, e in re.findall(r'^liar (\d+) \| (\d+) \| (\d+) \| (.*)$', l, re.M)}; stops = [x for x in l.split('\n') if ' stopped: ' in x]; stops and print('stopped:', stops); print(*re.findall('the first server.*', l))
finally: p.kill()
bad = 0
for n, (want, what, sec) in enumerate(C):
    s, k, why = got.get(n, (-1, 0, 'no answer to this question')); took = s == 200; ok = took == bool(want) and (not want or k in body) and s >= 0; bad += not ok
    print(f'{"good " if ok else "WRONG"} {n:2} {what:62} {"RFC " + sec if sec else "":16} {"taken, " + str(k) + " bytes" + ("" if k in body else " of more") if took else "refused: " + why}')
done(not bad and len(got) == len(C), f'{len(C)} servers, {bad} wrong')
