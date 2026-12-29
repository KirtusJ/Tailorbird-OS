#!/usr/bin/env python3
"""Offline Taylor help and keyboard wake at 1024 x 768.

Run python3 tests/laptop/wake.py made.iso as for display.py. Inspect
reply.png for the complete answer. This script checks visible changes,
not the words. tests/firstday.py separately checks the command handler.
"""
import argparse
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory, mkdtemp
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'guide'))
from guest import Desktop, delta

SIZE = (1024, 768)


def exercise(v, out):
    def shot(name):
        time.sleep(.9)
        image = v.picture().convert('RGB')
        if image.size != SIZE:
            raise AssertionError(image.size)
        image.save(out / (name + '.png'))
        return image

    if not v.p.stdout.readline():
        raise RuntimeError('Emulator did not start')
    v.qmp('qmp_capabilities')
    if not v.until('ready after', 150):
        raise AssertionError('Desktop did not start')
    time.sleep(2)
    v.open('tailorbird')
    before = shot('taylor')
    v.type('system laptop')
    time.sleep(.6)
    v.key('ret')
    time.sleep(1)
    result = shot('reply')
    if delta(before, result, (70, 80, 950, 700)) < 3000:
        raise AssertionError('No visible response to system laptop')
    v.key('alt-f4')
    time.sleep(1)
    v.key('meta_l-b')
    time.sleep(1.6)
    panel = shot('settings')
    v.key('p')
    if shot('blank').getbbox() is not None:
        raise AssertionError('Screen did not blank')
    time.sleep(6)
    if shot('blank-again').getbbox() is not None:
        raise AssertionError('Redraw woke screen')
    v.key('3')
    time.sleep(1.4)
    wake = shot('wake')
    # Only compare the Settings panel. Time and notifications can change.
    restored = delta(panel, wake, (165, 142, 835, 628))
    if restored >= 500:
        raise AssertionError(f'Wake changed Settings by {restored} pixels')
    v.key('3')
    time.sleep(2)
    night = shot('night')
    changed = delta(wake, night, (3, 35, 105, 750))
    if changed <= 5000:
        raise AssertionError(f'Next key changed wallpaper by only {changed} pixels')
    if 'stopped:' in v.log():
        raise AssertionError('Unexpected service stop')
    print(f'PASS wake changed {restored} panel pixels, next key changed {changed} wallpaper pixels')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path)
    args = parser.parse_args()
    out = Path(os.getenv('OUT') or mkdtemp(prefix='laptop-wake-'))
    out.mkdir(parents=True, exist_ok=True)
    print('Screenshots and serial log in', out, flush=True)
    with TemporaryDirectory() as tmp:
        vm = Desktop(Path(tmp), args.image.resolve(), SIZE)
        try:
            exercise(vm, out)
        finally:
            vm.end()
            if Path(vm.serial).exists():
                (out / 'wake.log').write_text(vm.log(), encoding='utf8')
