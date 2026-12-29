#!/usr/bin/env python3
"""Exercise a fresh live desktop from the outside, including a real idle deadline.

python3 tests/desktop.py IMAGE [--quick]   (QEMU, OVMF, Pillow, 1280 x 800)
All changes go to a temporary disk. --quick omits the two minute-scale waits.
This checks visible pixels. A black frame is neither a login test nor power data.
"""
import argparse
from pathlib import Path
import re
import shutil
import tempfile
import time

from PIL import Image, ImageChops, ImageStat
from vm import OUT, VM, disk

ROOT = Path(__file__).resolve().parents[1]
SEA = (24, 69, 88)
SIDE = (30, 180, 166, 720)
PANEL = (427, 194, 988, 390)


def picture(v):
    image = v.picture().convert('RGB')
    if image.size != (1280, 800):
        raise AssertionError(f'Expected 1280 x 800, saw {image.size}')
    return image


def check(v, description, test, timeout=18, keep=None):
    end = time.monotonic() + timeout
    while True:
        image = picture(v)
        if test(image):
            print('PASS', description, flush=True)
            if keep:
                image.save(Path(OUT) / f'desktop-{keep}.png')
            return image
        if time.monotonic() >= end:
            image.save(Path(OUT) / 'desktop-failure.png')
            raise AssertionError(description + '\n' + v.log()[-600:])
        time.sleep(.25)


def same(a, b, region):
    return not ImageChops.difference(a.crop(region), b.crop(region)).getbbox()


def matches(image, name):
    if name == 'sea':
        expected = Image.new('RGB', image.size, SEA)
    else:
        with Image.open(ROOT / 'assets/wallpaper' / f'{name}-1280.jpg') as ref:
            expected = ref.convert('RGB')
    difference = ImageChops.difference(image.crop(SIDE), expected.crop(SIDE))
    return max(ImageStat.Stat(difference).mean) < 2.5


def black(image):
    return image.getbbox() is None


def panel(image):
    return image.getpixel((430, 340)) == (250, 247, 240)


def exercise(v, quick):
    check(v, 'default habitat', lambda p: matches(p, 'day'), 45)
    v.key('meta_l-b')
    check(v, 'Super+B opens Settings', panel, keep='auto')
    v.click(935, 260)
    check(v, 'mouse selection repaints outside Settings',
          lambda p: panel(p) and matches(p, 'sea'))
    # Wake exactly on the close button. Sending an unmatched button-up can
    # close a window even when the button-down was consumed.
    v.move(996, 94)
    time.sleep(.6)
    sea = picture(v)
    v.key('p')
    check(v, 'preview covers everything, pointer included', black)
    time.sleep(5.5)
    check(v, 'still blank after Settings redraw', black, 0)
    v.click()
    time.sleep(.8)
    check(v, 'wake click on X did not close Settings',
          lambda p: same(p, sea, PANEL) and matches(p, 'sea'))
    v.key('p')
    check(v, 'preview again', black)
    v.key('3')
    time.sleep(1)
    check(v, 'wake key did not select another background',
          lambda p: same(p, sea, PANEL) and matches(p, 'sea'))
    v.key('3')
    check(v, 'the next key selected Night', lambda p: matches(p, 'night'), 45)
    v.key('meta_l-l')
    check(v, 'changed theme while wallpaper stayed fixed',
          lambda p: not panel(p) and matches(p, 'night'), keep='night')
    v.key('2')
    check(v, 'day picture in dark theme', lambda p: matches(p, 'day'), 45)
    v.key('1')
    check(v, 'Auto follows dark theme', lambda p: matches(p, 'night'), 45)
    v.key('meta_l-l')
    check(v, 'Auto follows light theme', lambda p: panel(p) and matches(p, 'day'), 45)
    v.key('4')
    check(v, 'Mist is a vertical gradient',
          lambda p: p.getpixel((45, 150)) == p.getpixel((1120, 150))
          and p.getpixel((45, 150)) != p.getpixel((45, 700)))
    v.key('5')
    check(v, 'Sea restored', lambda p: matches(p, 'sea'))
    v.click(560, 460)
    v.move(1100, 640)
    time.sleep(1)
    one = check(v, 'one minute selected', lambda p: p.getpixel((530, 460)) == (255, 255, 255))
    v.key('alt-f4')
    check(v, 'uncovered area fully repainted', lambda p: p.getpixel((610, 310)) == SEA)
    if not quick:
        v.open('calculator')
        v.key('2')
        time.sleep(1)
        region = (390, 140, 880, 660)
        before = picture(v)
        assert before.getpixel((640, 380)) != SEA, 'calculator missing'
        time.sleep(25)
        v.move(1098, 640)
        started = time.monotonic()
        time.sleep(39)
        check(v, 'real pointer movement postponed blanking', lambda p: same(p, before, region), 0)
        check(v, 'one minute idle blanked the live desktop', black, 60)
        print('Seconds since last input', round(time.monotonic() - started, 2), flush=True)
        v.key('3')
        time.sleep(1)
        check(v, 'calculator contents survived wake without the wake key',
              lambda p: same(p, before, region))
        v.key('3')
        check(v, 'calculator accepted the next digit', lambda p: not same(p, before, region))
        v.key('alt-f4')
    v.open('terminal')
    v.type('off\n')
    if v.p.wait(timeout=40) != 0:
        raise AssertionError('Guest failed to shut down')
    return one


def restart(v, quick, one):
    check(v, 'Sea survived a fresh boot', lambda p: matches(p, 'sea'), 45)
    v.key('meta_l-b')
    check(v, 'timer selection survived a fresh boot',
          lambda p: panel(p) and same(p, one, (430, 445, 974, 481)))
    v.click(467, 460)
    v.move(1100, 640)
    check(v, 'disabled timer selected', lambda p: p.getpixel((440, 460)) == (255, 255, 255))
    if not quick:
        time.sleep(68)
        check(v, 'off stayed visible past the old deadline', panel, 0)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path)
    parser.add_argument('--quick', action='store_true')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        image = shutil.copyfile(args.image, Path(folder) / 'desktop.img')
        for boot in ('first', 'restart'):
            v = VM(disk(image, keep=True), more='-nic none', name='desktop-' + boot)
            try:
                if not v.until('ready after', 120):
                    raise AssertionError(v.log()[-800:])
                if boot == 'first':
                    one = exercise(v, args.quick)
                else:
                    restart(v, args.quick, one)
                stopped = re.findall(r'\w+ stopped: (?!0\b|43\b)\d+[^\r\n]*', v.log())
                if stopped:
                    raise AssertionError(stopped)
            finally:
                v.end()
