#!/usr/bin/env python3
"""Boot a disposable guest and act as two DHCP servers on a private socket pair.

python3 tests/net_dhcp_vm.py made.iso [virtio-net-pci|e1000|e1000e]
Set OVMF_CODE and OVMF_VARS for a private firmware install. No host-facing NIC.
"""
from pathlib import Path
import socket
import struct
import sys
import tempfile
import time

import net_dhcp as dhcp
from net_failover import Guest


def receive(sock, size):
    data = bytearray()
    while len(data) < size:
        part = sock.recv(size - len(data))
        if not part:
            raise EOFError('guest closed the virtual cable')
        data += part
    return bytes(data)


def send(sock, frame):
    sock.sendall(struct.pack('>I', len(frame)) + frame)


def request(sock, kind, to, source, selecting=False, timeout=20):
    start = time.monotonic()
    while time.monotonic() - start < timeout:
        sock.settimeout(timeout - (time.monotonic() - start))
        n, = struct.unpack('>I', receive(sock, 4))
        assert 14 <= n <= 65536
        packet = receive(sock, n)
        if packet[12:14] == b'\x08\x06' and packet[20:22] == b'\0\x01':
            server = packet[38:42]
            assert struct.unpack('>I', server)[0] in (dhcp.SERVER, dhcp.BACKUP)
            send(sock, dhcp.MAC + dhcp.GATE + bytes.fromhex('08060001080006040002') +
                 dhcp.GATE + server + dhcp.MAC + packet[28:32])
            continue
        if packet[12:14] != b'\x08\0' or packet[23] != 17 or packet[34:38] != b'\0D\0C':
            continue
        xid, = struct.unpack_from('>I', packet, 46)
        dhcp.inspect_frame(packet, kind, to, source, selecting, xid=xid)
        elapsed = time.monotonic() - start
        print(f'good DHCP {kind}, to {socket.inet_ntoa(packet[30:34])}, ciaddr '
              f'{socket.inet_ntoa(packet[54:58])}, after {elapsed:.2f} s', flush=True)
        return xid
    raise TimeoutError('expected DHCP request')


def send_reply(sock, xid, kind, server=dhcp.SERVER, to=dhcp.ALL):
    send(sock, dhcp.server_frame(kind, server, to, lease=8, t1=2, t2=5, xid=xid))


def check(sock):
    discover = request(sock, 1, dhcp.ALL, 0, timeout=180)
    send_reply(sock, discover, 2)
    choose = request(sock, 3, dhcp.ALL, 0, selecting=True)
    assert choose == discover
    send_reply(sock, choose, 5)
    # Ignore T1. Accept a grant by the second server at T2.
    renewal = request(sock, 3, dhcp.SERVER, dhcp.IP)
    rebind = request(sock, 3, dhcp.ALL, dhcp.IP)
    assert renewal != rebind
    send_reply(sock, rebind, 5, server=dhcp.BACKUP)
    request(sock, 3, dhcp.BACKUP, dhcp.IP)
    # Suppress both renewals until the lease expires.
    request(sock, 3, dhcp.ALL, dhcp.IP)
    discover = request(sock, 1, dhcp.ALL, 0)
    send_reply(sock, discover, 2)
    choose = request(sock, 3, dhcp.ALL, 0, selecting=True)
    assert choose == discover
    send_reply(sock, choose, 5)
    renewal = request(sock, 3, dhcp.SERVER, dhcp.IP)
    send_reply(sock, renewal, 6)
    request(sock, 1, dhcp.ALL, 0)
    print('good T1, T2, takeover, expiry, reacquisition, NAK and restart')


def run(folder, image, card):
    sock, wire = socket.socketpair()
    with sock, wire:
        guest = Guest(folder, image, f"{card},mac={dhcp.MAC.hex(':')}", wire)
        wire.close()
        try:
            check(sock)
            assert ' stopped:' not in guest.log()
        finally:
            guest.close()


if __name__ == '__main__':
    if not __debug__:
        sys.exit('Run without -O to enable assertions')
    with tempfile.TemporaryDirectory() as d:
        run(Path(d), sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else 'virtio-net-pci')
