#!/usr/bin/env python3
"""D03/D10. Idle lock, unsaved work and two sets of preferences in QEMU.

Run python3 tests/desktop_profiles.py IMAGE on a clean build with accounts.py,
profile_media.py, QEMU, OVMF and Pillow. By default prepare() simulates the
installer handoff. Add --install to run the guest installer and independent
layout checks first. Only disposable images are used in either mode.
"""
import argparse
from pathlib import Path
import re
import shutil
import sys
import tempfile
import time

from accounts import OWNER, OTHER, WRONG, boot, demand, leave, login, reached
from desktop import SEA, black, check, matches, panel, same
from profile_media import prepare


def settings(v, label):
    v.key('meta_l-b')
    check(v, 'opened Desktop for ' + label, panel, keep=label)


def select_timer(v, x, pixel, label):
    v.click(x, 460)
    v.move(1100, 640)
    time.sleep(.8)
    return check(v, label, lambda p: panel(p) and p.getpixel((pixel, 460)) == (255, 255, 255))


def real_lock(v):
    v.open('Mockingbird')
    v.key('meta_l-up')
    empty = check(v, 'maximized note', lambda p: p.getpixel((30, 500)) == (255, 255, 255))
    line = (8, 70, 600, 250)
    v.type('unpublished cedar')
    time.sleep(1)
    start = time.monotonic()
    draft = check(v, 'unsaved line present', lambda p: not same(p, empty, line), keep='draft')
    reached(v, 'Desktop locked', seconds=120)
    elapsed = time.monotonic() - start
    print('Seconds from typing to lock', round(elapsed, 2), flush=True)
    demand(elapsed > 50, 'locked early')
    time.sleep(.8)
    check(v, 'lock concealed draft', lambda p: not same(p, draft, line) and not black(p), keep='locked')
    v.click(760, 508)
    v.move(1100, 640)
    time.sleep(.6)
    demand(v.log().count('Desktop unlocked') == 1, 'pointer dismissed the lock')
    check(v, 'pointer could not expose the note', lambda p: not same(p, draft, line))
    v.type(WRONG + '\n')
    time.sleep(2)
    demand(v.log().count('Desktop unlocked') == 1, 'wrong unlock accepted')
    check(v, 'incorrect password kept the draft hidden', lambda p: not same(p, draft, line))
    v.type(OWNER + '\n')
    reached(v, 'Desktop unlocked', 2)
    check(v, 'the same typed line survived unlock', lambda p: same(p, draft, line), keep='unlocked')

    # Exercise the real sign-out menu with this draft still open.
    for _ in range(2):
        v.key('meta_l')
        time.sleep(.9)
        v.click(360, 595)
        time.sleep(.8)
    time.sleep(4)
    bottom = (20, 680, 1260, 780)
    check(v, 'sign out asked about unsaved text', lambda p: not same(p, draft, bottom), keep='pending')
    v.key('esc')
    check(v, 'Keep editing restored the note', lambda p: same(p, draft, line) and same(p, draft, bottom))
    v.key('alt-f4')
    time.sleep(.6)
    v.key('ctrl-s')
    time.sleep(.8)
    v.type('cedar.txt\n')
    check(v, 'closed saved note', lambda p: p.getpixel((510, 390)) == SEA)
    time.sleep(3)
    demand(v.on(), 'cancelled sign-out restarted the guest after the note closed')
    print('PASS no delayed restart after Keep editing', flush=True)


def run(image):
    with boot(image, 'desktop-owner') as v:
        login(v, 0, f'Raven\n{OWNER}\n{OWNER}\n')
        check(v, 'first profile defaults to Day', lambda p: matches(p, 'day'), 45)
        settings(v, 'owner')
        v.key('5')
        check(v, 'first profile chose Sea', lambda p: matches(p, 'sea'))
        first = select_timer(v, 560, 530, 'first profile chose one minute')
        v.key('p')
        check(v, 'preview blanked the screen', black)
        v.key('3')
        time.sleep(.8)
        check(v, 'preview consumed wake and returned without locking',
              lambda p: panel(p) and matches(p, 'sea') and 'Desktop locked' not in v.log())
        v.key('alt-f4')
        time.sleep(.7)
        real_lock(v)
        leave(v)

    with boot(image, 'desktop-second') as v:
        reached(v, 'Account prompt 1')
        time.sleep(.4)
        v.key('f2')
        reached(v, 'Account prompt 5')
        v.type(OWNER + '\n')
        login(v, 4, f'Finch\n{OTHER}\n{OTHER}\n')
        check(v, 'second profile started with Day', lambda p: matches(p, 'day'), 45)
        settings(v, 'second')
        strip = (430, 445, 974, 481)
        check(v, 'one minute was not inherited', lambda p: not same(p, first, strip))
        v.key('3')
        check(v, 'second profile chose Night', lambda p: matches(p, 'night'), 45)
        second = select_timer(v, 467, 440, 'second profile disabled the timer')
        v.key('alt-f4')
        time.sleep(.7)
        leave(v)

    for slot, password, name, reference in [(0, OWNER, 'sea', first), (1, OTHER, 'night', second)]:
        with boot(image, 'desktop-return' + str(slot)) as v:
            reached(v, 'Account prompt 1')
            time.sleep(.4)
            if slot:
                v.key('down')
            login(v, 1, password + '\n')
            check(v, 'cold boot restored ' + name, lambda p: matches(p, name), 45)
            settings(v, 'return-' + name)
            check(v, 'cold boot restored the matching timer', lambda p: same(p, reference, strip))
            v.key('alt-f4')
            time.sleep(.7)
            leave(v)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path)
    parser.add_argument('--install', action='store_true', help='start at the CD installer')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / 'desktop-private.img'
        if args.install:
            # Reuse the installer team's wrong-drive, cancel and layout checks.
            sys.path.insert(0, str(Path(__file__).resolve().parent / 'installer'))
            from boot import install
            demand(args.image.is_file() and args.image.stat().st_size <= 257 << 20,
                   'expected a regular model-free image')
            demand(not re.search(r'[,\s]', tmp), 'use a simple temporary directory')
            source = Path(shutil.copyfile(args.image, Path(tmp) / 'source.iso'))
            install(source, Path(tmp) / 'other.img', target, 'desktop-install')
            run(target)
        else:
            run(prepare(args.image, target))
