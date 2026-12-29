"""Append specific reviewed events to the Primary workspace and verify its exports."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

here = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("stack", type=Path)
parser.add_argument("--append", type=Path)
parser.add_argument("--expect", type=int)
parser.add_argument("--lock")
args = parser.parse_args()
sys.path.insert(0, str(args.stack.resolve(strict=True)))
from core import bird, document, handoff, query, workspace

path = here / "Primary.workspace.json"
author = "Director Codex Primary"


def change(key, title, body, links=(), facts=None):
    return dict(op="create", id=key, title=title, body=body, author=author,
                links=[dict(to=k, propagate=True) for k in links], facts=facts or {})


def write(name, data):
    target = here / name
    tmp = target.with_suffix(target.suffix + ".tmp")
    tmp.write_bytes(data)
    tmp.replace(target)


if path.exists():
    d = document.validate(document.loads(path.read_bytes()))
else:
    d = document.blank("Tailorbird / next baseline / Primary")
    events = [
        change("base", "Accepted main", "One experimental 2.0.0 baseline. Keep new work on fresh branches.",
               facts={"commit": "c93619dda8752b6dc73356e0621f72eb861a9380"}),
        change("scope", "Requested work", "Develop repository-backed Shop and finish remaining handoffs for the next session.", ["base"]),
        change("models", "Two model critiques", "Keep an independent verification reference. Interrupt the transfer and check retained work.",
               ["scope"], {p.stem: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((here / "harness").glob("n1*"))}),
        change("accept", "Evidence needed", "Distinguish network, package, publication, isolated launch and offline restart. Check account boundaries.", ["scope", "models"]),
        change("decision", "Working conclusion", "Implementation and guest evidence pending. Main stays unchanged.", ["accept"]),
        dict(op="lock", name="Opening")
    ]
    d = workspace.apply(d, events, 0)[0]
if args.append or args.lock:
    if args.expect != d["generation"]:
        sys.exit("Use --expect with the exact starting generation.")
    changes = json.loads(args.append.read_text("utf-8-sig")) if args.append else []
    if args.lock:
        changes.append(dict(op="lock", name=args.lock))
    d = workspace.apply(d, changes, args.expect)[0]
raw = document.encoded(d)
d = document.validate(document.loads(raw))
packet = query.packet(workspace.RevisionView(d), "decision")
handoff.check_packet(packet, against=d)
sheet = bird.sheet(d, "decision")
graph = workspace.View(d).graph("decision")
if any(r["cycle"] for r in graph["nodes"]):
    sys.exit("Circular evidence")
stale = {r["id"]: r["risk"] for r in graph["nodes"] if r["risk"]}
impact = dict(generation=d["generation"], digest=document.digest(d), stale=stale, graph=graph)
write(path.name, raw)
write("Decision.packet.json", document.encoded(packet))
write("Decision.bird", sheet)
write("impact.json", (json.dumps(impact, indent=2) + "\n").encode())
print(d["generation"], document.digest(d), stale)
