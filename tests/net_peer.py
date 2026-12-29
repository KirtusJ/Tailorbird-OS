"""Private DHCP, ARP and DNS peer shared by the isolated QEMU tests."""
import socket
import struct
import threading

from net_dhcp import checksum


class Net:
    def __init__(self):
        self.gives = self.router = self.names = self.outside = self.way = True
        self.lies = self.sign = None
        self.lease, self.base = 3600, '10.9.8.'
        self.asked = []
        self.mac = bytes.fromhex('020000000001')
        self.sock, self.peer = socket.socketpair(type=socket.SOCK_DGRAM)
        threading.Thread(target=self.run, daemon=True).start()

    def ip(self, n):
        return socket.inet_aton(self.base + str(n))

    def send(self, packet):
        self.sock.send(packet)

    def udp(self, to_mac, src, dst, sp, dp, data):
        datagram = struct.pack('>4H', sp, dp, 8 + len(data), 0) + data
        h = struct.pack('>BBHHHBBH', 0x45, 0, 20 + len(datagram), 1, 0, 64, 17, 0) + src + dst
        h = h[:10] + struct.pack('>H', checksum(h)) + h[12:]
        self.send(to_mac + self.mac + b'\x08\x00' + h + datagram)

    def tcp(self, me, who, packet):
        """Only the site fixture handles TCP."""

    def run(self):
        while True:
            frame = self.sock.recv(4096)
            if not frame:
                return
            me = frame[6:12]
            if frame[12:14] == b'\x08\x06' and self.router and frame[21] == 1 and frame[38:42] == self.ip(1):
                self.send(me + self.mac + bytes.fromhex('08060001080006040002') + self.mac
                          + self.ip(1) + me + frame[28:32])
            if frame[12:14] != b'\x08\x00':
                continue
            end = 14 + int.from_bytes(frame[16:18], 'big')
            if frame[23] == 6:
                self.tcp(me, frame[26:30], frame[34:end])
            if frame[23] == 17:
                sp, dp = struct.unpack('>HH', frame[34:38])
                if dp == 67 and self.gives:
                    self.dhcp(me, frame[42:end])
                if dp == 53 and self.router and self.names:
                    self.dns(me, frame[26:30], sp, frame[42:end])

    def dhcp(self, me, data):
        options = data[240:]
        request = options[options.index(b'\x35\x01') + 2]
        reply = b'\x35\x01' + (b'\x02' if request == 1 else b'\x05')
        reply += b'\x36\x04' + self.ip(1) + b'\x33\x04' + struct.pack('>I', self.lease)
        reply += b'\x01\x04\xff\xff\xff\x00'
        if self.way:
            reply += b'\x03\x04' + self.ip(1)
        reply += b'\x06\x04' + self.ip(1)
        if self.sign:
            reply += bytes([114, len(self.sign)]) + self.sign
        self.udp(b'\xff' * 6, self.ip(1), b'\xff' * 4, 67, 68,
                 b'\x02\x01\x06\0' + data[4:12] + bytes(4) + self.ip(77) + bytes(8)
                 + data[28:44] + bytes(192) + b'\x63\x82\x53\x63' + reply + b'\xff')

    def dns(self, me, who, port, data):
        self.asked.append(data[12:])
        code, answer = (3 if self.outside else 2), b''
        if self.lies:
            code = 0
            answer = b'\xc0\x0c\0\x01\0\x01\0\0\0\x3c\0\x04' + socket.inet_aton(self.lies)
        self.udp(me, self.ip(1), who, 53, port, data[:2] + bytes([0x81, 0x80 | code]) + data[4:6]
                 + struct.pack('>H', bool(answer)) + bytes(4) + data[12:] + answer)
