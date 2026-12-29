#!/usr/bin/env python3
"""Choose a bad PNG, recover with a real picture, and check it after a restart.

Run python3 tests/desktop_photo.py IMAGE on a fresh desktop image. Requires
QEMU, OVMF and Pillow. Only a temporary copy is writable. OUT holds the VM
log and pictures, including the error message for a person to review.
"""
from pathlib import Path
import re
import shutil
import sys
import tempfile
import time

from PIL import Image, ImageChops, ImageOps, ImageStat
from vm import OUT, VM, disk

ROOT = Path(__file__).resolve().parents[1]
SIZE = (1280, 800)
# Leave the clock, status bar and transient notices out of the wallpaper check.
DESKTOP = (0, 128, 1280, 800)


def reference():
    # A different source from either built-in wallpaper. The guest copies
    # the bundled Macaw image into Pictures with the ordinary Terminal.
    with Image.open(ROOT / 'macaw/rodrick.png') as image:
        rgba = image.convert('RGBA')
    black = Image.new('RGB', rgba.size)
    black.paste(rgba, mask=rgba.getchannel('A'))
    return ImageOps.fit(black, SIZE, method=Image.Resampling.NEAREST)


def shot(vm, name=None):
    image = vm.picture().convert('RGB')
    if name:
        image.save(Path(OUT) / f'photo-{name}.png')
    if image.size != SIZE:
        raise AssertionError(f'Expected {SIZE}, saw {image.size}')
    return image


def changed(a, b):
    # Count pixels that clearly changed, ignoring small variations at edges.
    delta = ImageChops.difference(a, b).crop(DESKTOP).convert('L')
    return sum(delta.histogram()[8:])


def expect_wallpaper(vm, name, want):
    until = time.monotonic() + 45
    while time.monotonic() < until:
        image = shot(vm)
        delta = ImageChops.difference(image, want).crop(DESKTOP)
        error = max(ImageStat.Stat(delta).mean)
        if error < 2.5:
            image.save(Path(OUT) / f'photo-{name}.png')
            print(f'{name} matched. Largest mean channel error {error:.2f}', flush=True)
            return image
        time.sleep(.5)
    shot(vm, name + '-failed')
    raise AssertionError(f'{name} did not match. Largest mean channel error {error:.2f}')


def choose(vm, key, label):
    desk = shot(vm)
    vm.key('meta_l-b')
    time.sleep(2)
    panel = shot(vm, label + '-settings')
    if changed(desk, panel) < 5000:
        raise AssertionError('Super+B did not open desktop settings')
    vm.key('f')
    time.sleep(2)
    picker = shot(vm, label + '-picker')
    if changed(panel, picker) < 5000:
        raise AssertionError(f'{label} file chooser did not open')
    vm.key(key)
    time.sleep(.8)
    selected = shot(vm, label + '-selected')
    if changed(picker, selected) < 5000:
        raise AssertionError(f'{label} file did not become selected')
    vm.key('ret')
    time.sleep(2)
    result = shot(vm, label + '-result')
    if changed(selected, result) < 5000:
        raise AssertionError(f'{label} file chooser did not close')
    if label == 'bad' and changed(panel, result) < 150:
        raise AssertionError('No visible feedback for the invalid picture')
    time.sleep(4)
    vm.key('alt-f4')
    time.sleep(1)


def run(image, restart):
    name = 'photo-restart' if restart else 'photo'
    vm = VM(disk(image, keep=True), more='-nic none', name=name)
    try:
        if not vm.until('ready after', 120):
            raise AssertionError('No desktop\n' + vm.log()[-500:])
        if restart:
            expect_wallpaper(vm, 'restart', reference())
        else:
            time.sleep(6)
            vm.open('terminal')
            time.sleep(1.5)
            for line in ['write /pictures/bad.png broken',
                         'cp /system/macaw/rodrick.png /pictures/good.png',
                         'ls /pictures']:
                vm.type(line + '\n')
                time.sleep(1.5)
            shot(vm, 'files')
            vm.key('alt-f4')
            with Image.open(ROOT / 'assets/wallpaper/day-1280.jpg') as day:
                before = expect_wallpaper(vm, 'default', day.convert('RGB'))
            choose(vm, 'b', 'bad')
            expect_wallpaper(vm, 'rejected', before)
            choose(vm, 'g', 'good')
            expect_wallpaper(vm, 'applied', reference())
            vm.open('terminal')
            time.sleep(1)
            vm.type('off\n')
            vm.p.wait(timeout=40)
            if vm.p.returncode:
                raise AssertionError('The guest did not shut down normally')
    finally:
        vm.end()
    stopped = re.findall(r'\w+ stopped: (?!0\b|43\b)\d+[^\r\n]*', vm.log())
    if stopped:
        raise AssertionError(stopped)


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit('usage: desktop_photo.py IMAGE')
    with tempfile.TemporaryDirectory() as folder:
        image = shutil.copyfile(sys.argv[1], str(Path(folder) / 'desktop.img'))
        run(image, False)
        run(image, True)
