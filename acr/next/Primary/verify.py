"""Offline check of the closing Lattice handoffs and their named files."""
import hashlib
import json
from pathlib import Path
import sys

home = Path(__file__).resolve().parent
sys.path.insert(0, str(Path(sys.argv[1]).resolve(strict=True)))
from core import bird, document, handoff, query, workspace


def require(test, message):
    if not test:
        raise ValueError(message)


def validate(folder, stem, key, packet, sheet):
    doc = document.validate(document.loads((folder / (stem + '.workspace.json')).read_bytes()))
    proof = document.loads((folder / packet).read_bytes())
    handoff.check_packet(proof, against=doc)
    require(not proof['warnings'], 'Review unresolved Lattice warnings')
    require(query.packet(workspace.RevisionView(doc), key) == proof, 'Packet differs')
    require(bird.sheet(doc, key) == (folder / sheet).read_bytes(), 'Sheet differs')
    print(stem, doc['generation'], key, doc['heads'][key], document.digest(doc))
    return doc


g = validate(home.parent / 'G', 'G', 'review', 'G.packet.json', 'G.bird.txt')
require(document.digest(g) == json.loads((home / 'receipts/g-review.json').read_bytes())['workspace'], 'G changed')
w = validate(home, 'Primary', 'decision', 'Decision.packet.json', 'Decision.bird')
n = 0
for row in w['revisions']:
    if row['id'] in ('base', 'scope', 'accept', 'decision'):
        continue
    for name, expected in row['facts'].items():
        path = home / ('harness/' + name + '.txt' if row['id'] == 'models' else name)
        require(path.resolve().is_relative_to(home.parent.resolve()), 'Outside the review folder')
        require(hashlib.sha256(path.read_bytes()).hexdigest() == expected, 'Check ' + str(path))
        n += 1
require(n >= 20, 'Incomplete review')
print(n, 'named evidence files match recorded hashes')
