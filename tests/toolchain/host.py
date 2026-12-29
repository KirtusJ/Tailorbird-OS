#!/usr/bin/env python3
"""After tools/make.sh, compare the guest bridge with native Canary and Python.

python3 tests/toolchain/host.py
"""
import argparse
from hashlib import sha256
import operator
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
MASK = (1 << 64) - 1


def expect(value, message):
    if not value:
        raise AssertionError(message)


def run(args, cwd, status=0):
    result = subprocess.run(args, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=90)
    expect(result.returncode == status,
           (result.args[:5], result.returncode, result.stdout[:180], result.stderr[:180]))
    return result.stdout


def cases(hall, canary, work):
    for name in ('canary_tools.txt', 'canary_scalar.txt', 'sha.txt'):
        shutil.copyfile(ROOT / 'lib' / name, work / name)
    shutil.copyfile(ROOT / 'tests/toolchain/bridge.txt', work / 'bridge.txt')
    shutil.copyfile(ROOT / 'tools/canary.pack', work / 'pack')
    shutil.copyfile(ROOT / 'tools/twice.txt', work / 'twice.txt')

    def bridge(mode, file, *words, status=0, pack='pack'):
        (work / 'args').write_bytes(b''.join(str(x).encode('ascii') + b'\0' for x in words))
        return run([hall, 'run', 'bridge.txt', '=' + mode, file, pack, 'args', '--read', '.',
                    '--allow', 'programs', '--allow', 'functions', '--memory', '268435456',
                    '--steps', '34000000000'], work, status)

    def native(*args, status=0):
        return run([canary, *map(str, args)], work, status)

    def compile_both(name):
        code = bridge('make', name + '.txt')
        native('make', name + '.txt', '-o', 'reference')
        expect(code.startswith(b'CN02\x01') and code == (work / 'reference').read_bytes(),
               'Compiled bytes differ')
        path = name + '.canary'
        (work / path).write_bytes(code)
        for command in ('check', 'show'):
            expect(bridge(command, path) == native(command, path), command + ' differs')
        expect(bridge('inspect', name + '.txt') == native('show', path), 'inspect differs')
        return path

    shutil.copyfile(ROOT / 'tests/toolchain/eh02.txt', work / 'eh02.txt')
    shutil.copyfile(ROOT / 'tools/hello.txt', work / 'hello.txt')

    def emperor(action, file, status=0):
        return run([hall, 'run', 'eh02.txt', '=' + action, file, '--read', '.',
                    '--allow', 'programs', '--allow', 'functions', '--steps', '34000000000'], work, status)

    run([hall, 'code', 'hello.txt', 'hello.eh02'], work)
    run([hall, 'make', 'hello.txt', 'hello.hb'], work)
    translation = (work / 'hello.eh02').read_bytes()
    expect(translation and emperor('code', 'hello.txt') == emperor('code', 'hello.hb') == translation,
           'EH02 translation differs')
    expect(emperor('check', 'hello.eh02') == b'EH02 accepted\n', 'Receiver did not accept EH02')
    emperor('check', 'hello.txt', status=1)
    print('Identical EH02 from source and HB03, plain text refused', sha256(translation).hexdigest())

    twice = compile_both('twice')
    print('Identical CN02, check, inspect and show', sha256((work / twice).read_bytes()).hexdigest())
    expect(bridge('page', 'args') == native('page'), 'Reference page differs')
    expect(b'8323199' in bridge('demo', 'args'), 'Canary hall result differs')
    for n in (0, 21, (1 << 63) - 1, MASK):
        value = bridge('call', twice, 'twice', n)
        expect(value == native('call', twice, 'twice', n) == f'{(2*n) & MASK}\n'.encode(), n)
    print('Native hall sample and four doubling cases passed')

    ops = [('+', operator.add), ('-', operator.sub), ('*', operator.mul),
           ('&', operator.and_), ('|', operator.or_), ('^', operator.xor),
           ('<<', operator.lshift), ('>>', operator.rshift)]
    rows = []
    for i, (op, _) in enumerate(ops):
        other = '7' if i >= 6 else 'b'
        rows.append(f'fn calc{i}(a, b) -> u64\n    y = a {op} {other}\n    return y\n')
    (work / 'math.txt').write_text(''.join(rows))
    math = compile_both('math')
    for i, (_, operation) in enumerate(ops):
        for a, b in ((0, 1), (42, 9), (MASK, 13), (1 << 63, MASK)):
            want = operation(a, 7 if i >= 6 else b) & MASK
            result = bridge('call', math, f'calc{i}', a, b)
            expect(result == native('call', math, f'calc{i}', a, b) == f'{want}\n'.encode(),
                   (i, a, b, result, want))
    print('32 additional arithmetic results agree with native Canary and Python')

    def refuse(mode, file, *words, pack='pack'):
        out = bridge(mode, file, *words, status=1, pack=pack)
        expect(out and not out.startswith((b'CN02', b'accepted')), 'Missing refusal')
        return out

    for words in [('twice',), ('twice', '-1'), ('twice', MASK + 1), ('unknown', 1), ('twice', 1, 2)]:
        refuse('call', twice, *words)
    # An accepted result is not a promise that the guest implements every calling convention.
    (work / 'narrow.txt').write_text('fn narrow(a: u32) -> u32\n    return a\n')
    narrow = compile_both('narrow')
    refuse('call', narrow, 'narrow', 7)
    (work / 'invalid.txt').write_text('fn incomplete(\n')
    refuse('make', 'invalid.txt')
    (work / 'claim.txt').write_text('fn one() -> u64 gives result == 1\n    return 2\n')
    refuse('make', 'claim.txt')
    native('make', 'claim.txt', status=1)
    refuse('check', 'invalid.txt')
    (work / 'truncated').write_bytes((work / twice).read_bytes()[:-1])
    refuse('show', 'truncated')
    refuse('call', 'truncated', 'twice', 21)
    refuse('make', 'twice.txt', pack='invalid.txt')
    print('12 refusal cases passed, including an unsupported contract and a false postcondition')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--hall', type=Path, default=ROOT / 'hall.humboldt')
    parser.add_argument('--canary', type=Path, default=ROOT / 'canary.made')
    args = parser.parse_args()
    run([sys.executable, ROOT / 'tools/canary_pack.py', args.canary.resolve()], ROOT)
    with tempfile.TemporaryDirectory(prefix='canary-check-') as tmp:
        cases(args.hall.resolve(), args.canary.resolve(), Path(tmp))
