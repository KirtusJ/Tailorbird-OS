#!/usr/bin/env python3
"""Exercise the production Shop worker, registry, launch decision and launch options on Linux.

Run python3 tests/shop_service.py ./hall.humboldt after tools/make.sh.
Add --mutations to check that the tests detect deliberately seeded faults.
The OS boundary below uses ordinary temporary files. Folders already exist.
Remove is recorded and refused. Starting a program records its options only.
Use tests/shop.py for the actual kernel, windows, deletion and reboot.
"""
import argparse
from contextlib import redirect_stdout
import hashlib
import io
import json
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def replace(path, old, new):
    text = path.read_text()
    assert text.count(old) == 1, old
    path.write_text(text.replace(old, new))


# Each variant changes one expression in a temporary copy. A stale substitution,
# compiler error or runtime stop fails the suite instead of counting as a detection.
FAULTS = {
    'skip storage forecast': ('worker.txt', 'not same and not fits(f, b, next)', '0'),
    'report failed deletion as successful': (
        'worker.txt', 'not discard(join("/packages/", name))', 'discard(join("/packages/", name)) < 0'),
    'skip installed payload comparison': (
        'probe.txt', 'line != row or not shop_complete(shop_folder(name, v), b)', 'line != row'),
    'publish over a changed registry': ('worker.txt', 'current != was or ', ''),
    'write a readable but malformed registry': (
        'worker.txt', 'kind(shop_published(index, l)) != 2', 'kind(l) != 2'),
    'treat a failed read as an empty registry': (
        'shop.txt', 'if kind(l) != 2 or len(l) != get8(a, 1) { return nil }',
        'if kind(l) != 2 or len(l) != get8(a, 1) { return "" }'),
    'check size alone': ('shop.txt', 'shop_hex(sha256(b)) != shop_text(d, "sha256")', '0'),
    'remove saved data instead of the app': (
        'worker.txt', 'discard(shop_folder(name, v))', 'discard(shop_folder(name, "files"))'),
    'allow a missing boot program': (
        'shop.txt', 'kind(host(5, 12, join("shop_", name), 2)) != 1',
        'kind(host(5, 12, join("shop_", name), 2)) == 2'),
}


# Only file, image, IPC and process primitives are substituted. Use the same
# SHA function as the OS and the actual generated catalogue, manifests and files.
BOUNDARY = r"""
fn fixture_read(name) {
    if name == "/packages/list" and kind(read("fail-read")) == 2 { return nil }
    return read(name[1 : len(name)])
}
fn fixture_write(name, b) {
    fail = read("fail-write")
    if kind(fail) == 2 and fail == name { return nil }
    if name == "/packages/tally/1.0/package.json" and kind(read("race")) == 2 {
        write("packages/list", "somebody else's change")
    }
    return write(name[1 : len(name)], b)
}
fn fixture_ask(to, a, b, c) {
    if to == SHOP | SHOP_STEP << 8 { return 1 }
    if to == FILES | SPACE << 8 {
        o = bytes(17)
        set8(o, 8, number(read("free")))
        o[16] = number(read("disk"))
        return o
    }
    if to == FILES | LIST << 8 {
        if a != "/packages" or kind(read("fail-directory")) == 2 { return nil }
        if kind(read("packages/list")) != 2 { return "" }
        line = bytes(23)
        set2(line, 0, 4)
        line[2] = A_FILE
        paste(line, 19, "list")
        return line
    }
    if to == FILES | FACTS << 8 {
        if kind(read("fail-facts")) == 2 { return nil }
        if a == "/packages" { o = bytes(17) o[0] = A_FOLDER return o }
        d = read(a[1 : len(a)])
        if kind(d) != 2 { return nil }
        o = bytes(17)
        o[0] = A_FILE
        set8(o, 1, len(d))
        return o
    }
    if to == FILES | FOLDER << 8 { return 1 }
    if to == FILES | REMOVE << 8 { write("delete-request", a) return nil }
    return nil
}
fn fixture_part(n) {
    if kind(read(join("shop_", n))) != 2 { return nil }
    return 1
}
fn fixture_begin(p, o) {
    write("launch", join(p, "\0", o))
    return 513
}
"""
PROBE = r"""
fn main(mode, name) {
    if mode == "space" { return shop_space(shop_entry(shop_catalog(), name)) }
    if mode == "list" {
        l = shop_published(shop_catalog(), shop_raw())
        if kind(l) != 2 { return "UNAVAILABLE" }
        return l
    }
    if mode == "field" { return join("[", shop_field(name, 3), "]") }
    s = list(7)
    s[S_INDEX] = shop_catalog()
    s[S_ROOMS] = bytes(64 * 8)
    return run_app(s, name)
}
"""


def prepare(d, fault=None):
    for source in (ROOT / 'lib').glob('*.txt'):
        shutil.copy(source, d)
    for src, name in [('shopper', 'worker'), ('shop', 'probe')]:
        shutil.copy(ROOT / f'programs/{src}.txt', d / (name + '.txt'))
    if fault:
        file, original, changed = fault
        replace(d / file, original, changed)
    shutil.copytree(ROOT / 'store', d / 'store')
    (d / 'disk').write_text('1')
    (d / 'free').write_text('8388608')
    index = json.loads((d / 'store/index.json').read_text())
    assert {p['name'] for p in index['packages']} >= {'focus', 'convert', 'tally'}
    for package in index['packages']:
        name = package['name']
        for sub in ('files', package['version']):
            (d / 'packages' / name / sub).mkdir(parents=True)
        (d / ('shop_' + name)).touch()
    replace(d / 'shop.txt', 'host(5, 12, path, 0)', 'read(path)')
    replace(d / 'shop.txt', 'host(5, 12, join("shop_", name), 2)', 'fixture_part(name)')
    replace(d / 'shop.txt', 'l = read(SHOP_LIST)', 'l = fixture_read(SHOP_LIST)')
    replace(d / 'shop.txt', 'd = read(path)', 'd = fixture_read(path)')
    replace(d / 'files.txt', 'kind(write(name, b))', 'kind(fixture_write(name, b))')
    replace(d / 'os.txt', 'host(5, 1 | to << 8, a, b, c)', 'fixture_ask(to, a, b, c)')
    replace(d / 'os.txt', 'host(5, 11)', 'bytes(16384)')
    replace(d / 'os.txt', 'host(5, 7, p, nil, o)', 'fixture_begin(p, o)')
    replace(d / 'stall.txt', 'host(5, 27, o)', '259')
    for name in ('worker', 'probe'):
        path = d / (name + '.txt')
        path.write_text(path.read_text() + BOUNDARY)
        if name == 'probe':
            replace(path, 'fn main()', 'fn daemon()')
            replace(path, 'host(5, 36, id)', 'bytes(256)')
            path.write_text(path.read_text() + PROBE)
        subprocess.run([HALL, 'make', path.name, name + '.hb'], cwd=d, check=True,
                       stdout=subprocess.DEVNULL)


def test(d):
    def run(which, *args):
        r = subprocess.run([HALL, 'run', which + '.hb', *('=' + a for a in args),
                            '--read', '.', '--write', '.', '--allow', 'functions', '--allow', 'time'],
                           cwd=d, stdout=subprocess.PIPE, check=True)
        return r.stdout.decode()

    for name in ('tally', 'convert', 'focus'):
        required = 4  # one new block to publish the registry
        for file in ('main.txt', 'package.json', 'app.icon'):
            size = (ROOT / 'store' / name / file).stat().st_size
            required += 4 * ((size + 4095) // 4096)
        actual = run('probe', 'space', name).strip()
        assert actual == f'{required} KiB for a fresh install', (name, actual, required)
    print('PASS displayed install space includes per-file block rounding and the registry')

    def operation(task, success):
        text = run('worker', task)
        assert text and text.startswith('+') == success, (task, text)
        return text

    def opens(name, success):
        if launch.exists():
            launch.unlink()
        result = run('probe', 'run', name)
        assert (result.strip() == '513') == success and launch.exists() == success, (name, result)
        if success:
            program, opts = launch.read_bytes().split(b'\0', 1)
            assert program == ('shop_' + name).encode()
            rights, memory = struct.unpack_from('<QQ', opts)
            assert rights == 0x163f and memory == 64 << 20, (rights, memory)
            own = ('/packages/' + name + '/files').encode()
            assert opts[64:128].rstrip(b'\0') == opts[128:192].rstrip(b'\0') == own
            assert struct.unpack_from('<Q', opts, 232)[0] == 3

    launch = d / 'launch'
    removed = d / 'delete-request'
    registry = d / 'packages/list'
    count = d / 'packages/tally/files/count.txt'
    tally = d / 'packages/tally/1.0'
    assert run('probe', 'field', 'short') == '[]'
    assert run('probe', 'list') == ''
    opens('tally', False)
    for task in ('add list', 'erase index', 'remove ../x', 'add X', 'look', 'add missing'):
        operation(task, False)
    assert not removed.exists() and not registry.exists()
    print('PASS missing fields, invalid requests and launch before installation')

    operation('add focus', True)
    prior = registry.read_bytes()
    for broken in (prior[:-1], prior * 2, b'incomplete\n', prior + b'\n',
                   prior.replace(b'|Focus|', b'|Other|'), prior.replace(b'focus|', b'unknown|'),
                   prior.replace(b'|1.0|', b'|files|')):
        registry.write_bytes(broken)
        assert run('probe', 'list') == 'UNAVAILABLE'
        opens('focus', False)
        for task in ('add tally', 'remove focus', 'erase focus'):
            operation(task, False)
            assert registry.read_bytes() == broken and not removed.exists()
            assert not list(tally.iterdir())
    registry.write_bytes(prior)
    print('PASS malformed registries block launch, install, remove and erase without changing bytes')
    for flag in ('fail-directory', 'fail-facts'):
        (d / flag).touch()
        assert run('probe', 'list') == 'UNAVAILABLE'
        operation('add tally', False)
        assert registry.read_bytes() == prior and not list(tally.iterdir())
        (d / flag).unlink()
    free = d / 'free'
    free.write_text('12288')
    operation('add tally', False)
    assert registry.read_bytes() == prior and not list(tally.iterdir())
    free.write_text('8388608')
    print('PASS directory and metadata errors, 12 KiB preflight leaves no payload')
    for target in ('tally/1.0/main.txt', 'tally/1.0/app.icon', 'tally/1.0/package.json', 'list'):
        (d / 'fail-write').write_text('/packages/' + target)
        operation('add tally', False)
        assert registry.read_bytes() == prior and not removed.exists()
        opens('tally', False)
        opens('focus', True)
    (d / 'fail-write').unlink()
    # A previously staged, byte-identical payload needs only the list block.
    free.write_text('4096')
    operation('add tally', True)
    opens('tally', True)
    registry.write_bytes(prior)
    free.write_text('8388608')
    (d / 'fail-read').touch()
    operation('add tally', False)
    assert run('probe', 'list') == 'UNAVAILABLE'
    assert registry.read_bytes() == prior
    (d / 'fail-read').unlink()
    (tally / 'package.json').unlink()
    (d / 'race').touch()
    operation('add tally', False)
    assert registry.read_bytes() == b"somebody else's change"
    (d / 'race').unlink()
    registry.write_bytes(prior)
    print('PASS all four write failures and unreadable registry preserve the active list')

    for name in ('tally', 'convert'):
        operation('add ' + name, True)
        opens(name, True)
    wanted = registry.read_bytes()
    count.write_bytes(b'731')
    free.write_text('0')
    for verb in ('remove', 'erase'):
        assert 'Free 4 KiB' in operation(verb + ' tally', False)
        assert registry.read_bytes() == wanted and count.read_bytes() == b'731' and not removed.exists()
    free.write_text('8388608')
    print('PASS full-disk removal explains the list block and preserves app data')
    operation('add tally', True)
    assert registry.read_bytes() == wanted and not removed.exists()
    for filename in ('main.txt', 'app.icon', 'package.json'):
        path = tally / filename
        path.write_bytes(b'partial copy')
        opens('tally', False)
        operation('add tally', True)
        assert path.read_bytes() == (d / 'store/tally' / filename).read_bytes()
        opens('tally', True)
    assert count.read_bytes() == b'731' and not removed.exists()
    print('PASS all three apps, scoped launch options, idempotent reinstall and repair')

    clean = registry.read_bytes()
    registry.write_bytes(clean.replace(b'|Tally|app|', b'|Different|app|'))
    assert run('probe', 'list') == 'UNAVAILABLE'
    opens('tally', False)
    operation('add tally', False)
    assert count.read_bytes() == b'731' and not removed.exists()
    registry.write_bytes(clean)
    opens('tally', True)
    print('PASS disk labels cannot set display names or authorize launches')

    manifest = d / 'store/tally/package.json'
    catalog = d / 'store/index.json'
    original = manifest.read_bytes()
    original_index = catalog.read_bytes()
    part = d / 'shop_tally'
    part.unlink()
    operation('add tally', False)
    opens('tally', False)
    part.touch()
    # Keep the length unchanged, so a size check alone cannot pass these cases.
    for payload in (manifest, d / 'store/tally/main.txt', d / 'store/tally/app.icon'):
        saved = payload.read_bytes()
        payload.write_bytes(saved[:-1] + bytes([saved[-1] ^ 1]))
        operation('add tally', False)
        opens('tally', False)
        payload.write_bytes(saved)
    print('PASS missing image program and same-size changes to all three bundled files')
    manifest.write_bytes(original + b' ')
    operation('add tally', False)
    for field, value in [('rights', 'files'), ('version', 'files'), ('program', '../other')]:
        pkg = json.loads(original)
        pkg[field] = value
        changed = json.dumps(pkg).encode()
        manifest.write_bytes(changed)
        index = json.loads(original_index)
        row = next(p for p in index['packages'] if p['name'] == 'tally')
        row[field] = value
        row['package'] = {'size': len(changed), 'sha256': hashlib.sha256(changed).hexdigest()}
        catalog.write_text(json.dumps(index))
        operation('add tally', False)
        opens('tally', False)
    manifest.write_bytes(original)
    catalog.write_bytes(original_index)
    assert not removed.exists() and count.read_bytes() == b'731'
    opens('tally', True)
    print('PASS mismatched receipts and unsupported rights, version or program are refused')

    (d / 'disk').write_text('0')
    assert 'session only' in operation('add focus', True)
    (d / 'disk').write_text('1')
    (d / 'fail-write').write_text('/packages/list')
    operation('erase tally', False)
    assert not removed.exists() and count.read_bytes() == b'731'
    opens('tally', True)
    (d / 'fail-write').unlink()
    operation('remove tally', True)
    assert removed.read_text() == '/packages/tally/1.0' and count.read_bytes() == b'731'
    opens('tally', False)
    removed.unlink()
    operation('add tally', True)
    text = operation('erase tally', False)
    assert 'Could not confirm' in text and removed.read_text() == '/packages/tally'
    assert count.read_bytes() == b'731'
    opens('tally', False)
    print('PASS temporary storage warning, failed deactivation and explicit cleanup refusal')


def mutations():
    missed = []
    for label, fault in FAULTS.items():
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            prepare(base, fault)
            try:
                with redirect_stdout(io.StringIO()):
                    test(base)
            except AssertionError:
                print('DETECTED', label)
            else:
                missed.append(label)
                print('MISSED', label)
    if missed:
        raise SystemExit(f'{len(missed)} undetected faults')
    print(f'{len(FAULTS)} of {len(FAULTS)} seeded faults detected')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O so test assertions are active.')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('hall', type=Path, nargs='?', default=ROOT / 'hall.humboldt')
    parser.add_argument('--mutations', action='store_true', help='check the tests against known faults')
    args = parser.parse_args()
    HALL = args.hall.resolve()
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        prepare(base)
        test(base)
    if args.mutations:
        mutations()
