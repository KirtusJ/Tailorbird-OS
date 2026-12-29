#!/usr/bin/env python3
"""Run the guest HTTP client over two isolated networks with identical addresses.

From the repository after building the kernel and hall, run
HUMBOLDT=../humboldt/humboldt python3 tests/net_paths.py
Requires cryptography, QEMU, OVMF and an x86-64 Linux host.
The image has a test desk and a temporary trust root. Nothing listens on the host.
"""
import datetime
import os
from pathlib import Path
import ssl
import struct
import subprocess
import sys
import tempfile
import threading

from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec

from net_dhcp import H, ROOT, checksum
from net_failover import Guest
from net_peer import Net


def identity(tmp, files):
    ca = ec.generate_private_key(ec.SECP256R1())
    site = ec.generate_private_key(ec.SECP256R1())
    today = datetime.datetime.now(datetime.timezone.utc)

    def name(text):
        return x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, text)])

    def cert(label, key, issuer):
        b = (x509.CertificateBuilder().subject_name(name(label)).issuer_name(name("Temporary local CA"))
             .public_key(key.public_key()).serial_number(x509.random_serial_number())
             .not_valid_before(today - datetime.timedelta(days=2))
             .not_valid_after(today + datetime.timedelta(days=2))
             .add_extension(x509.BasicConstraints(issuer, None), True))
        if not issuer:
            b = b.add_extension(x509.SubjectAlternativeName([x509.DNSName(label)]), False)
        return b.sign(ca, hashes.SHA256()).public_bytes(serialization.Encoding.PEM)

    (tmp / 'root.pem').write_bytes(cert('Temporary local CA', ca, True))
    private = site.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                 serialization.NoEncryption())
    (tmp / 'site.pem').write_bytes(cert('link.test', site, False) + private)
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_3
    ctx.load_cert_chain(tmp / 'site.pem')
    subprocess.run([sys.executable, 'tests/library/roots.py', files / 'roots', tmp / 'root.pem'], check=True)
    return ctx


def build(tmp, files):
    spec = Path('system.txt').read_text()
    for entry, replace in [('program desk programs/desk.txt', 'program desk tests/programs/net_paths.txt'),
                           ('file roots assets/roots', f'file roots {files}/roots')]:
        if spec.count(entry) != 1:
            raise ValueError(f'unexpected manifest entry {entry}')
        spec = spec.replace(entry, replace)
    (files / 'site.list').write_text(spec)
    result = subprocess.run([H, 'run', 'build.txt', files / 'site.list', '--read', '.', '--allow',
                             'programs', '--allow', 'log', '--memory', '1800000000', '--steps',
                             '1000000000000', '--output', tmp / 'site.iso'], capture_output=True, text=True)
    if result.returncode:
        sys.exit(f'build returned {result.returncode}\n' + (result.stdout + result.stderr)[-1000:])


class Site(Net):
    """Only the single-request, in-order TCP dialogue needed for a local TLS 1.3 GET."""
    def __init__(self, ctx, road):
        self.ctx = ctx
        self.road = road
        self.partial_ack = threading.Event()
        self.partial_end = None
        self.sites = self.dns_count = 0
        super().__init__()

    def response(self, request):
        """Body bytes and advertised length. A short body waits for a link change."""
        if request.startswith(b'GET /partial HTTP/') and self.road == 'wire':
            return b'old-path', 50000
        if not request.startswith(b'GET /receipt HTTP/'):
            raise ValueError('unexpected request')
        self.sites += 1
        body = f'{self.road}-{self.sites}'.encode()
        return body, len(body)

    def dns(self, me, who, port, d):
        if not d[12:].startswith(b'\x04link\x04test\0'):
            return super().dns(me, who, port, d)
        self.dns_count += 1
        answer = b'\xc0\x0c\0\x01\0\x01\0\0\0\x3c\0\x04' + self.ip(1)
        self.udp(me, self.ip(1), who, 53, port,
                 d[:2] + b'\x81\x80' + d[4:6] + struct.pack('>H', 1) + bytes(4) + d[12:] + answer)

    def tcp(self, me, who, p):
        port, dst, seq = struct.unpack_from('>HHI', p)
        if dst != 443:
            return
        data = p[(p[12] >> 4) * 4:]

        def emit(flags, payload=b''):
            u = struct.pack('>HHIIBBHHH', 443, port, self.seq & 0xffffffff, self.ack & 0xffffffff,
                            80, flags, 32768, 0, 0) + payload
            ck = checksum(self.ip(1) + who + struct.pack('>HH', 6, len(u)) + u)
            h = struct.pack('>BBHHHBBH', 0x45, 0, 20 + len(u), 3, 0, 64, 6, 0) + self.ip(1) + who
            self.send(me + self.mac + b'\x08\x00' + h[:10] + struct.pack('>H', checksum(h))
                      + h[12:] + u[:16] + struct.pack('>H', ck) + u[18:])
            self.seq += len(payload) + int(bool(flags & 3))

        if p[13] & 2:
            self.seq, self.ack = 57481, seq + 1
            self.incoming, self.outgoing = ssl.MemoryBIO(), ssl.MemoryBIO()
            self.stream = self.ctx.wrap_bio(self.incoming, self.outgoing, server_side=True)
            self.request, self.done = b'', False
            return emit(18)
        ack = struct.unpack_from('>I', p, 8)[0]
        if (port, ack) == self.partial_end and (p[13] & 0x17) == 0x10:
            self.partial_ack.set()
        if not data and not (p[13] & 1):
            return
        if seq != self.ack & 0xffffffff:
            return emit(16)
        self.ack += len(data) + int(bool(p[13] & 1))
        if self.done:
            return emit(16)
        self.incoming.write(data)
        try:
            self.stream.do_handshake()
            self.request += self.stream.read()
            if b'\r\n\r\n' in self.request:
                reply, length = self.response(self.request)
                self.stream.write(b'HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nConnection: close\r\n'
                                  b'Content-Length: ' + str(length).encode() + b'\r\n\r\n' + reply)
                if len(reply) < length:
                    # The length promises more than we send. Wait for a TCP acknowledgement
                    # of this record before pulling the cable. Do not send FIN or close_notify.
                    chunk = self.outgoing.read()
                    self.partial_end = (port, (self.seq + len(chunk)) & 0xffffffff)
                    return emit(24, chunk)
                self.done = True
                self.stream.unwrap()
        except ssl.SSLWantReadError:
            pass
        b = self.outgoing.read()
        if not b:
            return emit(16)
        for i in range(0, len(b), 1100):
            emit(24, b[i:i + 1100])
        if self.done:
            emit(17)


def run():
    os.chdir(ROOT)
    Path('tests/tmp').mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir='tests/tmp') as f, tempfile.TemporaryDirectory() as t:
        tmp, files = Path(t), Path(f).resolve().relative_to(ROOT)
        ctx = identity(tmp, files)
        build(tmp, files)
        a, b = Site(ctx, 'wire'), Site(ctx, 'usb')
        guest = Guest(tmp, tmp / 'site.iso', 'virtio-net-pci', a.peer, b.peer)
        try:
            for i, (path, receipt) in enumerate([('Ethernet', 'wire-1'), ('USB network', 'usb-1'),
                                                 ('Ethernet', 'wire-2')]):
                guest.wait(f'TEST path {i} {path}', 120)
                guest.wait(f'TEST result 200 text/plain {receipt}', 45)
            if not a.partial_ack.wait(30):
                raise AssertionError('wired peer saw no ACK for the partial response: ' + guest.log()[-700:])
            guest.cable(False)
            guest.wait('TEST interrupted request failed cleanly', 10)
            guest.wait('TEST retry 200 text/plain usb-2', 25)
            guest.wait('TEST done')
            counts = (a.sites, b.sites, a.dns_count, b.dns_count)
            if counts != (2, 2, 2, 2) or ' stopped:' in guest.log():
                raise AssertionError(f'wire/USB receipts, then DNS counts: {counts}\n' + guest.log()[-1400:])
            print('good  independent DNS and HTTPS on each path, same IPv4 address')
        finally:
            guest.close()


if __name__ == '__main__':
    run()
