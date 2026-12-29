#!/usr/bin/env python3
"""Keyboard path to the bottom row of the menu on live media and a protected desktop.

python3 tests/desktop_menu.py IMAGE
Requires QEMU, Pillow, OVMF and the account tests. Synthetic account setup uses
the installer handoff fixture on a temporary copy. No guest pointer input.
"""
from pathlib import Path
import sys
import tempfile
import time

from accounts import OWNER, boot, demand, login, reached
from desktop import check, matches, picture, same
from profile_media import prepare
from vm import disk, VM

LOCK = (245, 579, 309, 611)
SIGN_OUT = (315, 579, 405, 611)
RESTART = (413, 579, 507, 611)
OFF = (517, 579, 619, 611)


def menu(v):
    before = picture(v)
    v.key('meta_l')
    return check(v, 'menu visible', lambda p: not same(p, before, (75, 90, 250, 180)))


def focus(v, key, title, initial, box):
    v.key(key)
    return check(v, title, lambda p: not same(p, initial, box), keep=title)


def live(v):
    reached(v, 'ready after')
    check(v, 'live screen ready', lambda p: matches(p, 'day'), 45)
    base = menu(v)
    focus(v, 'f6', 'live-restart', base, RESTART)
    focus(v, 'tab', 'live-shutdown', base, OFF)
    focus(v, 'shift-tab', 'live-reverse', base, RESTART)
    v.key('esc')
    check(v, 'Escape closed the menu', lambda p: matches(p, 'day'))
    menu(v)
    focus(v, 'shift-tab', 'live-wrap', base, OFF)
    v.key('f6')
    check(v, 'F6 returned to search', lambda p: same(p, base, OFF))
    v.type('Mockingbird')
    v.key('ret')
    check(v, 'ordinary search still opens an editor',
          lambda p: p.getpixel((640, 400)) == (255, 255, 255) or
                    p.getpixel((599, 404)) == (255, 255, 255))
    v.key('alt-f4')
    time.sleep(.6)
    base = menu(v)
    focus(v, 'shift-tab', 'live-power', base, OFF)
    v.key('ret')
    demand(v.p.wait(timeout=30) == 0, 'shutdown did not finish')
    demand('Desktop locked' not in v.log(), 'live media requested a lock')
    print('PASS live keyboard shutdown', flush=True)


def private(image):
    with boot(image, 'menu-owner') as v:
        login(v, 0, f'Raven\n{OWNER}\n{OWNER}\n')
        check(v, 'protected desktop ready', lambda p: matches(p, 'day'), 45)
        base = menu(v)
        focus(v, 'f6', 'lock', base, LOCK)
        focus(v, 'right', 'sign-out', base, SIGN_OUT)
        focus(v, 'right', 'restart', base, RESTART)
        focus(v, 'right', 'shutdown', base, OFF)
        focus(v, 'left', 'back-to-restart', base, RESTART)
        focus(v, 'shift-tab', 'back-to-sign-out', base, SIGN_OUT)
        focus(v, 'shift-tab', 'back-to-lock', base, LOCK)
        v.key('ret')
        reached(v, 'Desktop locked', seconds=12)
        time.sleep(.5)
        v.type(OWNER + '\n')
        reached(v, 'Desktop unlocked', 2)
        check(v, 'manual keyboard lock resumed', lambda p: matches(p, 'day'))
        for step in (1, 2):
            base = menu(v)
            focus(v, 'f6', f'focus-lock-{step}', base, LOCK)
            focus(v, 'tab', f'focus-sign-out-{step}', base, SIGN_OUT)
            v.key('ret')
            if step == 1:
                time.sleep(.8)
                demand(v.on(), 'signed out without confirmation')
                check(v, 'confirmation returned to the desktop', lambda p: matches(p, 'day'))
        demand(v.p.wait(timeout=30) == 0, 'sign out did not restart')
        print('PASS protected keyboard sign out', flush=True)


if __name__ == '__main__':
    image = Path(sys.argv[1])
    v = VM(disk(image), more='-nic none', name='menu-live')
    try:
        live(v)
    finally:
        v.end()
    with tempfile.TemporaryDirectory() as tmp:
        private(prepare(image, Path(tmp) / 'menu-private.img'))
