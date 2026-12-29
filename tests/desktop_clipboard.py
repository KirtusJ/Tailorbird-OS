"""D03 keyboard clipboard and visible windows on a disposable handoff fixture.

Run python3 tests/desktop_clipboard.py IMAGE with QEMU, OVMF and Pillow.
Uses accounts.py for setup, visible login and sign-out at 1280 × 800.
The log serves only to synchronize boot. All clipboard evidence is graphical.
"""
import hashlib
from pathlib import Path
import sys
import tempfile
import time

from PIL import ImageChops
from accounts import OWNER, OTHER, boot, demand, leave, login, reached
from profile_media import prepare
from vm import OUT

ROW = (0, 112, 610, 183)
TASKS = (130, 4, 790, 28)
DESK = (0, 128, 1280, 800)
CENTRE = (420, 270, 870, 550)
BOTTOM = (18, 750, 900, 792)


def same(a, b, region):
    return not ImageChops.difference(a.crop(region), b.crop(region)).getbbox()


def expect(v, label, test, timeout=18):
    until = time.monotonic() + timeout
    while True:
        demand(v.on(), 'guest ended at ' + label)
        img = v.picture().convert('RGB')
        demand(img.size == (1280, 800), f'unexpected guest dimensions {img.size}')
        if test(img):
            img.save(Path(OUT) / f'clip-{label}.png')
            print('PASS', label, flush=True)
            return img
        if time.monotonic() > until:
            img.save(Path(OUT) / f'clip-{label}-failure.png')
            raise AssertionError(label)
        time.sleep(.3)


def clean(v, label, original=None):
    # Exclude the clock and connection status. The application area of the
    # taskbar must be uniform, and the wallpaper match the empty desk.
    time.sleep(3)
    return expect(v, label + '-no-windows',
                  lambda i: len(i.crop(TASKS).getcolors() or []) == 1 and
                  (original is None or same(i, original, DESK)))


def editor(v, label, blank=None):
    v.open('Mockingbird')
    v.key('meta_l-up')
    return expect(v, label + '-empty', lambda i:
                  i.getpixel((25, 750)) == i.getpixel((1240, 750)) == (255, 255, 255) and
                  i.getpixel((52, 125)) != (255, 255, 255) and
                  (blank is None or same(i, blank, ROW)))


def type_note(v, label, text, blank):
    # Wait for a queued close event, so the image includes all the text.
    v.type(text)
    v.key('alt-f4')
    shown = expect(v, label + '-typed', lambda i:
                   not same(i, blank, BOTTOM) and not same(i, blank, ROW))
    v.key('esc')
    return expect(v, label + '-editing', lambda i:
                  same(i, blank, BOTTOM) and same(i, shown, ROW))


def save(v, label, current):
    v.key('ctrl-s')
    expect(v, label + '-picker', lambda i: not same(i, current, CENTRE))
    v.type(label + '.txt\n')
    return expect(v, label + '-saved', lambda i:
                  same(i, current, CENTRE) and same(i, current, ROW) and not same(i, current, TASKS))


def verify_new_session(v, label, desktop, blank, old):
    clean(v, label, desktop)
    entry = editor(v, label, blank)
    v.key('ctrl-v')
    time.sleep(1)
    after = expect(v, label + '-nothing-pasted', lambda i:
                   same(i, entry, ROW) and not same(i, old, ROW))
    # Prove the second session accepts these same keys, including paste.
    own = type_note(v, label, 'finch local 683', after)
    demand(not same(own, old, ROW), 'unexpected owner text')
    v.key('ctrl-a')
    v.key('ctrl-c')
    v.key('backspace')
    expect(v, label + '-cleared', lambda i: same(i, entry, ROW))
    v.key('ctrl-v')
    got = expect(v, label + '-local-paste', lambda i: same(i, own, ROW))
    save(v, label, got)
    v.key('ctrl-a')
    v.key('ctrl-c')
    time.sleep(.4)
    leave(v)
    print('PASS', label, 'confirmed sign-out', flush=True)


def run(image):
    with boot(image, 'clip-owner') as v:
        reached(v, 'Account setup ready')
        login(v, 0, f'Raven\n{OWNER}\n{OWNER}\n')
        desktop = clean(v, 'owner')
        blank = editor(v, 'owner')
        text = type_note(v, 'owner', 'raven copper 834', blank)
        save(v, 'raven', text)
        v.key('ctrl-a')
        v.key('ctrl-c')
        time.sleep(.5)
        editor(v, 'owner-second', blank)
        v.key('ctrl-v')
        got = expect(v, 'owner-cross-window-paste', lambda i: same(i, text, ROW))
        saved = save(v, 'raven-copy', got)
        demand(not same(saved, desktop, TASKS), 'no visible owner window')
        v.key('ctrl-a')
        v.key('ctrl-c')
        time.sleep(.4)
        v.key('alt-f4')
        time.sleep(1)
        v.key('ctrl-end')
        expect(v, 'owner-retained-window', lambda i:
               same(i, text, ROW) and not same(i, desktop, TASKS) and not same(i, saved, TASKS))
        v.key('ctrl-a')
        v.key('ctrl-c')
        time.sleep(.5)
        leave(v)
        print('PASS owner signed out with saved note still open', flush=True)

    with boot(image, 'clip-add') as v:
        reached(v, 'Account prompt 1')
        time.sleep(.5)
        v.key('f2')
        reached(v, 'Account prompt 5')
        time.sleep(.4)
        v.type(OWNER + '\n')
        login(v, 4, f'Finch\n{OTHER}\n{OTHER}\n')
        verify_new_session(v, 'finch', desktop, blank, text)

    with boot(image, 'clip-cold') as v:
        reached(v, 'Account prompt 1')
        time.sleep(.5)
        v.key('down')
        login(v, 1, OTHER + '\n')
        verify_new_session(v, 'cold', desktop, blank, text)


if __name__ == '__main__':
    source = Path(sys.argv[1]).resolve()
    with source.open('rb') as src:
        h = hashlib.sha256()
        for chunk in iter(lambda: src.read(1 << 20), b''):
            h.update(chunk)
        print('Guest', h.hexdigest(), flush=True)
    with tempfile.TemporaryDirectory() as root:
        run(prepare(source, Path(root) / 'clipboard.img'))
