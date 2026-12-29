#!/usr/bin/env python3
"""Check the offline Shop on the host. No guest disk writes.

    python3 tests/shop_catalog.py ../humboldt/humboldt [--image made.iso]

Regenerate in a temporary copy. Compare the source, the package description,
the Shop list, the boot manifest and optionally the compiled bytes on the disk.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile

from same_version import catalogue

ROOT = Path(__file__).resolve().parents[1]
APPS = ("focus", "convert", "tally")


def check(condition, reason):
    if not condition:
        raise ValueError(reason)


def stamp(raw):
    return {"size": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def check_store(store):
    index = json.loads((store / "index.json").read_bytes())
    check(index["index"] == 1 and index["serial"] > 0, "Bad catalogue header")
    entries = index["packages"]
    names = [s.strip() for s in (store / "packages").read_text().splitlines()
             if s.strip() and not s.strip().startswith("#")]
    check(names == [e["name"] for e in entries] == list(APPS), "Missing or reordered app")
    for entry in entries:
        name = entry["name"]
        folder = store / name
        raw = (folder / "package.json").read_bytes()
        check(entry["package"] == stamp(raw), f"{name} description changed")
        package = json.loads(raw)
        files = package.pop("files")
        check(package.pop("index") == 1, f"{name} format")
        check(package["kind"] == "app" and package["rights"] == "own" and
              package["memory"] == 64 and package["program"] == "main.txt" and
              package["icon"] == "app.icon" and package["title"] == name.title(), f"{name} contract")
        check([f["path"] for f in files] == ["main.txt", "app.icon"], f"{name} file names")
        for f in files:
            content = (folder / f["path"]).read_bytes()
            check(content and f == {"path": f["path"], **stamp(content)}, f"{name} {f['path']} changed")
        expected = dict(package, picture=(folder / "app.icon").read_text(),
                        size=sum(f["size"] for f in files), package=stamp(raw))
        check(entry == expected, f"{name} catalogue disagrees with the package")


def check_generator(h, work):
    shutil.copy(ROOT / "tools/shop.txt", work / "catalog.txt")
    copy = work / "store"
    shutil.copytree(ROOT / "store", copy)
    listing = copy / "packages"
    index = copy / "index.json"
    original = index.read_bytes()
    serial = json.loads(original)["serial"]

    def generate(valid=True):
        run = subprocess.run([h, "run", work / "catalog.txt", listing,
                              "--read", copy, "--write", copy], capture_output=True)
        if valid:
            check(run.returncode == 0, (run.stdout + run.stderr).decode())
        else:
            check(run.returncode == 1, "Generator accepted invalid metadata")
            check(index.read_bytes() == original, "A failed generation changed the catalogue")

    generate()
    check(index.read_bytes() == original, "Regeneration changed the checked-in catalogue")
    check_store(copy)
    # No packages, duplicates, reserved names and the boot image's 31-byte name limit.
    entries = listing.read_bytes()
    for invalid in (b"", b"focus\nfocus\n", b"index\n", b"list\n", b"longname12345\n"):
        listing.write_bytes(invalid)
        generate(False)
    listing.write_bytes(entries)
    path = copy / "tally/package.json"
    package = path.read_bytes()
    for changes in ({"rights": "files"}, {"kind": "command"}, {"version": "files"},
                    {"name": "focus"}, {"program": "missing.txt"}, {"memory": 512}):
        path.write_text(json.dumps(dict(json.loads(package), **changes)))
        generate(False)
    for field in ("from", "inside"):
        obj = json.loads(package)
        obj["files"][0][field] = "outside"
        path.write_text(json.dumps(obj))
        generate(False)
    path.write_bytes(package)
    source = copy / "focus/main.txt"
    source.write_bytes(source.read_bytes() + b"# changed\n")
    try:
        check_store(copy)
    except ValueError as error:
        check(str(error) == "focus main.txt changed", str(error))
    else:
        raise ValueError("Missed a change in the source")
    generate()
    check_store(copy)
    generate()
    check(json.loads(index.read_bytes())["serial"] == serial + 1,
          "One source change should advance the serial once")


def check_build(h, work, image):
    rows = (ROOT / "system.txt").read_text().splitlines()
    files = ["store/index.json"]
    if image:
        raw = image.read_bytes()
        parts = catalogue(raw)
        # The general image check returns the bytecode and machine code size.
        # Compare the actual machine code from each matching record here too.
        start = raw.index(b"TAIRBOS1" + struct.pack("<Q", len(parts)))
    for name in APPS:
        source = f"store/{name}/main.txt"
        files.extend([source, f"store/{name}/app.icon", f"store/{name}/package.json"])
        part = f"shop_{name}"
        check(rows.count(f"program {part} {source}") == 1, f"{name} boot program missing")
        text = work / f"{part}.txt"
        bytecode = text.with_suffix(".hb")
        native = text.with_suffix(".eh")
        shutil.copy(ROOT / source, text)
        subprocess.run([h, "make", text, bytecode], check=True, stdout=subprocess.DEVNULL)
        subprocess.run([h, "code", bytecode, native], check=True)
        if image:
            check(parts[part][0] == bytecode.read_bytes(), f"{name} bytecode mismatch")
            record = start + 64 * (1 + list(parts).index(part))
            offset, size = struct.unpack_from("<QQ", raw, record + 48)
            check(raw[start + offset:start + offset + size] == native.read_bytes(),
                  f"{name} machine code mismatch")
    for path in files:
        check(rows.count(f"file {path} {path}") == 1, f"Missing boot file {path}")
        if image:
            check(parts[path][0] == (ROOT / path).read_bytes(), f"Stale boot file {path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("humboldt", type=Path)
    parser.add_argument("--image", type=Path)
    args = parser.parse_args()
    h = args.humboldt.resolve()
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        for lib in (ROOT / "lib").glob("*.txt"):
            shutil.copy(lib, work)
        check_store(ROOT / "store")
        check_generator(h, work)
        check_build(h, work, args.image)
    print("PASS Shop catalogue, 3 apps, 13 rejected inputs, source mutation and stable regeneration")
    if args.image:
        print("PASS image matches 10 bundle files, 3 Humboldt programs and 3 native code sections")
