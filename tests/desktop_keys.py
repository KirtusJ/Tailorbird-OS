#!/usr/bin/env python3
"""Keyboard-only desktop and USB wake checks at different display sizes.

Use a fresh live image. Nothing is written back to the input image. Screenshots
are left in OUT to check clipping and contrast separately from this input test.
"""
import argparse
from pathlib import Path
import re
import time

from PIL import ImageChops

from vm import OUT, VM, disk


def exercise(image, width, height, usb):
    name = f'keys-{width}x{height}' + ('-usb' if usb else '')
    options = f'-nic none -device VGA,edid=on,xres={width},yres={height},vgamem_mb=64'
    if usb:
        options += ' -device qemu-xhci,id=deskbus -device usb-kbd,id=deskkbd,bus=deskbus.0'
    v = VM(disk(image), more=options, vga='none', name=name)

    def take():
        photo = v.picture().convert('RGB')
        if photo.size != (width, height):
            raise AssertionError(f'Wanted {width} x {height}, got {photo.size}')
        return photo

    def wait_for(label, test, seconds=20):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            pic = take()
            if test(pic):
                pic.save(Path(OUT) / (name + '-' + label + '.png'))
                print('PASS', name, label, flush=True)
                return pic
            time.sleep(.25)
        pic.save(Path(OUT) / (name + '-failed-' + label + '.png'))
        raise AssertionError(label + ' on ' + name + '\n' + v.log()[-600:])

    def press(key, delay=.4):
        v.key(key)
        time.sleep(delay)

    def delta(now, before):
        # Exclude the clock, bar, desktop and transient notifications.
        a = (width * 3 // 10, height // 4, width * 7 // 10, height * 3 // 4)
        diff = ImageChops.difference(now.crop(a), before.crop(a)).convert('L')
        return sum(diff.histogram()[15:])

    sea = (24, 69, 88)
    try:
        if not v.until('ready after', 120):
            raise AssertionError(v.log()[-600:])
        time.sleep(6)
        if usb and not re.search(r'usb: .*keyboard', v.log(), re.I):
            raise AssertionError('USB keyboard not detected\n' + v.log()[-600:])
        press('meta_l-b', 2.5)
        press('tab')
        press('left')
        a = wait_for('arrow-selected-sea', lambda p: p.getpixel((10, height - 20)) == sea)
        press('tab')
        press('ret', 1)
        b = wait_for('picker', lambda p: delta(p, a) > 10000)
        press('esc', .7)
        wait_for('cancel', lambda p: delta(p, b) > 10000)
        press('tab')
        press('right')
        press('tab')
        preview = take()
        preview.save(Path(OUT) / (name + '-preview-focus.png'))
        press('ret')
        wait_for('blank', lambda p: not p.getbbox())
        if usb:
            # Remove the device after key-down, before a release report.
            v.do('sendkey 3 8000')
            wait_for('wake', lambda p: p.getbbox() and p.getpixel((10, height - 20)) == sea)
            v.do('device_del deskkbd')
            if not v.until(r'usb: .* is gone', 20):
                raise AssertionError('USB disconnect was not processed')
            time.sleep(1)
            press('p')
            wait_for('new-input-after-disconnect', lambda p: not p.getbbox())
        press('esc', .8)
        wait_for('wake-preserves-panel', lambda p: p.getbbox() and delta(p, preview) < 100)
        press('esc')
        appearance = wait_for('back-to-appearance', lambda p: p.getbbox() and delta(p, preview) > 10000)
        press('ctrl-shift-tab', 1)
        wait_for('page-shortcut', lambda p: p.getbbox() and delta(p, appearance) > 10000)
        press('alt-f4')
        wait_for('close', lambda p: p.getpixel((width // 2 - 90, height // 2 - 90)) == sea)
        unexpected = re.findall(r'\w+ stopped: (?!0\b|43\b)\d+[^\r\n]*', v.log())
        if unexpected:
            raise AssertionError(unexpected)
    finally:
        v.end()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image')
    parser.add_argument('sizes', nargs='*', default=['1024x768', '2560x1440'])
    parser.add_argument('--usb', action='store_true')
    args = parser.parse_args()
    for size in args.sizes:
        w, h = map(int, size.split('x'))
        exercise(args.image, w, h, args.usb)
