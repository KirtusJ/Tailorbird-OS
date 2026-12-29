#!/usr/bin/env python3
"""Whole-guest save and recovery test. See README.md for the crash model."""
import argparse
from dataclasses import dataclass
import hashlib
from pathlib import Path
import random
import shutil
import struct
import subprocess
import tempfile
import time

from guest import boot, prepare, require

# The console maps control bytes to spaces. Avoid spaces in the expected data.
KEEP = 'Saved-before-either-edit'
OLD = 'First-saved-revision'
# Spans two sectors. Neither the first nor last sector alone should suffice.
NEW = 'Second-revision-' + 'flight-' * 90 + 'end'
SECTOR = 512


@dataclass(frozen=True)
class Request:
    offset: int
    data: bytes  # empty only for FLUSH

    def label(self):
        if not self.data:
            return 'flush'
        return f'{len(self.data)}@{self.offset}'


def requests(trace, size):
    # QEMU block/blklogwrites.c, Linux dm-log-writes v1 format.
    raw = trace.read_bytes()
    require(len(raw) >= SECTOR, 'Empty block trace')
    magic, version, count, unit = struct.unpack_from('<QQQI', raw)
    require((magic, version, unit) == (0x6a736677736872, 1, SECTOR), 'Unexpected trace format')
    entries = []
    pos = SECTOR
    for _ in range(count):
        require(pos + SECTOR <= len(raw), 'Short request header')
        start, length, flags, extra = struct.unpack_from('<QQQQ', raw, pos)
        require(extra == 0 and ((flags == 0 and length > 0) or
                                (flags == 1 and start == length == 0)),
                f'Unsupported block request: {start} {length} {flags} {extra}')
        pos += SECTOR
        end = pos + length * SECTOR
        require(end <= len(raw) and (start + length) * SECTOR <= size, 'Short or oversized request')
        entries.append(Request(start * SECTOR, raw[pos:end]))
        pos = end
    require(pos == len(raw), 'Unaccounted bytes in block trace')
    return entries


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def replay(base, disk, writes):
    require(disk != base and disk.parent == base.parent, 'Expected distinct temporary siblings')
    shutil.copyfile(base, disk)
    with disk.open('r+b') as f:
        for event in writes:
            if event.data:
                f.seek(event.offset)
                f.write(event.data)


def locate(events, name):
    # Identify the chosen operation among journal traffic by bytes, never by elapsed time.
    payload = (NEW + '\n').encode().ljust(4096, b'\0')
    indices = [i for i, event in enumerate(events) if event.data == payload]
    require(len(indices) == 1, f'{name} needs one identifiable data block, got {indices}')
    i = indices[0]
    require(i + 2 < len(events), 'No complete save sequence in block trace')
    data, record, flush = events[i:i + 3]
    path = ('/notes/' + name).encode()
    require(len(record.data) == 4096 and record.data[:4] == b'HLOG' and
            record.data[152:].split(b'\0', 1)[0] == path and not flush.data and
            abs(record.offset - data.offset) >= 4096, 'Expected data, separate name record, flush')
    require(not i or not events[i - 1].data, 'Other writes in the same batch')
    print(name, ' '.join(e.label() for e in events), flush=True)
    return i


def schedules(data, record, flush):
    """Every prefix of this transaction, plus other legal pre-flush selections."""
    yield 'before', [], (OLD,)
    yield 'data', [data], (OLD,)
    yield 'both', [data, record], (OLD, NEW)
    yield 'flush', [data, record, flush], (NEW,)
    yield 'record-only', [record], (OLD,)
    yield 'partial-data', [record, Request(data.offset, data.data[:SECTOR])], (OLD,)
    yield 'partial-record', [data, Request(record.offset, record.data[:SECTOR])], (OLD,)
    # Sample individual sector persistence, with a fixed sequence for reproducibility.
    sectors = [Request(e.offset + i, e.data[i:i + SECTOR]) for e in (data, record)
               for i in range(0, len(e.data), SECTOR)]
    for seed in (7, 29, 53):
        rng = random.Random(seed)
        rng.shuffle(sectors)
        yield f'sectors-{seed}', sectors[:rng.randrange(1, len(sectors))], (OLD, NEW)


def check(guest, expected, retry=None):
    kept = guest.read('gkeep')
    saved = guest.read('gchange')
    other = guest.read('gretry')
    require(kept == KEEP, f'Lost or changed control file: {kept!r}')
    require(saved in expected, f'Wrong saved revision: {str(saved)[:48]!r}')
    require(other == retry, f'Wrong retry state: {str(other)[:48]!r}')
    sizes = {'gkeep': len(KEEP) + 1, 'gchange': len(saved) + 1}
    if retry is not None:
        sizes['gretry'] = len(retry) + 1
    require(guest.sizes() == sizes, 'Directory and file contents disagree')
    return saved


def interrupt(base, disk, trace, device, *, first=(), retry=None):
    """Stop a live save between its data request and its journal request."""
    replay(base, disk, first)
    name = 'gretry' if retry else 'gchange'
    payload = (NEW + '\n').encode().ljust(4096, b'\0')
    with boot(disk, trace=trace, device=device, slow_writes=True) as guest:
        if retry:
            check(guest, (OLD,))
        guest.send(f'write /notes/{name} ' + NEW)
        end = time.monotonic() + 20
        while payload not in trace.read_bytes():
            require(guest.proc.poll() is None and time.monotonic() < end,
                    'No data request during live save')
            time.sleep(.01)
        # Give the log writer time to finish its header within the 1 IOPS window.
        time.sleep(.05)
    delivered = requests(trace, disk.stat().st_size)
    require(delivered and delivered[-1].data == payload, 'Missed live interruption point')
    if retry:
        require(delivered == retry, 'Live retry differs from recorded cleanup and block reuse')
    with disk.open('rb') as f:
        f.seek(delivered[-1].offset)
        require(f.read(len(payload)) == payload, 'New data missing at interruption point')
    for _ in range(2):
        with boot(disk, device=device) as guest:
            check(guest, (OLD,))
    print('PASS live stop', name, 'after data, before journal, two cold reads', flush=True)


def stop_recovery(base, disk, trace, device, first, cleanup):
    """Stop the guest as soon as cleanup is visible, before starting any second save."""
    require(len(cleanup) == 2 and cleanup[0] == Request(first[-1].offset, bytes(4096))
            and not cleanup[1].data, 'Expected one rejected record to be cleared and flushed')
    replay(base, disk, first)
    with boot(disk, trace=trace, device=device, slow_writes=True, wait_console=False) as guest:
        end = time.monotonic() + 150
        # The file can grow before QEMU updates the count in its superblock.
        while True:
            raw = trace.read_bytes()
            if (len(raw) >= 2 * SECTOR + len(cleanup[0].data) and
                    struct.unpack_from('<Q', raw, 16)[0] >= 1):
                break
            require(guest.proc.poll() is None and time.monotonic() < end, 'Missing cleanup write')
            time.sleep(.005)
        time.sleep(.05)
    delivered = requests(trace, disk.stat().st_size)
    require(delivered and delivered == cleanup[:len(delivered)], 'Unexpected recovery trace')
    with disk.open('rb') as f:
        f.seek(cleanup[0].offset)
        require(f.read(4096) == cleanup[0].data, 'Cleanup did not reach the stopped disk')
    with boot(disk, device=device) as guest:
        check(guest, (OLD,))
    print('PASS live recovery stop after', ' '.join(e.label() for e in delivered), flush=True)


def run(image, root, device, only_live=False, recovery_stops=False):
    base, disk, trace = root / 'initial.img', root / 'work.img', root / 'writes'
    shutil.copyfile(image, base)
    prepare(base, device)
    with boot(base, device=device) as g:
        g.save('gkeep', KEEP)
        g.save('gchange', OLD)
        check(g, (OLD,))
    print('Seed saved on a disposable copy via desktop and console', flush=True)
    interrupt(base, disk, trace, device)
    if only_live:
        return
    shutil.copyfile(base, disk)
    with boot(disk, device=device, trace=trace) as g:
        # No intervening guest commands between the acknowledgement and stop.
        g.save('gchange', NEW)
    events = requests(trace, disk.stat().st_size)
    i = locate(events, 'gchange')
    # Check that an actual acknowledged save survives an abrupt VM stop.
    actual = digest(disk)
    replay(base, disk, events)
    require(digest(disk) == actual, 'Recorded writes do not reproduce the stopped guest disk')
    with boot(disk, device=device) as g:
        check(g, (NEW,))
    print('PASS stopped after acknowledgement, exact trace replay and cold read', flush=True)
    # A different name and the same contents, after the first record lost its data.
    # Freeze all on-disk work before the second data block, including recovery itself.
    first = events[:i] + [events[i + 1]]
    replay(base, disk, first)
    with boot(disk, device=device, trace=trace) as g:
        require(g.read('gchange') == OLD, 'Incomplete first save was accepted')
        g.save('gretry', NEW)
        check(g, (OLD,), NEW)
    retry = requests(trace, disk.stat().st_size)
    j = locate(retry, 'gretry')
    require(retry[j].offset == events[i].offset, 'No block reuse. Two-cut test inconclusive')
    actual = digest(disk)
    replay(base, disk, first + retry)
    require(digest(disk) == actual, 'Retry trace did not reproduce the stopped guest disk')
    if recovery_stops:
        stop_recovery(base, disk, trace, device, first, retry[:j])
        interrupt(base, disk, trace, device, first=first, retry=retry[:j + 1])
    # If the earlier record was merely ignored, it may now match the new data.
    cases = [('two-cuts', first + retry[:j + 1], (OLD,), None),
             ('retry-flushed', first + retry[:j + 3], (OLD,), NEW)]
    for n in range(1, j + 1):
        cases.append((f'recovery-{n}', first + retry[:n], (OLD,), None))
    for name, writes, expected in schedules(*events[i:i + 3]):
        cases.append((name, events[:i] + writes, expected, None))
    failed = []
    for name, writes, expected, other in cases:
        replay(base, disk, writes)
        try:
            with boot(disk, device=device) as g:
                result = check(g, expected, other)
            print('PASS', name, 'old' if result == OLD else 'new', flush=True)
        except (RuntimeError, TimeoutError) as error:
            print('FAIL', name, error, flush=True)
            failed.append(name)
    print(len(cases), 'cold recovery cases, failures:', failed, flush=True)
    require(not failed, 'One or more recovery checks failed')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path, help='Pristine live ISO (regular file, only read)')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--live-only', action='store_true', help='Skip modeled persistent subsets')
    mode.add_argument('--recovery-stops', action='store_true',
                      help='Also stop during startup cleanup and after a retry reuses the block')
    parser.add_argument('--device', choices=['virtio', 'nvme', 'ahci', 'usb'], default='virtio')
    args = parser.parse_args()
    require(args.image.is_file(), 'Supply a regular ISO file')
    before = digest(args.image)
    print(subprocess.check_output(['qemu-system-x86_64', '--version'], text=True).splitlines()[0])
    print(args.device, 'source SHA-256', before, flush=True)
    try:
        with tempfile.TemporaryDirectory(prefix='tb-power-') as tmp:
            run(args.image.resolve(), Path(tmp), args.device, args.live_only, args.recovery_stops)
    finally:
        require(digest(args.image) == before, 'Source image changed')
        print('Source image unchanged', flush=True)
