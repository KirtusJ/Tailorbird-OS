"""Exercise the desk's document reader using desktop Humboldt.

python3 tests/lattice.py HUMBOLDT [WORKSPACE.json ...]
Extra paths must be complete Lattice workspaces. Each is read without changes.
"""
import copy
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

OS = Path(__file__).resolve().parents[1]


def run(humboldt, workspaces=()):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for name in ('lattice', 'json', 'words'):
            shutil.copyfile(OS / 'lib' / (name + '.txt'), root / (name + '.txt'))
        shutil.copyfile(OS / 'tests/programs/lattice.txt', root / 'cases.txt')
        exe = root / 'cases.hb'
        subprocess.run([humboldt, 'make', root / 'cases.txt', '--output', exe], check=True)
        def check(doc, action='echo', reject=False):
            raw = json.dumps(doc, ensure_ascii=False).encode() if isinstance(doc, dict) else doc
            p = subprocess.run([humboldt, 'run', exe, '-', '=' + action, '--memory', '400000000',
                                '--steps', '50000000000'], input=raw, capture_output=True, timeout=45)
            if reject:
                assert p.returncode == 1 and p.stdout == b'rejected', (p.returncode, p.stderr, p.stdout[:60])
                return
            assert p.returncode == 0, (action, p.stderr)
            if action == 'echo':
                assert p.stdout == raw.strip()
            return json.loads(p.stdout)

        sample = check((OS / 'assets/first-light.json').read_bytes())
        result = check(sample, 'sample')
        assert result['generation'] == 2 and result['revisions'][:-1] == sample['revisions']
        assert result['revisions'][-1]['components'][0]['outcome'] == 'Revisit'
        assert result['revisions'][-1]['links'][0]['to'] == 'send'
        new = check(result, 'new')
        revised = check(new, 'revise')
        rolled = check(revised, 'select')
        fork = check(rolled, 'revise')
        assert fork['revisions'][-1]['parent'] == 1 and fork['revisions'][-1]['version'] == 4
        assert fork['revisions'][-1]['facts'] == sample['revisions'][0]['facts']
        unsettled = check(fork, 'toggle')
        baseline = check(unsettled, 'lock')
        assert baseline['locks'][-1]['heads']['room'] == 4
        assert baseline['locks'][-1]['unsettled'] == ['room']
        assert not check(baseline, 'toggle')['unsettled']
        check(baseline)
        for bad in [b'', b'{}', b'\xff', b'{"format":', b'[]', b'{"format":"lattice/v1"}']:
            check(bad, reject=True)
        for mutate in [
            lambda x: x.update(generation=-1),
            lambda x: x['revisions'][0].update(version=8),
            lambda x: x['revisions'][1]['links'][0].update(version=123),
            lambda x: x['revisions'][0].update(role='bad'),
            lambda x: x['revisions'][0].update(created='2026-02-30T12:00:00Z'),
            lambda x: x['heads'].update(missing=3),
            lambda x: x['locks'][0]['heads'].pop('room'),
            lambda x: x['revisions'][1]['links'].append(x['revisions'][1]['links'][0]),
            lambda x: x['revisions'][0].update(title=''),
            lambda x: x.update(unsettled=['room', 'room']),
        ]:
            doc = copy.deepcopy(sample)
            mutate(doc)
            check(doc, reject=True)
        print('PASS First Light, exact walks, assessment, append, rollback, fork, selection, baseline and 16 rejections')
        for path in workspaces:
            doc = check(Path(path).read_bytes())
            print(f"PASS {path} ({len(doc['heads'])} records, {len(doc['revisions'])} revisions)")


if __name__ == '__main__':
    run(os.path.abspath(sys.argv[1]), sys.argv[2:])
