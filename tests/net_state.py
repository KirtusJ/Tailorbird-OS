#!/usr/bin/env python3
"""A network that this file plays, and takes apart piece by piece: the cable, whoever gives addresses, the router, whoever knows names, and what is
behind them. After each step the system has to say how it stands, within so many seconds, and to say the right reason.

net_state.py IMAGE [CARD], with a desktop IMAGE or one from console.sh. CARD: virtio-net-pci, e1000 or e1000e"""
import re, sys, time
import atexit, tempfile
from pathlib import Path
from net_failover import Guest
from net_peer import Net
image = sys.argv[1]; card = sys.argv[2] if len(sys.argv) > 2 else 'virtio-net-pci'; bad = []

n = Net()
folder = tempfile.TemporaryDirectory()
v = Guest(Path(folder.name), image, card, n.peer)
atexit.register(v.close)
n.peer.close()
def last(): l = re.findall(r'^network: (.*?)\r?$', v.log(), re.M); return l[-1] if l else ''
def want(what, text, most, least=0):
    a = time.time()
    while time.time() - a < most and not re.match(text, last()): time.sleep(.02)
    t = time.time() - a; ok = re.match(text, last()) and t >= least
    if not ok: bad.append(what)
    print('good ' if ok else 'WRONG', f'{what}: "{last()}" after {t:.1f} s' + ('' if ok else f', and not "{text}" within {least} to {most}'), flush=True); return ok
def steady(what, text, for_):
    'and it stays like that: no flicker'
    k = len(re.findall('^network: ', v.log(), re.M)); time.sleep(for_); m = len(re.findall('^network: ', v.log(), re.M)) - k; ok = m == 0 and re.match(text, last()); print('good ' if ok else 'WRONG', f'{what}: {m} changes in {for_} s', flush=True); ok or bad.append(what)
v.wait('The gate is open.', 120)
v.wait('network address', 90)
OK = r'Connected\. $'
want('at the start', OK, 12); steady('nothing happens', OK, 20)
v.cable(False); want('the cable is pulled', r'Not connected\. The cable is out', 1.5); steady('it stays out', 'Not connected', 3)
v.cable(True); want('it is put back', OK, 4)
n.router = False; want('the router falls silent', r'Not connected\. The router does not answer', 16); steady('it stays silent', 'Not connected', 6); n.router = True; want('it is back', OK, 6)
n.outside = False; want('nobody outside any more', r'No internet\. The router answers\. The DNS check failed\.', 75); steady('it stays like that', 'No internet', 10); n.outside = True; want('they are back', OK, 6)
n.names = False; want('who knows names is silent', r'No internet\. The router answers\. Who should know', 75); n.names = True; want('he is back', OK, 7)
v.cable(False); want('out again', 'Not connected', 1.5); n.gives = False; v.cable(True); want('nobody gives an address', r'Not connected\. The cable is in, but nobody', 13, 8); n.gives = True; want('now somebody does', OK, 6)
v.cable(False); want('out again', 'Not connected', 1.5); n.base = '192.168.44.'; v.cable(True); want('another network behind the same cable', OK, 4)
if not re.search(r'network address 192\.168\.44\.77', v.log()): bad.append('the old address stayed'); print('WRONG the old address stayed')
v.cable(False); want('out again', 'Not connected', 1.5); n.lies = '192.168.44.1'; v.cable(True); want('every name leads to the network itself', r'No internet\. This network seems to want you to sign in', 6); steady('it stays like that', 'No internet', 5); n.lies = None; want('signed in', OK, 6)
v.cable(False); want('out again', 'Not connected', 1.5); n.sign = b'https://sign.example/in'; v.cable(True); want('advertising an API does not mean we are captive', OK, 6); n.sign = None
if 'sign.example' in v.log(): bad.append('device-specific portal URI in log')
v.cable(False); want('out again', 'Not connected', 1.5); n.way = False; v.cable(True); want('a network without a router', r'No internet\. This network has no router', 6); n.way = True
v.cable(False); want('out again', 'Not connected', 1.5); n.lease = 60; v.cable(True); want('an address for a minute only', OK, 4); n.gives = False; want('nobody makes it longer', r'Not connected\. The cable is in, but nobody', 78, 50); n.gives = True; n.lease = 3600; want('and then somebody does', OK, 6)
k = len(n.asked); time.sleep(30); print(f'{len(n.asked) - k} questions for names in 30 quiet seconds'); len(n.asked) - k > 1 and bad.append('too many questions')
if len(set(n.asked)) != len(n.asked): bad.append('the same name twice: it could come from a memory')
s = [l for l in v.log().splitlines() if 'stopped:' in l]; v.close(); print('parts that stopped:', s, '\n' + f'{len(bad)} wrong', *bad, sep='\n  '); sys.exit(bool(bad or s))
