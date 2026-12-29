#!/usr/bin/env python3
"""Compare the same Guide window at two QEMU standard VGA widths.

python3 tests/laptop/display.py made.iso
Use QEMU TCG, OVMF and Pillow as in tests/guide/guest.py. The startup
resolution comes from the virtual display. The guest sees no host disks.
"""
import argparse
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory, mkdtemp
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'guide'))
from guest import Desktop, delta, ACCEL


def observe(image, requested, out):
    with TemporaryDirectory() as tmp:
        desktop = Desktop(Path(tmp), image, (requested, 768))
        try:
            if not desktop.p.stdout.readline():
                raise RuntimeError('Emulator did not start')
            desktop.qmp('qmp_capabilities')
            if not desktop.until('ready after', 150):
                raise AssertionError('Desktop did not start')
            time.sleep(2)
            desktop.open('guide')
            time.sleep(1)
            screenshot = desktop.picture().convert('RGB')
            screenshot.save(out / f'VGA-{requested}.png')
            if screenshot.size != (1360, 768):
                raise AssertionError(f'{requested} requested, got {screenshot.size} on this adapter')
            # No clock, startup notification, shadows or wallpaper in this box.
            page = (272, 130, 1042, 640)
            desktop.key('right')
            time.sleep(1)
            other = desktop.picture().convert('RGB')
            if delta(screenshot, other, page) < 5000 or 'stopped:' in desktop.log():
                raise AssertionError('Guide was not responsive')
            print(f'VGA {requested} requested, 1360 displayed, Guide responsive', flush=True)
            return screenshot.crop(page)
        finally:
            desktop.end()
            if Path(desktop.serial).exists():
                (out / f'VGA-{requested}.log').write_text(desktop.log(), encoding='utf8')


def compare(reference, candidate):
    if reference.tobytes() != candidate.tobytes():
        raise AssertionError('The two Guide interiors differ. Inspect the screen and pixel stride.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path)
    args = parser.parse_args()
    if ACCEL.split(',')[0] != 'tcg':
        parser.error('This check requires QEMU TCG')
    out = Path(os.getenv('OUT') or mkdtemp(prefix='laptop-vga-'))
    out.mkdir(parents=True, exist_ok=True)
    print('Screenshots and serial logs in', out, flush=True)
    reference = observe(args.image.resolve(), 1360, out)
    candidate = observe(args.image.resolve(), 1366, out)
    compare(reference, candidate)
    print('PASS identical 770 x 510 Guide interiors')
