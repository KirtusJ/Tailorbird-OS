#!/usr/bin/env python3
"""D06, through Files on the 1280x800 desktop. Use a disposable desktop test image.

python3 tests/device_panel_vm.py IMAGE [--ocr]
Needs the VM test dependencies, dosfstools and mtools. Set MEM to override
the default 768 MiB of guest RAM on a busy host. The system disk uses
a snapshot. The USB disks and test files live only in a temporary directory.
Read back both files from the second drive outside the guest. Keep the PNGs
under OUT for review of the read-only, busy and removal messages. The
optional OCR checks require English Tesseract. Inspect failing PNGs, as
the recognition may vary across themes, fonts and Tesseract versions.
"""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

from vm import VM, OUT, disk


def run(*args):
    return subprocess.run(args, check=True, capture_output=True).stdout


def fixture(folder, name, content):
    image = folder / (name + '.img')
    with image.open('wb') as f:
        f.truncate(32 << 20)
    run('mkfs.vfat', '-F', '16', '-n', 'PHOTOS', image)
    (folder / name).write_bytes(content)
    run('mcopy', '-i', image, folder / name, '::' + name)
    return image


def check_messages(out):
    required = {
        'list': ['startup partition', 'read only', 'free of', 'outside account encryption'],
        'busy': ['still working', 'eject again', 'copying alpha.txt'],
        'ejected': ['disk 2 was ejected'],
        'source-ejected': ['disk 1 was ejected'],
        'reverse': ['usb 3', 'usb 4', 'photos 2', 'read only'],
        'readback': ['renamed.txt'],
        'question': ['delete bravo.txt permanently'],
        'withdrawn': ['no longer available'],
    }
    for name, phrases in required.items():
        png = out / (name + '.png')
        text = subprocess.run(['tesseract', png, 'stdout', '--psm', '6'], text=True,
                              capture_output=True, check=True, env=dict(os.environ, OMP_THREAD_LIMIT='1')).stdout
        flat = ''.join(text.lower().split())
        for phrase in phrases:
            assert phrase.replace(' ', '') in flat, (png, phrase, text)
        if name == 'busy':
            assert 'wasejected' not in flat, png
        if name == 'withdrawn':
            assert 'permanently' not in flat, png
    print('Screen text matched all expected states.')


def live(iso, folder):
    out = Path(OUT) / 'device-panel'
    out.mkdir(exist_ok=True)
    data = b'copy to the second drive\n' * 130000
    a = fixture(folder, 'ALPHA.TXT', data)
    b = fixture(folder, 'BRAVO.TXT', b'destination')
    initial = hashlib.sha256(a.read_bytes()).digest()
    v = VM(disk(iso), more='-device qemu-xhci,id=x', name='usb-panel',
           memory=int(os.environ.get('MEM', 768)))

    def picture(name, delay=1.2):
        time.sleep(delay)
        v.picture().save(out / (name + '.png'))

    def plug(i, image, extra=''):
        result = v.do(f'drive_add 0 if=none,id=s{i},file={image},format=raw{extra}')
        assert "OK" in result, result
        v.do(f'device_add usb-storage,bus=x.0,drive=s{i},id=u{i}')
        time.sleep(3)

    try:
        assert v.until('ready after', 180), v.log()[-500:]
        time.sleep(3)
        v.open('files')
        plug(1, a, ',readonly=on')
        plug(2, b, ',throttling.bps-write=524288')
        v.key('ctrl-d')
        picture('list')
        v.click(222, 398)
        time.sleep(.8)
        v.key('ctrl-a')
        v.key('ctrl-c')
        picture('copied')
        v.click(222, 432)
        time.sleep(.8)
        v.key('ctrl-v')
        time.sleep(.5)
        # Eject from the sidebar while the write is still throttled.
        v.click(316, 432)
        picture('busy', .55)
        picture('done', 10)
        v.click(475, 266)
        v.key('f2')
        time.sleep(.7)
        v.type('renamed')
        v.key('ret')
        picture('rename', 2)
        v.click(316, 432)
        picture('ejected')
        v.click(316, 398)
        picture('source-ejected')
        v.do('device_del u1')
        v.do('device_del u2')
        time.sleep(3)
        # Same names, reversed connection order. The destination is first now.
        plug(3, b)
        plug(4, a, ',readonly=on')
        v.click(219, 362)
        picture('reverse')
        v.click(218, 398)
        picture('readback')
        v.click(465, 266)
        v.key('delete')
        picture('question')
        # Removal must cancel the pending deletion, including its confirmation button.
        v.do('device_del u3')
        picture('withdrawn', 4)
        # A slow USB paste must not cost the desktop either status reader.
        log = v.log()
        for name in ('files_', 'status', 'storestatus'):
            assert name + ' stopped:' not in log, log[-800:]
    finally:
        v.end()
    assert hashlib.sha256(a.read_bytes()).digest() == initial
    assert run('mtype', '-i', b, '::renamed.txt') == data
    assert run('mtype', '-i', b, '::BRAVO.TXT') == b'destination'
    run('fsck.vfat', '-n', b)
    print('Readback OK. Review the screenshots in', out)
    if '--ocr' in sys.argv:
        check_messages(out)


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as directory:
        live(sys.argv[1], Path(directory))
