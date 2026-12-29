#!/usr/bin/env python3
"""Choose a bad PNG, recover with a real picture, and check it after a restart.

Run python3 tests/desktop_photo.py IMAGE on a fresh desktop image. Add
--missing to replace and reselect the same path, then delete the file,
restart and recover. Requires QEMU, OVMF and Pillow. Only a temporary copy
is writable. OUT holds the logs and screenshots for review.
"""
import argparse
from contextlib import contextmanager
from pathlib import Path
import re
import shutil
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


def changed(a, b, region=DESKTOP):
    # Count pixels that clearly changed, ignoring small variations at edges.
    delta = ImageChops.difference(a, b).crop(region).convert('L')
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


def settings(vm, label):
    desk = shot(vm)
    vm.key('meta_l-b')
    time.sleep(2)
    panel = shot(vm, label + '-settings')
    if changed(desk, panel) < 5000:
        raise AssertionError('Super+B did not open desktop settings')
    return panel


def choose(vm, key, label):
    panel = settings(vm, label)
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
    return panel


@contextmanager
def boot(image, name):
    vm = VM(disk(image, keep=True), more='-nic none', name=name)
    try:
        if not vm.until('ready after', 120):
            raise AssertionError('No desktop\n' + vm.log()[-500:])
        yield vm
    finally:
        vm.end()
    # The desk cancels a running background reader when another takes over.
    stopped = [(app, code) for app, code in re.findall(r'(\w+) stopped: (\d+)', vm.log())
               if code != '0' and (app, code) != ('backdrop', '43')]
    if stopped:
        raise AssertionError(stopped)


def terminal(vm, name, *commands, shutdown=False):
    vm.open('terminal')
    time.sleep(1.5)
    if commands:
        for line in (*commands, 'ls /pictures'):
            vm.type(line + '\n')
            time.sleep(1.5)
        shot(vm, name)
    if shutdown:
        vm.type('off\n')
        vm.p.wait(timeout=40)
        if vm.p.returncode:
            raise AssertionError('The guest did not shut down normally')
    else:
        vm.key('alt-f4')
        time.sleep(1)


def missing_file(vm, previous, day):
    time.sleep(6)
    fallback = shot(vm, 'missing')
    # Look for a gradient across the screen, away from the pointer and bar.
    for y in range(150, 800, 70):
        row = fallback.crop((0, y, 1280, y + 1))
        if any(hi - lo > 1 for lo, hi in row.getextrema()):
            raise AssertionError('Expected a horizontal band of the fallback gradient')
    if fallback.getpixel((80, 150))[1] - fallback.getpixel((80, 750))[1] < 60:
        raise AssertionError('Expected a visible gradient after removing the picture')
    current = settings(vm, 'missing')
    # At 1280x800 the picture status is directly below the swatches. Check
    # that the heading stayed put and the status changed. Review the actual
    # wording in photo-missing-settings.png.
    if changed(previous, current, (420, 135, 740, 206)) > 100:
        raise AssertionError('Cannot compare status lines after a change in layout')
    if changed(previous, current, (430, 310, 980, 343)) < 150:
        raise AssertionError('Settings still shows the same status for a missing picture')
    vm.key('1')
    time.sleep(2)
    vm.key('alt-f4')
    expect_wallpaper(vm, 'recovered', day)


def run(image, missing):
    with Image.open(ROOT / 'assets/wallpaper/day-1280.jpg') as source:
        day = source.convert('RGB')
    with boot(image, 'photo') as vm:
        time.sleep(6)
        terminal(vm, 'files', 'write /pictures/bad.png broken',
                 'cp /system/macaw/rodrick.png /pictures/good.png')
        before = expect_wallpaper(vm, 'default', day)
        choose(vm, 'b', 'bad')
        expect_wallpaper(vm, 'rejected', before)
        choose(vm, 'g', 'good')
        expect_wallpaper(vm, 'applied', reference())
        terminal(vm, None, shutdown=True)
    with boot(image, 'photo-restart') as vm:
        expect_wallpaper(vm, 'restart', reference())
        if not missing:
            return
        terminal(vm, 'replace', 'cp /system/wallpaper/night-1280.jpg /pictures/good.png')
        previous = choose(vm, 'g', 'replacement')
        with Image.open(ROOT / 'assets/wallpaper/night-1280.jpg') as night:
            expect_wallpaper(vm, 'replacement', night.convert('RGB'))
        terminal(vm, 'removed', 'rm /pictures/good.png', shutdown=True)
    with boot(image, 'photo-missing') as vm:
        missing_file(vm, previous, day)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image')
    parser.add_argument('--missing', action='store_true', help='also replace and remove the picture')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        image = shutil.copyfile(args.image, str(Path(folder) / 'desktop.img'))
        run(image, args.missing)
