#!/usr/bin/env python3
"""Another card in the same reader, and the first order after that is not a write but "make all safe". Nothing meant for the first card may reach the
second. card_swap.py IMAGE, with IMAGE from: image_with.sh HUMBOLDT KERNEL.canary tests/programs/card_swap.txt IMAGE"""
import re, struct, sys, time
from vm import VM, OUT, disk
A, B = OUT + 'card.a', OUT + 'card.b'; bad = []
for f, x in ((A, 0), (B, 1000000)):
    with open(f, 'wb') as o:
        for i in range(32768): o.write(struct.pack('<Q', x + i) * 64)
at = lambda f: struct.unpack('<Q', open(f, 'rb').read()[400 * 512:400 * 512 + 8])[0]
v = VM(disk(sys.argv[1]) + f' -drive format=raw,file={A},if=none,id=d1,cache=writethrough -device qemu-xhci,id=x1 -device usb-storage,bus=x1.0,drive=d1,removable=on', name='card')
if not v.until('CARD: change please', 100): sys.exit('it did not come so far')
print(v.do(f'change d1 {B} raw').split('\n')[1:-1]); v.until('CARD: end', 60); log = v.log().replace('\r', ''); v.end(); print('\n'.join(re.findall(r'^CARD: .*', log, re.M)))
if at(A) != 777: bad.append('what was meant for the first card is not on it')
if at(B) != 1000400: bad.append(f'the second card has {at(B)} where it had 1000400')
if 'CARD: written after that 0' not in log: bad.append('a write was "done" on a card that is no longer there')
if 'CARD: and there is 1000401' not in log: bad.append('the second card cannot be read')
for b in bad: print('WRONG:', b)
print(f'{len(bad)} wrong'); sys.exit(bool(bad))
