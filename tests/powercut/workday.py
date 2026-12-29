"""D14/D15 offline work and recovery on disposable QEMU guests.

Run python3 tests/powercut/workday.py tailorbird.iso [--shots NEW_DIRECTORY] [--lattice CLI] [--installed].
Needs the powercut tools plus Pillow, dosfstools and mtools. Use a pristine
1280x800 live image. Only generated fixtures are written. The FAT transfer is
intentionally readable by other systems. Do not put secrets on it.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import io
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import tempfile
import time
import zipfile

from PIL import Image
from guest import boot, require
from run import digest


NOTE = '/notes/work.txt'
BOOK = '/notes/Lattice.json'
ART = '/pictures/Picture.ora'
BACKUP = '/disks/RECOVER/'
WITNESS = '/disks/VERIFY/'
TEAL = (22, 82, 85)


def blank_usb(path, label):
    with path.open('xb') as f:
        f.truncate(64 << 20)
    subprocess.run(['mkfs.vfat', '-F', '32', '-n', label, path], check=True)


def read_usb(path, names):
    """Only after the VM stops. Read files through a separate FAT implementation."""
    subprocess.run(['fsck.fat', '-n', path], check=True)
    return {name: subprocess.check_output(['mtype', '-i', path, '::/' + name])
            for name in names}


def verify(files):
    require(files['old.txt'] == b'first ledger\n', 'Wrong prior note')
    require(files['new.txt'] == b'second ledger\n', 'Wrong Mockingbird edit')
    book = json.loads(files['book.jsn'])
    record = book['revisions'][-1]
    require(book['format'] == 'lattice/v1' and book['heads']['ledger'] == 1 and
            record['id'] == 'ledger' and record['title'] == 'Night shift' and
            record['version'] == 1, 'Lattice did not save the new record')
    expected = Image.new('RGBA', (64, 64), 'white')
    expected.paste((*TEAL, 255), (8, 8, 40, 32))
    with zipfile.ZipFile(io.BytesIO(files['pic.ora'])) as archive:
        require(archive.read('mimetype') == b'image/openraster', 'Incorrect ORA type')
        for member in ('mergedimage.png', 'data/layer0.png'):
            with Image.open(io.BytesIO(archive.read(member))) as picture:
                require(picture.size == expected.size and
                        picture.convert('RGBA').tobytes() == expected.tobytes(),
                        f'Macaw pixels changed in {member}')
    for name, data in files.items():
        print(name, len(data), hashlib.sha256(data).hexdigest(), flush=True)


def desktop_check(cli, root, data):
    """The optional desktop CLI must accept the restored document in a new database."""
    path = root / 'restored.json'
    path.write_bytes(data)

    def call(*args):
        return json.loads(subprocess.check_output(
            [cli, '--db', root / 'restored.sqlite', *args], timeout=30))

    checked = call('validate', path)
    loaded = call('import', path)
    verified = call('verify')
    require(checked['ok'] and loaded['ok'] and verified['ok'], 'Desktop import failed')
    require(checked['snapshot'] == loaded['sha256'] == verified['sha256'],
            'Desktop Lattice changed the workspace')
    record = call('show', 'ledger')
    require(record['version'] == 1 and record['title'] == 'Night shift',
            'Desktop Lattice read back the wrong revision')
    print('Desktop Lattice import and verification:', json.dumps(verified, sort_keys=True))


def capture(g, shots, name):
    path = g.serial.with_suffix('.ppm')
    path.unlink(missing_ok=True)
    g.command('screendump ' + json.dumps(str(path)))
    with Image.open(path) as image:
        require(image.size == (1280, 800), 'Expected 1280x800 desktop')
        frame = image.convert('RGB')
    if shots:
        frame.save(shots / (name + '.png'))
    return frame


def click(g, start, end):
    x, y = start
    while (x, y) != end:
        dx, dy = (max(-100, min(100, d)) for d in (end[0] - x, end[1] - y))
        g.command(f'mouse_move {dx} {dy}')
        x += dx
        y += dy
        time.sleep(.03)
    time.sleep(.15)
    g.command('mouse_button 1')
    time.sleep(.1)
    g.command('mouse_button 0')
    time.sleep(.6)


def launch(g, name):
    g.press('meta_l', .7)
    g.type(name + '\n')
    time.sleep(3)


def heading(frame):
    # A title and exact record ID in the first Lattice window of each boot.
    return frame.crop((498, 215, 795, 280)).tobytes()


def terminal(g, *lines):
    for line in lines:
        g.type(line + '\n')
        time.sleep(1)


def create(g, shots):
    launch(g, 'lattice')
    sample = heading(capture(g, shots, 'sample'))
    click(g, (640, 400), (1005, 132))  # + Record
    g.type('ledger')
    click(g, (1005, 132), (420, 295))  # Title
    g.type('Night shift')
    g.press('ctrl-s', 2)
    title = heading(capture(g, shots, 'saved-record'))
    require(title != sample, 'Lattice remained on its sample record')
    g.press('alt-f4', 1)

    launch(g, 'macaw')
    g.press('ctrl-k', .7)
    terminal(g, 'new 64 64 white')
    g.press('ctrl-k', .7)
    g.type('box 8 8 32 24 ')
    g.press('shift-3')  # #
    terminal(g, '165255')
    g.press('ctrl-s', 2)
    g.press('ret', 3)
    capture(g, shots, 'saved-picture')
    g.press('alt-f4', 1)

    g.press('meta_l-t', 2)
    terminal(g, f'write {NOTE} first ledger', f'cp {NOTE} {BACKUP}old.txt', f'edit {NOTE}')
    time.sleep(1)
    g.press('ctrl-a')
    g.type('second ledger\n')
    g.press('ctrl-s', 2)
    capture(g, shots, 'saved-note')
    g.press('alt-f4', 1)
    terminal(g, f'cp {NOTE} {BACKUP}new.txt', f'cp {BOOK} {BACKUP}book.jsn',
             f'cp {ART} {BACKUP}pic.ora', 'ls /disks/RECOVER')
    capture(g, shots, 'backup')
    return title


def reopen(g, title, shots, phase):
    launch(g, 'lattice')
    g.press('ctrl-f')
    g.type('ledger')
    time.sleep(1)
    require(heading(capture(g, shots, phase + '-record')) == title,
            'Reopened Lattice record did not display the saved ID and title')
    g.press('alt-f4', 1)
    g.press('meta_l-t', 2)
    terminal(g, f'open macaw {ART}')
    time.sleep(3)
    frame = capture(g, shots, phase + '-picture')
    require(frame.getpixel((500, 330)) == TEAL and frame.getpixel((500, 530)) == (255, 255, 255),
            'Reopened Macaw canvas did not display the saved rectangle')
    g.press('alt-f4', 1)


def event(g, marker, timeout=120):
    deadline = time.monotonic() + timeout
    while g.proc.poll() is None and time.monotonic() < deadline:
        if g.serial.is_file() and marker in g.serial.read_bytes():
            return
        time.sleep(.2)
    raise RuntimeError('Missing event ' + marker.decode('ascii'))


def install(source, target, shots):
    # Never accept a host disk. Only a new temporary sibling is eligible.
    require(source.parent == target.parent and source.is_file(), 'Temporary sibling required')
    with target.open('xb') as disk:
        disk.truncate(192 << 20)
    with boot(source, desktop=True, data_usb=target) as g:
        event(g, b'disk 1: QEMU USB HARDDRIVE, 192 MiB')
        time.sleep(2)
        launch(g, 'install tail')
        event(g, b'Installer ready')
        g.press('down', .5)
        g.press('ret', .5)
        event(g, b'Installer review disk 1')
        capture(g, shots, 'review')
        g.type('install 1\n')
        event(g, b'Installer verified disk 1', 360)
        capture(g, shots, 'installed')
    print('Verified installation on a new 192 MiB virtual disk', flush=True)


def login(password, new):
    def sign_in(g):
        if new:
            event(g, b'Account setup ready')
        event(g, b'Account prompt 0' if new else b'Account prompt 1')
        require(b'ready after' not in g.serial.read_bytes(), 'Early desktop')
        time.sleep(.5)
        if new:
            g.type('finch\n' + password + '\n')
        g.type(password + '\n')
        event(g, b'Private files opened')
        require(password.encode() not in g.serial.read_bytes(), 'Test secret in serial log')
    return sign_in if password else None


def run(image, root, shots, cli, installed):
    source, target = root / 'source.img', root / 'target.img'
    backup, witness = root / 'backup.img', root / 'witness.img'
    shutil.copyfile(image, source)
    blank_usb(backup, 'RECOVER')
    print('1. Create, edit and back up to a blank FAT32 USB disk', flush=True)
    with boot(source, desktop=True, data_usb=backup) as g:
        require(b'A new shelf is made.' in g.serial.read_bytes(), 'Source was not fresh')
        time.sleep(2)
        title = create(g, shots)
    saved = read_usb(backup, ('old.txt', 'new.txt', 'book.jsn', 'pic.ora'))
    verify(saved)
    print('Plaintext FAT export readable without a key', flush=True)

    print('2. Reopen after cold boot, then recover the prior note', flush=True)
    with boot(source, desktop=True, data_usb=backup) as g:
        time.sleep(2)
        reopen(g, title, shots, 'source')
        terminal(g, f'cp {NOTE} {BACKUP}cold.txt', f'cp {BACKUP}old.txt {NOTE}',
                 f'cp {NOTE} {BACKUP}prior.txt')
        capture(g, shots, 'rolled-back')
    recovered = read_usb(backup, ('cold.txt', 'prior.txt'))
    require(recovered['cold.txt'] == saved['new.txt'], 'Last saved note lost on first reboot')
    require(recovered['prior.txt'] == saved['old.txt'], 'Older note could not be recovered')
    source.unlink()

    print('3. Restore after removing the original disk', flush=True)
    password = None
    if installed:
        installer = root / 'installer.img'
        shutil.copyfile(image, installer)
        install(installer, target, shots)
        installer.unlink()
        password = 'flight' + secrets.token_hex(8)
    else:
        shutil.copyfile(image, target)
    before = digest(backup)
    with boot(target, desktop=True, data_usb=backup, before_desktop=login(password, True)) as g:
        marker = b'Account saved' if installed else b'A new shelf is made.'
        require(marker in g.serial.read_bytes(), 'Target was not fresh')
        time.sleep(2)
        g.press('meta_l-t', 2)
        terminal(g, f'cp {BACKUP}old.txt {NOTE}', f'cp {BACKUP}new.txt /notes/new.txt',
                 f'cp {BACKUP}book.jsn {BOOK}', f'cp {BACKUP}pic.ora {ART}', f'cat {NOTE}')
        capture(g, shots, 'restored')
    require(digest(backup) == before, 'Restore changed the backup medium')

    print('4. Cold boot without backup. Reopen and copy onto a new blank USB disk', flush=True)
    blank_usb(witness, 'VERIFY')
    with boot(target, desktop=True, data_usb=witness, before_desktop=login(password, False)) as g:
        time.sleep(2)
        reopen(g, title, shots, 'target')
        terminal(g, f'cp {NOTE} {WITNESS}old.txt', f'cp /notes/new.txt {WITNESS}new.txt',
                 f'cp {BOOK} {WITNESS}book.jsn', f'cp {ART} {WITNESS}pic.ora', 'ls /disks/VERIFY')
        capture(g, shots, 'checked')
    restored = read_usb(witness, saved)
    for name, data in saved.items():
        require(restored[name] == data, f'Byte mismatch after restore: {name}')
    verify(restored)
    if cli:
        desktop_check(cli, root, restored['book.jsn'])
    print('PASS', 'installed' if installed else 'live-copy',
          'recovery, two note versions, Lattice JSON and Macaw ORA')
    print('Outside scope: missing recovery keys, encrypted backups, physical hardware,'
          ' websites, calls, office formats, peripherals and printing.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path)
    parser.add_argument('--installed', action='store_true',
                        help='Install 2.0 to a blank disk and restore into a fresh local account')
    parser.add_argument('--lattice', type=Path, help='Path to an installed desktop Lattice CLI')
    parser.add_argument('--shots', type=Path, help='New directory for screenshots')
    args = parser.parse_args()
    require(args.image.is_file(), 'Supply a pristine, regular live ISO file')
    if args.lattice:
        args.lattice = args.lattice.resolve(strict=True)
    if args.shots:
        args.shots.mkdir(parents=True, exist_ok=False)
    print(datetime.now(timezone.utc).isoformat(),
          subprocess.check_output(['qemu-system-x86_64', '--version'], text=True).splitlines()[0])
    print('q35, RAM', os.getenv('TB_TEST_RAM', '1024'), 'MiB, 2 CPUs, virtio, USB, no network,',
          os.getenv('ACCEL', 'tcg,thread=multi'))
    before = digest(args.image)
    print('Source SHA-256', before, flush=True)
    try:
        with tempfile.TemporaryDirectory(prefix='tb-workday-') as tmp:
            run(args.image, Path(tmp), args.shots, args.lattice, args.installed)
    finally:
        require(digest(args.image) == before, 'Source image changed')
        print('Source image unchanged', flush=True)
