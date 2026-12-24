#!/usr/bin/env python3
"""The firewall in the whole system: a machine from outside knocks at a port that nobody has opened, and gets no answer, not even that nobody
is there. network_wall.py IMAGE"""
import socket, sys, time
from vm import VM, disk
v = VM(disk(sys.argv[1]), ' -netdev user,id=n0,hostfwd=tcp:127.0.0.1:18080-:8080 -device virtio-net-pci,netdev=n0', name='wall')
if not v.until('ready after', 90) or not v.until('network address', 20): sys.exit('it did not start')
time.sleep(2); s = socket.create_connection(('127.0.0.1', 18080), 5); s.settimeout(4)
try: s.sendall(b'hello'); r = s.recv(10); r = 'closed' if r == b'' else repr(r)
except socket.timeout: r = 'silence'
except OSError as e: r = type(e).__name__
print('a knock at a closed port:', r); sys.exit(r != 'silence')
