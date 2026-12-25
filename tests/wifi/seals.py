"""The keys and seals of Wi-Fi once more, with OpenSSL and from the text of the standard: for the judges, and never from the library they judge"""
import hmac, struct
from cryptography.hazmat.primitives import cmac
from cryptography.hazmat.primitives.ciphers import algorithms
from cryptography.hazmat.primitives.ciphers.aead import AESCCM
def prf(k, w, a, n): return b''.join(hmac.digest(k, w + b'\0' + a + bytes([i]), 'sha1') for i in range((n + 19) // 20))[:n]
def kdf(k, w, a, n): return b''.join(hmac.digest(k, struct.pack('<H', i + 1) + w + a + struct.pack('<H', n * 8), 'sha256') for i in range((n + 31) // 32))[:n]
def mac(k, d): c = cmac.CMAC(algorithms.AES(k)); c.update(d); return c.finalize()
# ---- CCMP, written here from 12.5.3 of the standard and not from the library
def beside(p):
    v = struct.unpack('<H', p[:2])[0]; data = v >> 2 & 3 == 2; w = v & ~0x3800 | 0x4000; four = v & 0x300 == 0x300; qos = data and v & 0x80
    if data: w &= ~0x70
    if qos: w &= ~0x8000
    a = struct.pack('<H', w) + p[4:22] + struct.pack('<H', struct.unpack('<H', p[22:24])[0] & 15); at = 24
    if four: a += p[24:30]; at = 30
    if qos: a += bytes([p[at] & 15, 0])
    return a, (bytes([p[at] & 15]) if qos else b'\x10' if v >> 2 & 3 == 0 else b'\0') + p[10:16]
def seal(k, p, h, pn, which):
    p = p[:1] + bytes([p[1] | 0x40]) + p[2:]; a, no = beside(p); e = pn.to_bytes(6, 'little')
    return p[:h] + e[:2] + bytes([0, 0x20 | which << 6]) + e[2:] + AESCCM(k, 8).encrypt(no + pn.to_bytes(6, 'big'), p[h:], a)
def opened(k, c, h):
    'None if the seal is broken. The number of the packet, and what was in it'
    a, no = beside(c); pn = bytes([c[h], c[h + 1]]) + c[h + 4:h + 8]
    try: return int.from_bytes(pn, 'little'), AESCCM(k, 8).decrypt(no + pn[::-1], c[h + 8:], a)
    except Exception: return None
def bip(k, p, n, which=4):
    'frame p with the seal for what manages and goes to everybody'
    m = b'\x4c\x10' + bytes([which, 0]) + n.to_bytes(6, 'little'); q = struct.pack('<H', struct.unpack('<H', p[:2])[0] & ~0x3800) + p[4:22] + p[24:] + m + bytes(8); return p + m + mac(k, q)[:8]
