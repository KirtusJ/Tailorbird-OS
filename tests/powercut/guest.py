"""Boot a disposable, writable Tailorbird disk. No network, shares or guest hooks."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import re
import select
import shutil
import subprocess
import time


def firmware():
    for directory in (os.environ.get('OVMF_DIR'), '/usr/share/OVMF', '/usr/share/qemu'):
        if not directory:
            continue
        for code, store in (('OVMF_CODE_4M.fd', 'OVMF_VARS_4M.fd'),
                            ('OVMF_CODE.fd', 'OVMF_VARS.fd'),
                            ('edk2-x86_64-code.fd', 'edk2-i386-vars.fd')):
            pair = Path(directory) / code, Path(directory) / store
            if all(f.is_file() for f in pair):
                return pair
    raise FileNotFoundError('Set OVMF_DIR to the folder with OVMF code and variables')


def require(ok, detail):
    if not ok:
        raise RuntimeError(detail)


class Guest:
    def __init__(self, proc, serial):
        self.proc = proc
        self.serial = serial
        self.pending = b''

    def send(self, text):
        self.proc.stdin.write((text + '\n').encode('ascii'))
        self.proc.stdin.flush()

    def command(self, text):
        self.send(text)
        return self.until(rb'(?s)(.*?)\(qemu\) ')[1]

    def press(self, key, delay=.085):
        self.command('sendkey ' + key + ' 35')
        time.sleep(delay)

    def type(self, text):
        plain = dict(zip(' /.,-=;\n\t', 'spc slash dot comma minus equal semicolon ret tab'.split()))
        shifted = dict(zip('_:+!?', 'minus semicolon equal 1 slash'.split()))
        for c in text:
            if c in plain:
                self.press(plain[c])
            elif c in shifted:
                self.press('shift-' + shifted[c])
            elif c.isascii() and c.isalnum():
                self.press(('shift-' if c.isupper() else '') + c.lower())
            else:
                raise ValueError(f'Unmapped key: {c!r}')

    def until(self, pattern, seconds=30):
        deadline = time.monotonic() + seconds
        while True:
            hit = re.search(pattern, self.pending, re.M)
            if hit:
                self.pending = self.pending[hit.end():]
                return hit
            stream = self.proc.stdout
            left = deadline - time.monotonic()
            if left <= 0 or not select.select([stream], [], [], left)[0]:
                raise TimeoutError(f'Missing {pattern!r}, last output {self.pending[-300:]!r}')
            data = os.read(stream.fileno(), 65536)
            require(data, f'QEMU ended early. Last output {self.pending[-300:]!r}')
            self.pending += data.replace(b'\r', b'')

    def save(self, name, body):
        line = 'write /notes/' + name + ' ' + body
        self.send(line)
        self.until(b'^> ' + re.escape(line.encode()) + b'\n')
        result = self.until(rb'^(written|! .*)\n')
        require(result[1] == b'written', f'{name} save refused: {result[1]!r}')

    def read(self, name):
        line = 'read /notes/' + name
        self.send(line)
        # Test data are single lines ending in LF. The console adds another LF.
        match = self.until(b'^> ' + re.escape(line.encode()) + rb'\n([^\n]*)\n')
        if match[1] == b'! There is no such file.':
            return None
        require(not match[1].startswith(b'!'), f'{name} read error: {match[1]!r}')
        self.until(rb'\A\n')
        return match[1].decode('ascii')

    def sizes(self):
        self.send('list /notes')
        self.until(rb'^> list /notes\n')
        self.send('version')
        lines = self.until(rb'(?s)(.*?)^> version\n')[1]
        self.until(rb'^Tailorbird OS .*\n')
        entries = re.findall(rb'^(gkeep|gchange|gretry)  ([0-9]+)$', lines, re.M)
        sizes = {name.decode('ascii'): int(size) for name, size in entries}
        require(len(sizes) == len(entries), 'Repeated file name after recovery')
        return sizes


@contextmanager
def boot(disk, *, desktop=False, trace=None, device='virtio', data_usb=None,
         before_desktop=None, slow_writes=False, wait_console=True):
    """Only called with a fresh copy in a TemporaryDirectory. End without guest shutdown."""
    code, store = firmware()
    root = disk.parent
    variables = root / 'vars.fd'
    shutil.copyfile(store, variables)
    drive = {'driver': 'file', 'filename': str(disk)}
    if trace:
        trace.write_bytes(b'')
        drive = {'driver': 'blklogwrites', 'file': drive, 'log-super-update-interval': 1,
                 'log': {'driver': 'file', 'filename': str(trace)}}
    if slow_writes:
        drive = {'driver': 'throttle', 'throttle-group': 'slow', 'file': drive}
    drive['node-name'] = 'd0'
    serial = root / 'serial.log'
    serial.unlink(missing_ok=True)
    models = {'virtio': 'virtio-blk-pci', 'nvme': 'nvme,serial=G7',
              'ahci': 'ide-hd,bus=ide.0', 'usb': 'usb-storage,bus=x.0'}
    cmd = ['qemu-system-x86_64', '-machine', 'q35', '-m', os.getenv('TB_TEST_RAM', '1024'), '-smp', '2',
           '-accel', os.environ.get('ACCEL', 'tcg,thread=multi'), '-cpu', 'max',
           '-drive', f'if=pflash,format=raw,readonly=on,file={code}',
           '-drive', f'if=pflash,format=raw,file={variables}',
           '-display', 'none', '-nic', 'none', '-no-reboot',
           '-monitor', 'stdio' if desktop else 'none',
           '-serial', f'file:{serial}' if desktop else 'stdio']
    if slow_writes:
        cmd.extend(['-object', 'throttle-group,id=slow,x-iops-write=1'])
    cmd.extend(['-blockdev', json.dumps(drive)])
    if device == 'usb':
        cmd.extend(['-device', 'qemu-xhci,id=x'])
    if before_desktop:
        require(desktop, 'Boot menu needs the monitor')
        cmd.extend(['-boot', 'menu=on,splash-time=6000'])
    cmd.extend(['-device', models[device] + ',drive=d0,bootindex=0'])
    if data_usb:
        require(data_usb.is_file() and data_usb.parent == root and not data_usb.is_symlink(),
                'Use a disposable USB image beside the boot copy')
        extra = {'driver': 'file', 'filename': str(data_usb), 'node-name': 'd1'}
        cmd.extend(['-device', 'qemu-xhci,id=ux', '-blockdev', json.dumps(extra),
                    '-device', 'usb-storage,bus=ux.0,drive=d1'])
    with subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc:
        guest = Guest(proc, serial)
        try:
            if desktop:
                guest.until(rb'\(qemu\) ')
                if before_desktop:
                    before_desktop(guest)
                end = time.monotonic() + 150
                while not (serial.exists() and b'ready after' in serial.read_bytes()):
                    require(proc.poll() is None and time.monotonic() < end, 'No desktop')
                    time.sleep(.1)
            elif wait_console:
                guest.until(rb'^console ready after .*\n', 150)
            yield guest
            require(proc.poll() is None, 'Unexpected VM exit')
        finally:
            proc.kill()
            proc.wait(timeout=15)


def prepare(disk, device):
    """Use the shipped Terminal to select the shipped text interface on next boot."""
    with boot(disk, desktop=True, device=device) as guest:
        time.sleep(2)
        guest.press('meta_l-t')
        time.sleep(3)
        guest.type('write /settings/start console\n')
        time.sleep(3)
