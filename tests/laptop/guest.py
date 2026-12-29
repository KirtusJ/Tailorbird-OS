#!/usr/bin/env python3
"""Offline QEMU laptop controls. Run python3 tests/laptop/guest.py made.iso.

Requires the same QEMU, OVMF and Pillow as tests/guide/guest.py. Uses a
disposable overlay and private firmware variables. No keyboard or mouse on
the host is used. A screenshot comparison checks for visible, reversible
changes in the Guide. Inspect the images for fonts and exact content.
"""
import argparse
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory, mkdtemp
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'guide'))
from guest import Desktop, delta


def require(ok, why):
    if not ok:
        raise AssertionError(why)


def check(v, out, size):
    require(v.p.stdout.readline(), 'Emulator could not start')
    v.qmp('qmp_capabilities')
    require(v.until('ready after', 150), 'Desktop did not start')
    time.sleep(2)
    v.open('guide')
    w, h = size
    x, y = w // 2, h // 2
    body = (x - 170, y - 220, x + 290, y + 210)
    centre = (x - 12, y - 12, x + 86, y + 44)

    def photo(name, *keys):
        for k in keys:
            v.key(k)
            time.sleep(.09)
        time.sleep(.5)
        im = v.picture().convert('RGB')
        im.save(out / (name + '.png'))
        require(im.size == size, f'{name} expected {size}, got {im.size}')
        return im

    def near(a, b, area, tolerance=0):
        return delta(a, b, area) <= tolerance

    first = photo('guide')
    fine = photo('fine', 'ctrl-alt-shift-right')
    require(10 < delta(first, fine, centre) < 250, 'Precision key did not move the pointer')
    moved = photo('step', 'ctrl-alt-right')
    require(delta(moved, fine, centre) > 100, 'No visible arrow movement')
    back = photo('back', 'ctrl-alt-left', 'ctrl-alt-shift-left')
    require(near(first, back, body), 'Inexact reverse move or leaked shortcut')
    down = photo('down', 'ctrl-alt-pgdn')
    require(delta(first, down, body) > 4000, 'No visible keyboard scroll')
    up = photo('up', 'ctrl-alt-pgup')
    require(near(first, up, body), 'Scroll not reversible')
    print('PASS precision, move, keyboard wheel and reverse', flush=True)

    # Name of the second topic in the initial Guide sidebar. The default
    # placement is just left and above centre on an uncluttered desktop.
    target = photo('target', *(['ctrl-alt-left'] * 14 + ['ctrl-alt-up'] * 5))
    selected = photo('activated', 'ctrl-alt-spc')
    require(delta(target, selected, body) > 4000, 'No topic change on pointer click')
    restored = photo('restored', 'left')
    require(near(target, restored, body), 'Topic selection was not reversed by Left')
    v.do('mouse_move 48 0')
    mouse = photo('mouse')
    patch = (x - 352, y - 132, x - 250, y - 70)
    require(delta(mouse, restored, patch) > 100, 'No PS/2 motion after keyboard use')
    v.do('mouse_button 1')
    time.sleep(.2)
    v.do('mouse_button 0')
    clicked = photo('clicked')
    require(near(selected, clicked, body), 'PS/2 click did not select the same topic')
    require('stopped:' not in v.log() and 'PS/2' not in v.log(), 'Unexpected service or device state')
    print('PASS keyboard and PS/2 opened the same topic, no service stopped', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path)
    parser.add_argument('--size', choices=['1280x800', '1360x768', '1024x768'], default='1360x768')
    args = parser.parse_args()
    out = Path(os.getenv('OUT') or mkdtemp(prefix='laptop-'))
    out.mkdir(parents=True, exist_ok=True)
    size = tuple(map(int, args.size.split('x')))
    print('Screenshots and serial log in', out, flush=True)
    with TemporaryDirectory() as d:
        vm = Desktop(Path(d), args.image.resolve(), size)
        try:
            check(vm, out, size)
        finally:
            vm.end()
            if Path(vm.serial).exists():
                (out / 'laptop.log').write_text(vm.log(), encoding='utf8')
