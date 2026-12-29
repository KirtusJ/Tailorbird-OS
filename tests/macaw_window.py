#!/usr/bin/env python3
"""D05 subset for a disposable, unencrypted desktop image. No first-run wizard.
Usage: OUT=/tmp/macaw python3 tests/macaw_window.py made.iso [--full]
The optional --full run tests a full disk instead of checkpoint recovery.
Only the disposable guest copy is filled. Review free-space.png to verify
the cause of the refusal. This test does not interrupt an in-flight write.
"""
import argparse
import hashlib
import io
import mmap
import os
import shutil
import tempfile
import time
import zipfile
from pathlib import Path

from PIL import Image
from vm import VM, OUT, disk

RED = (215, 38, 61)
ORANGE = (242, 138, 43)
CARD = (35, 39, 49)
PICK = (250, 247, 240)
ROW = (90, 34, 48)
OUTDIR = Path(OUT)


def archive(path):
    """Independent raw scan. This small, freshly saved ORA must be contiguous."""
    with path.open('rb') as stream, mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) as m:
        first = m.find(b'PK\x03\x04')
        while first >= 0 and m[first + 30:first + 38] != b'mimetype':
            first = m.find(b'PK\x03\x04', first + 4)
        assert first >= 0, 'No OpenRaster file found'
        end = m.find(b'PK\x05\x06', first)
        assert end > first
        raw = m[first:end + 22]
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        assert z.testzip() is None and z.read('mimetype') == b'image/openraster'
        for member, color in [('mergedimage.png', RED), ('data/layer0.png', (255, 255, 255)),
                              ('data/layer1.png', RED)]:
            pixels = Image.open(io.BytesIO(z.read(member))).convert('RGBA')
            assert pixels.size == (1280, 800)
            assert pixels.getextrema() == tuple((x, x) for x in (*color, 255)), member
    print(len(raw), 'bytes, SHA-256', hashlib.sha256(raw).hexdigest(), flush=True)
    return raw


def see(v, name, at, color, delay=0.4):
    time.sleep(delay)
    until = time.monotonic() + 55
    while True:
        frame = v.picture().convert('RGB')
        assert frame.size == (1024, 768), frame.size
        if frame.getpixel(at) == color:
            frame.save(OUTDIR / (name + '.png'))
            print(name, flush=True)
            return frame
        if time.monotonic() > until:
            frame.save(OUTDIR / (name + '-timeout.png'))
            raise AssertionError((name, at, frame.getpixel(at), color, v.log()[-300:]))
        time.sleep(0.4)


def title(frame):
    return frame.crop((800, 68, 972, 101)).tobytes()


def picture(v, name, color, delay=1):
    frame = see(v, name, (350, 330), color, delay)
    assert frame.getpixel((900, 470)) == ROW, 'missing second layer'
    assert frame.crop((100, 400, 690, 598)).getcolors(1) == [(116820, color)]
    return title(frame)


def select_file(v, key, name):
    v.key(key)
    see(v, name, (350, 330), PICK)
    v.click(290, 240)
    time.sleep(1)
    v.click(816, 650)


def boot(path, name, fill_first=False):
    v = VM(disk(path, keep=True), vga='none', memory=int(os.environ.get("MEM", 1152)), name='macaw-' + name,
           more=' -device VGA,edid=on,xres=1024,yres=768,vgamem_mb=32')
    v.x, v.y = 512, 384
    if not v.until('ready after', 150):
        v.end()
        raise AssertionError(v.log()[-300:])
    time.sleep(5)
    if fill_first:
        fill(v)
    v.open('Macaw')
    see(v, name, (760, 369), ORANGE, 3)
    return v


def repaint(v):
    v.key('g')
    time.sleep(1)
    v.click(760, 369)
    time.sleep(1.8)
    v.click(350, 310)
    return picture(v, 'changed', ORANGE, 3)


def fill(v):
    # A bounded, temporary Humboldt program allocates successively smaller
    # files in the disposable guest's notes folder. No host disk is mounted.
    v.key('meta_l-t')
    time.sleep(3)
    v.type('write /notes/fill.txt fn main(){b=bytes(1048576) i=0 n=len(b) while n>=4096 and '
           'i<128 {if kind(write(decimal(i),b[0:n]))==0 {n=n/2} i+=1}return i}\n')
    time.sleep(2)
    v.type('run /notes/fill.txt --write /notes --memory 16777216\n')
    time.sleep(20)
    v.type('space\n')
    time.sleep(3)
    v.picture().save(OUTDIR / 'free-space.png')
    v.key('alt-f4')
    time.sleep(2)


def run(path, full):
    v = boot(path, 'new')
    try:
        v.key('ctrl-n')
        time.sleep(2)
        v.key('ret')
        see(v, 'white', (350, 330), (255, 255, 255), 2)
        v.key('ctrl-l')
        time.sleep(2)
        v.key('g')
        time.sleep(1)
        v.click(350, 310)
        picture(v, 'layers', RED, 3)
        v.key('ctrl-s')
        see(v, 'save', (350, 330), PICK)
        v.key('ret')
        clean = picture(v, 'saved', RED, 5)
    finally:
        v.end()
    confirmed = archive(path)
    if full:
        return full_disk(path, confirmed, clean)
    v = boot(path, 'cold-one')
    try:
        select_file(v, 'ctrl-o', 'open')
        assert picture(v, 'reopened', RED, 4) == clean
        dirty = repaint(v)
        assert dirty != clean
        v.key('ctrl-shift-s')
        see(v, 'cancel-picker', (350, 330), PICK)
        v.key('esc')
        assert picture(v, 'cancelled', ORANGE) == dirty
        v.key('ctrl-shift-s')
        see(v, 'flat-picker', (350, 330), PICK)
        v.key('ctrl-a')
        time.sleep(1)
        v.type('lost.png\n')
        assert title(see(v, 'flat-refused', (18, 750), RED, 2)) == dirty
        # Allow a checkpoint. Exit QEMU without a guest shutdown. This does
        # not time a power interruption to a write or a journal replay.
        time.sleep(42)
    finally:
        v.end()
    assert archive(path) == confirmed
    v = boot(path, 'recovery')
    try:
        see(v, 'offer', (350, 330), CARD)
        select_file(v, 'ret', 'reselect')
        assert picture(v, 'restored', ORANGE, 4) == dirty
        v.key('ctrl-w')
        see(v, 'prompt', (350, 330), CARD)
        v.click(265, 400)
        time.sleep(5)
    finally:
        v.end()
    assert archive(path) == confirmed
    reopen(path, confirmed, clean, 'cold-two')
    print('PASS Macaw save, cancel, flat refusal, recovery and discard across cold starts')


def reopen(path, confirmed, clean, name):
    v = boot(path, name)
    try:
        select_file(v, 'ctrl-o', 'open-again')
        assert picture(v, 'confirmed', RED, 4) == clean
    finally:
        v.end()
    assert archive(path) == confirmed


def full_disk(path, confirmed, clean):
    v = boot(path, 'cold-full', fill_first=True)
    try:
        select_file(v, 'ctrl-o', 'open')
        assert picture(v, 'reopened', RED, 4) == clean
        dirty = repaint(v)
        assert dirty != clean
        assert v.picture().getpixel((18, 750)) != RED, 'error before Save'
        v.key('ctrl-s')
        assert title(see(v, 'write-refused', (18, 750), RED, 3)) == dirty
        v.key('ctrl-w')
        see(v, 'prompt', (350, 330), CARD)
        v.click(265, 400)
        time.sleep(5)
    finally:
        v.end()
    assert archive(path) == confirmed
    reopen(path, confirmed, clean, 'after-refusal')
    print('PASS save refused, original bytes and pixels recovered')
    print('Inspect free-space.png and write-refused.png for the cause.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path)
    parser.add_argument('--full', action='store_true')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / 'macaw.img'
        shutil.copyfile(args.image, path)
        assert path.stat().st_size <= 128 << 20
        with path.open('r+b') as stream:
            stream.truncate(128 << 20)
        run(path, args.full)
