"""Read-only, offline Lattice cross-check. Usage: python -IB check_payloads.py OS_ROOT TRUSTED_LATTICE_STACK"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("os_root", type=Path)
    cli.add_argument("stack", type=Path)
    args = cli.parse_args()
    base = args.os_root.resolve() / "acr" / "2.0"
    if not base.is_dir():
        cli.error("OS root must contain acr/2.0")
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(args.stack.resolve(strict=True)))
    from core import document, workspace, handoff, bird

    rows, docs, packets, sheets = [], [], [], []
    def record_error(row, exc):
        row.update(status="error", reason=str(exc), field=getattr(exc, "field", ""))

    for path in sorted(base.rglob("*")):
        name = path.name.lower()
        if not path.is_file() or path.suffix.lower() not in {".json", ".bird", ".txt", ".lattice"}:
            continue
        with path.open("rb") as f:
            first = f.read(12)
        sheet = first.startswith(b"LATTICE/1")
        if not sheet and path.suffix.lower() not in {".json", ".lattice"}:
            continue
        raw = path.read_bytes()
        row = dict(file=path.relative_to(base).as_posix(), sha256=sha256(raw).hexdigest())
        lane = row["file"].split("/")[0]
        try:
            if sheet:
                row.update(kind="bird")
                sheets.append((lane, row, raw.replace(b"\r\n", b"\n")))
            else:
                obj = document.loads(raw, limit=handoff.MAX_PACKET)
                fmt = obj.get("format") if isinstance(obj, dict) else None
                if fmt == document.FORMAT or name.endswith(("workspace.json", ".lattice")):
                    row.update(kind="workspace")
                    d = document.validate(obj)
                    graph = workspace.View(d).graph()
                    row.update(status="valid", workspace=d["name"], generation=d["generation"],
                               snapshot=document.digest(d), revisions=len(d["revisions"]),
                               risk={n["id"]: n["risk"] for n in graph["nodes"] if n["risk"]},
                               cycles=[n["id"] for n in graph["nodes"] if n["cycle"]],
                               unsettled=d["unsettled"])
                    docs.append((lane, row, d))
                elif fmt == "lattice/packet/v1" or name.endswith("packet.json"):
                    row.update(kind="packet", receipt=handoff.check_packet(obj))
                    packets.append((lane, row, obj))
                else:
                    continue
        except (ValueError, RuntimeError) as exc:
            if not name.endswith(("workspace.json", "packet.json", ".lattice")) and "kind" not in row:
                continue
            record_error(row, exc)
        rows.append(row)

    for lane, row, obj in packets:
        same = [(r, d) for k, r, d in docs if k == lane and d["name"] == obj["workspace"]]
        eligible = [(r, d) for r, d in same if d["generation"] == obj["generation"]]
        if len(eligible) != 1:
            row.update(status="internal only", reason="No unique matching source by director, name and generation",
                       available_generations=[d["generation"] for r, d in same])
            continue
        r, d = eligible[0]
        row["source"] = r["file"]
        try:
            row.update(status="matched", receipt=handoff.check_packet(obj, against=d))
        except (ValueError, RuntimeError) as exc:
            record_error(row, exc)

    for lane, row, raw in sheets:
        try:
            fields = raw.decode().splitlines()
            snapshot, output = fields[1], fields[3].split("@")[0]
            eligible = [(r, d) for k, r, d in docs if k == lane and r["snapshot"] == snapshot]
            row.update(snapshot=snapshot, output=output)
            if len(eligible) != 1:
                row.update(status="uncompared", reason="No unique matching source snapshot")
                continue
            r, d = eligible[0]
            row["source"] = r["file"]
            for lock in [None] + [item["name"] for item in d["locks"]]:
                try:
                    if bird.sheet(d, output, lock) == raw:
                        row.update(status="matched", lock=lock)
                        break
                except document.Fault:
                    continue
            else:
                row.update(status="error", reason="Sheet differs from all source projections")
        except (ValueError, RuntimeError, IndexError, KeyError, TypeError) as exc:
            record_error(row, exc)

    result = dict(files=rows, errors=sum(r["status"] == "error" for r in rows),
                  workspaces=len(docs), packets=len(packets), sheets=len(sheets),
                  caution="Checks structure and correspondence only. Claims, author identity and current implementation require separate evidence.")
    sys.stdout.buffer.write((json.dumps(result, ensure_ascii=True, indent=2, sort_keys=True) + "\n").encode("ascii"))
    return int(result["errors"] > 0 or not docs or not packets)


if __name__ == "__main__":
    raise SystemExit(main())
