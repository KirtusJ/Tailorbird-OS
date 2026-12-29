#!/usr/bin/env python3
"""Keyboard-only Mockingbird close, cancel, save, restart and read-back.

Run python3 tests/desktop_note.py IMAGE [--size 1024x768]. Requires QEMU,
OVMF and Pillow. The guest only writes to a temporary copy of the image.
OUT holds screenshots and logs. Start with a fresh desktop image.
"""
import argparse
from contextlib import contextmanager
from pathlib import Path
import re
import shutil
import tempfile
import time

from PIL import ImageChops
from vm import OUT, VM, disk


@contextmanager
def boot(image, size, name):
    w, h = size
    options = f'-nic none -device VGA,xres={w},yres={h},vgamem_mb=64'
    vm = VM(disk(image, keep=True), more=options, vga='none', name=name)
    try:
        if not vm.until('ready after', 120):
            raise AssertionError(vm.log()[-500:])
        time.sleep(4)
        seen = vm.picture().size
        if seen != size:
            raise AssertionError(f'Expected {size}, saw {seen}')
        yield vm
    finally:
        vm.end()
    stopped = re.findall(r'(\w+) stopped: (\d+)', vm.log())
    for app, code in stopped:
        if code != '0' and (app, code) != ('backdrop', '43'):
            raise AssertionError(f'{app} stopped with code {code}')


def shot(vm, name, check):
    until = time.monotonic() + 15
    while True:
        time.sleep(.35)
        if not vm.on():
            raise AssertionError(f'Shut down unexpectedly during {name}')
        image = vm.picture().convert('RGB')
        if check(image):
            image.save(Path(OUT) / f'note-{name}.png')
            print('PASS', name, flush=True)
            return image
        if time.monotonic() > until:
            image.save(Path(OUT) / f'note-{name}-failed.png')
            raise AssertionError(name)


def changed(a, b, region):
    return ImageChops.difference(a.crop(region), b.crop(region)).getbbox() is not None


def run(image, size):
    w, h = size
    # Exclude the clock, title and line/column number. The first line and
    # insertion point should be identical after cancelling and after reopening.
    bar = (0, 0, w // 2, 20)
    # Leave out the rounded corners where wallpaper can still be loading.
    bottom = (10, 3 * h // 4, w - 10, h - 8)
    centre = (w // 4, h // 3, 3 * w // 4, 2 * h // 3)
    with boot(image, size, 'note') as vm:
        desktop = vm.picture()
        vm.open('Mockingbird')
        vm.key('meta_l-up')
        empty = shot(vm, 'maximized', lambda i: changed(i, desktop, bar) and
                     i.getpixel((16, h - 32)) == i.getpixel((w - 32, h - 32)) == (255, 255, 255))
        # The close event is queued behind the text, so seeing its prompt
        # means we have the entire line even on a slow virtual machine.
        vm.type('copper feather')
        vm.key('alt-f4')
        prompt = shot(vm, 'prompt', lambda i: changed(i, empty, bottom))
        # Locate the actual row even when the desktop scales the type.
        delta = ImageChops.difference(empty, prompt).crop((0, 0, w // 2, h // 3)).getbbox()
        line = (0, delta[3] * 3 // 4, w // 2, h // 3)
        vm.key('tab')
        shot(vm, 'focus-save', lambda i: changed(i, prompt, bottom))
        vm.key('shift-tab')
        shot(vm, 'focus-restored', lambda i: not changed(i, prompt, bottom))
        vm.type('x')
        vm.key('esc')
        typed = shot(vm, 'escape-kept-note', lambda i: not changed(i, empty, bottom) and not changed(i, prompt, line))
        vm.key('alt-f4')
        shot(vm, 'default-focus', lambda i: not changed(i, prompt, bottom))
        vm.key('ret')
        shot(vm, 'safe-default', lambda i: not changed(i, typed, bottom) and not changed(i, typed, line))
        vm.key('alt-f4')
        vm.key('ctrl-s')
        shot(vm, 'chooser', lambda i: changed(i, typed, centre))
        vm.key('esc')
        shot(vm, 'chooser-cancel', lambda i: not changed(i, typed, bottom) and not changed(i, typed, line))
        vm.type(' wing')
        vm.key('alt-f4')
        wanted = shot(vm, 'continued', lambda i: changed(i, typed, line) and changed(i, typed, bottom))
        vm.key('ctrl-s')
        shot(vm, 'save', lambda i: changed(i, wanted, centre))
        vm.type('e-note.txt\n')
        # Window titles go away even if a large background was still loading
        # when we took the initial desktop picture.
        shot(vm, 'closed', lambda i: not changed(i, desktop, bar))
        vm.open('terminal')
        vm.type('off\n')
        if vm.p.wait(timeout=40):
            raise AssertionError('Shutdown failed')

    with boot(image, size, 'note-restart') as vm:
        vm.open('terminal')

        def reopen(previous, name):
            vm.type('open text /notes/e-note.txt\n')
            time.sleep(2)
            vm.key('meta_l-up')
            vm.key('ctrl-end')
            shot(vm, name, lambda i: not changed(i, previous, line))

        reopen(wanted, 'restarted')
        vm.type(' again')
        vm.key('alt-f4')
        edited = shot(vm, 'edited', lambda i: changed(i, wanted, line) and changed(i, typed, bottom))
        vm.key('esc')
        shot(vm, 'named-cancel', lambda i: not changed(i, typed, bottom) and not changed(i, edited, line))
        vm.key('meta_l-left')
        time.sleep(1)
        narrow = vm.picture()
        vm.key('alt-f4')
        shot(vm, 'half-width', lambda i: changed(i, narrow, bottom))
        vm.key('tab')
        vm.key('ret')
        time.sleep(1)
        reopen(edited, 'named-save')
        vm.type(' discard')
        vm.key('alt-f4')
        shot(vm, 'throwaway-edit', lambda i: changed(i, edited, line) and changed(i, typed, bottom))
        vm.key('shift-tab')
        vm.key('ret')
        time.sleep(1)
        reopen(edited, 'explicit-discard')

        # A real shutdown asks the same question. Keep editing must cancel
        # the pending shutdown even after the desk has offered a forced exit.
        vm.type(' hold')
        vm.open('terminal')
        vm.type('off\n')
        pending = shot(vm, 'shutdown-prompt', lambda i: not changed(i, prompt, bottom) and changed(i, edited, line))
        time.sleep(4)
        vm.key('esc')
        shot(vm, 'shutdown-cancel', lambda i: not changed(i, typed, bottom) and not changed(i, pending, line))
        vm.key('ctrl-s')
        vm.key('alt-f4')
        time.sleep(2)
        shot(vm, 'still-running', lambda i: not changed(i, desktop, bar))
        vm.open('terminal')
        reopen(pending, 'after-cancel')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image')
    parser.add_argument('--size', default='1280x800')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        image = shutil.copyfile(args.image, str(Path(folder) / 'note.img'))
        run(image, tuple(map(int, args.size.split('x'))))
