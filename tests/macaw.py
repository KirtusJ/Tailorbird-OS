#!/usr/bin/env python3
"""python3 tests/macaw.py ./hall.humboldt
Host tests for the shipped editor and desktop recovery functions. The fixture
simulates messages and write faults, using real codecs and local files. Run the unmodified windows separately in QEMU.
"""
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
CASES = ('save flat export refused short command paste reject denied busy unreadable wrap cancel corrupt '
         'conflict undo unnamed restore dismiss wrong changed mismatch').split()


def run(humboldt, work, *args):
    p = subprocess.run([humboldt, *args], cwd=work, capture_output=True, timeout=90)
    if p.returncode:
        raise RuntimeError(f'{args!r}\n{p.stdout!r}\n{p.stderr!r}')


def fixture(humboldt, work, source, test):
    # Only replace the entry point, platform requests, and IO fault hook.
    text = (ROOT / source).read_text().replace('fn main(', 'fn application_main(')
    if test == 'macaw':
        text = re.sub(r'\bask\(', 'test_ask(', text)
        assert text.count('r = write(f, b)') == 1
        text = text.replace('r = write(f, b)', 'r = test_write(f, b)')
    else:
        # The complete desktop plus this fixture can exceed the Humboldt
        # literal limit. Compile just its original lookup and recovery code.
        parts = ['use os, desk, files, words']
        for key in ('D_APPS', 'D_KIDS', 'D_MACAW'):
            parts.append(re.search(r'^const ' + key + r' = .*$', text, re.M)[0])
        for name in ('app', 'piece_of', 'kept_by', 'macaw_read', 'macaw_kept', 'macaw_path'):
            parts.append(re.search(r'^fn ' + name + r'\(.*?(?=^fn |\Z)', text, re.M | re.S)[0])
        text = '\n'.join(parts).replace('/settings/kept/', '')
        text = text.replace('ask(FILES | FACTS << 8, n, nil, nil)', 'test_facts(n)')
    text += '\n' + (ROOT / 'tests/programs' / (test + '.txt')).read_text()
    (work / 'fixture.txt').write_text(text)
    run(humboldt, work, 'make', 'fixture.txt', '--output', 'fixture.hb')


def main():
    humboldt = str(Path(sys.argv[1]).resolve())
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        for lib in (ROOT / 'lib').glob('*.txt'):
            shutil.copy(lib, work)
        for source, test, cases in [('macaw/macaw.txt', 'macaw', CASES),
                                    ('programs/desk.txt', 'macaw_slots', ['slots'])]:
            fixture(humboldt, work, source, test)
            for case in cases:
                d = work / case
                d.mkdir()
                arg = [] if case == 'slots' else ['=' + case]
                run(humboldt, d, 'run', '../fixture.hb', *arg, '--read', '.', '--write', '.',
                    '--allow', 'functions', '--allow', 'log', '--allow', 'time',
                    '--memory', '380000000', '--steps', '50000000000')
                if case == 'save':
                    with zipfile.ZipFile(d / 'x.ora') as archive:
                        assert archive.testzip() is None
                        assert archive.read('mimetype') == b'image/openraster'
                        layers = ElementTree.fromstring(archive.read('stack.xml')).findall('.//layer')
                        assert len(layers) == 2
                        for layer in layers:
                            assert archive.read(layer.attrib['src']).startswith(b'\x89PNG\r\n\x1a\n')
                if case == 'flat':
                    assert not (d / 'flat.png').exists()
                if case == 'export':
                    assert (d / 'image.png').read_bytes().startswith(b'\x89PNG\r\n\x1a\n')
                print('PASS', case)


if __name__ == '__main__':
    main()
