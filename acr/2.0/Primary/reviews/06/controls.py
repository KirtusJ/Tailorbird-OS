"""Negative controls for the read-only director cross-check. Only disposable copies are changed."""
from copy import deepcopy
from pathlib import Path
import json
import sys
import subprocess
import tempfile

root, stack = map(Path, sys.argv[1:])
sys.path.insert(0, str(stack.resolve()))
from core import document
checker = Path(__file__).with_name("check_payloads.py")
exports = root / "acr" / "2.0"
src, item = next((d, p) for d in sorted(exports.rglob("*workspace.json"))
                 for p in sorted(d.parent.glob("*packet.json"))
                 if document.loads(p.read_bytes())["generation"] == document.loads(d.read_bytes())["generation"])
workspace = document.loads(src.read_bytes())
packet = document.loads(item.read_bytes())
with tempfile.TemporaryDirectory() as td:
    dest = Path(td) / "acr" / "2.0" / "Demo"
    dest.mkdir(parents=True)
    def run(label, ws, obj, status, exit_code):
        (dest / "workspace.json").write_bytes(document.encoded(ws))
        (dest / "case.packet.json").write_bytes(document.encoded(obj))
        c = subprocess.run([sys.executable, "-IB", str(checker), td, str(stack)], capture_output=True, timeout=30)
        r = json.loads(c.stdout)
        assert c.returncode == exit_code, (label, c.stderr, r)
        assert sorted(i["status"] for i in r["files"]) == sorted(status), (label, r)
        print(label, "passed", status)
    run("original", workspace, packet, ["matched", "valid"], 0)
    wrong = deepcopy(packet)
    wrong["output"]["body"] += " synthetic change"
    run("bad checksum", workspace, wrong, ["error", "valid"], 1)
    wrong["sha256"] = document.digest({k:v for k,v in wrong.items() if k != "sha256"})
    run("coherent packet differing from source", workspace, wrong, ["error", "valid"], 1)
    broken = deepcopy(workspace)
    broken["heads"][next(iter(broken["heads"]))] = 499
    run("bad workspace head", broken, packet, ["error", "internal only"], 1)
    later = deepcopy(workspace)
    later["generation"] += 1
    run("different generation", later, packet, ["valid", "internal only"], 0)
