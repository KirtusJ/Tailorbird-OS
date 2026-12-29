#!/usr/bin/env python3
"""Exercise the Shop commit boundary on disposable QEMU disks. See README.md."""
from contextlib import contextmanager, nullcontext
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
TESTS, ROOT = HERE.parent, HERE.parents[1]
sys.path[:0] = [str(TESTS / 'powercut'), str(TESTS)]
from guest import require
from run import digest, replay, requests
from shop import guest_options


def build(directory, mode):
    # Swap the endpoint, trust roots and observer only inside this temporary copy.
    source = directory / 'source'
    for name in ['lib', 'programs', 'store', 'hall', 'gate', 'assets', 'new', 'kits', 'brand',
                 'guide', 'macaw', 'tools', 'tests/shop_recovery']:
        shutil.copytree(ROOT / name, source / name)
    for name in ['kernel.canary', 'hall.humboldt', 'build.txt', 'system.txt', 'NOTICES.md']:
        shutil.copyfile(ROOT / name, source / name)
    context = None
    if mode != 'offline':
        from local_site import configure
        context = configure(source, directory, mode)
        observer = source / 'tests/shop_recovery/observer.txt'
        tag = 'const REPOSITORY_TEST = 0'
        require(observer.read_text().count(tag) == 1, 'Missing observer mode')
        code = 2 if mode == 'repository' else 1
        observer.write_text(observer.read_text().replace(tag, f'const REPOSITORY_TEST = {code}'))
    manifest = (source / 'system.txt').read_text()
    start = 'program start programs/start.txt\n'
    require(manifest.count(start) == 1, 'Unexpected startup manifest')
    observer = 'program start tests/shop_recovery/observer.txt\nprogram start_ programs/start.txt\n'
    disk = directory / 'seed.img'
    compiler = Path(os.getenv('HUMBOLDT', ROOT.parent / 'humboldt/humboldt')).resolve()
    command = [compiler, 'run', 'build.txt', '-', '--read', '.', '--allow', 'programs',
               '--allow', 'log', '--memory', '1800000000', '--steps', '1000000000000',
               '--output', disk]
    result = subprocess.run(command, cwd=source, input=manifest.replace(start, observer).encode(),
                            capture_output=True)
    if result.returncode:
        raise RuntimeError((result.stdout + result.stderr)[-1800:].decode(errors='replace'))
    return disk, context, source


@contextmanager
def boot(disk, trace=None, peers=None):
    log = disk.with_suffix('.log')
    log.unlink(missing_ok=True)
    cmd = guest_options(disk, disk.with_suffix('.vars'), log, int(os.getenv('TB_TEST_RAM', '768')))
    if trace:
        trace.write_bytes(b'')
        drive = cmd.index(f'if=none,format=raw,file={disk},id=d0')
        block = {'driver': 'blklogwrites', 'node-name': 'd0', 'log-super-update-interval': 1,
                 'file': {'driver': 'file', 'filename': str(disk)},
                 'log': {'driver': 'file', 'filename': str(trace)}}
        cmd[drive - 1:drive + 1] = ['-blockdev', json.dumps(block)]
    fds = ()
    if peers:
        fds = tuple(site.peer.fileno() for site in peers)
        start = cmd.index('-nic')
        cmd[start:start + 2] = [
            '-netdev', f'socket,id=n0,fd={fds[0]}', '-device', 'virtio-net-pci,netdev=n0,id=wired,romfile=',
            '-device', 'qemu-xhci,id=x', '-netdev', f'socket,id=n1,fd={fds[1]}',
            '-device', 'usb-net,netdev=n1,bus=x.0,mac=52:54:00:02:03:04']
    with subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, pass_fds=fds) as vm:
        def wait(marker, power_cut=False):
            deadline = time.monotonic() + 60
            sent = dropped = False
            while time.monotonic() < deadline and vm.poll() is None:
                serial = log.read_text(errors='replace') if log.exists() else ''
                if re.search(r'RECOVERY FAIL|stopped: (?!0\b)| is started again|fault in ', serial):
                    raise RuntimeError(serial[-1800:])
                if peers and not dropped and peers[0].partial_ack.is_set():
                    require('RECOVERY Ethernet' in serial and 'RECOVERY incomplete response' not in serial
                            and 'RECOVERY refresh finished' not in serial, 'Missed interruption window')
                    if power_cut:
                        vm.kill()
                        print('Stopped VM after acknowledged 512-byte index prefix', flush=True)
                        return
                    vm.stdin.write(b'set_link wired off\n')
                    vm.stdin.flush()
                    dropped = True
                    print('Cable dropped after acknowledged index prefix', flush=True)
                if 'RECOVERY SPACE\n' in serial and not sent:
                    vm.stdin.write(b'sendkey spc 80\n')
                    vm.stdin.flush()
                    sent = True
                if 'RECOVERY ' + marker + '\n' in serial:
                    require(not power_cut, 'Unexpected completion before stop')
                    if peers and peers[0].interrupt:
                        require(dropped and 'RECOVERY USB network' in serial, 'No cable loss and retry')
                    return serial
                time.sleep(.05)
            raise RuntimeError('Missing ' + marker + '\n' + log.read_text(errors='replace')[-1600:])
        try:
            yield wait
        finally:
            if vm.poll() is None:
                vm.kill()
            vm.wait(timeout=10)


def cuts(events):
    # Match the name in a real file service journal record. Do not assume a fixed block address.
    path = b'/packages/list'
    matches = [i for i, e in enumerate(events) if len(e.data) == 4096 and e.data[:4] == b'HLOG'
               and int.from_bytes(e.data[28:30], 'little') == len(path)
               and e.data[152:152 + len(path)] == path]
    require(len(matches) == 1, f'Expected one list publication, found {matches}')
    i = matches[0]
    require(1 <= i < len(events) - 1, 'Incomplete publication trace')
    body, record, flush = events[i - 1:i + 2]
    require(len(body.data) == 4096 and body.data.startswith(b'tally|')
            and b'\nconvert|' in body.data and abs(body.offset - record.offset) >= 4096
            and not flush.data and (i == 1 or not events[i-2].data), 'Unexpected publication layout')
    print('List transaction', body.label(), record.label(), flush.label(), flush=True)
    prefix = events[:i - 1]
    yield 'staged', prefix, 'old'
    yield 'data only', prefix + [body], 'old'
    yield 'record only', prefix + [record], 'old'
    yield 'both before flush', prefix + [body, record], 'new'
    yield 'through flush', prefix + [body, record, flush], 'new'
    yield 'confirmed', events, 'new'


def run(folder, mode):
    base, context, source = build(folder, mode)

    def network(interrupt, stop=False):
        if context is None:
            return nullcontext()
        from local_site import links
        return links(context, source, interrupt, mode, stop)

    with network(False) as peers, boot(base, peers=peers) as wait:
        seeded = wait('seeded')
        require('RECOVERY Tally saved 1\n' in seeded, 'App did not save')
    print('Seeded Tally through Shop and saved count 1', flush=True)
    if context is not None:
        with network(True, stop=True) as peers, boot(base, peers=peers) as wait:
            wait('published', power_cut=True)
    disk, trace = folder / 'run.img', folder / 'writes.bin'
    shutil.copyfile(base, disk)
    with network(True) as peers, boot(disk, trace, peers) as wait:
        serial = wait('published')
        if mode == 'transport':
            markers = ['Ethernet', 'incomplete response discarded', 'USB network', 'exact index',
                       'add convert finished', 'published']
            pos = 0
            for marker in markers:
                pos = serial.index('RECOVERY ' + marker, pos) + len(marker)
    events = requests(trace, disk.stat().st_size)
    copy = folder / 'restart.img'
    replay(base, copy, events)
    require(digest(copy) == digest(disk), 'Full replay differs from the observed disk')
    for label, sequence, expected in cuts(events):
        replay(base, copy, sequence)
        with boot(copy) as wait:
            log = wait('restored')
            require(re.findall(r'RECOVERY (old|new) list', log) == [expected], label + ' wrong selection')
            require('RECOVERY Tally saved 2\n' in log, label + ' Tally count')
            require(('RECOVERY add convert finished\n' in log) == (expected == 'old'), label + ' retry')
        print('PASS', label, expected, 'list, Convert complete, Tally 1 → 2', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=('offline', 'transport', 'repository'), default='offline')
    args = parser.parse_args()
    os.chdir(ROOT)
    with tempfile.TemporaryDirectory() as tmp:
        run(Path(tmp), args.mode)
