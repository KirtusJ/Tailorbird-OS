#!/usr/bin/env python3
"""Audit the Tailorbird Shop in a checkout, a built ISO and optionally a public revision.

    python3 tests/shop_repository.py --image made.iso --self-test
    python3 tests/shop_repository.py --pinned --remote --humboldt ../humboldt/humboldt

Offline by default. A new package needs no checker change for offline validation.
The optional public comparison is tied to the reviewed revision and file-list digest
below. Update both together from a reviewed Git tree. Remote bytes are compared
in memory and never executed.
"""
import argparse
from hashlib import sha256
from http.client import HTTPSConnection, HTTPException
import json
from pathlib import Path
import re
import shutil
import stat
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

REVISION = "c93619dda8752b6dc73356e0621f72eb861a9380"
STORE_DIGEST = "f041d58ff6f773b9c8ba7fe4a6504187f9bed7123fb455d69c8c89f1cad1e6d7"
HOST = "raw.githubusercontent.com"
PREFIX = f"/KirtusJ/Tailorbird-OS/{REVISION}/"
LISTING = "store/packages"
INDEX = "store/index.json"
PAYLOADS = ("main.txt", "app.icon")
FIELDS = "name title version kind about more rights memory program icon by licence".split()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def strict_json(raw):
    """The Shop format contains strings, integers, arrays and objects only."""
    def objects(pairs):
        result = dict(pairs)
        require(len(result) == len(pairs), "duplicate JSON key")
        return result

    def invalid_number(_):
        raise ValueError("non-integer JSON number")

    def validate(value):
        if isinstance(value, dict):
            for k, v in value.items():
                validate(k)
                validate(v)
        elif isinstance(value, list):
            for v in value:
                validate(v)
        elif isinstance(value, str):
            value.encode("utf-8")  # Also reject unpaired surrogate escapes.
        else:
            require(type(value) is int and 0 <= value < 2**63, "invalid Shop integer")

    obj = json.loads(raw.decode("utf-8"), object_pairs_hook=objects,
                     parse_constant=invalid_number, parse_float=invalid_number)
    validate(obj)
    require(isinstance(obj, dict), "expected a JSON object")
    return obj


def package_names(raw):
    names = []
    for line in raw.decode("utf-8").split("\n"):
        name = line.strip(" \t\r")
        if not name or name.startswith("#"):
            continue
        require(re.fullmatch(r"[a-z][a-z0-9-]{0,11}", name) and
                name not in {"list", "index", "packages"}, "invalid package name")
        require(name not in names, "duplicate package name")
        names.append(name)
    require(1 <= len(names) <= 150, "invalid package count")
    return names


def boot_rows(names):
    # store/packages is generator input only. Every other file is embedded.
    rows = {INDEX: ("file", INDEX)}
    for name in names:
        folder = "store/" + name + "/"
        rows["shop_" + name] = ("program", folder + "main.txt")
        for leaf in ("package.json", *PAYLOADS):
            rows[folder + leaf] = ("file", folder + leaf)
    return rows


def read_store(root):
    """Enumerate actual children. Never follow a path supplied in JSON."""
    def verify(path, predicate):
        info = path.lstat()
        flags = getattr(info, "st_file_attributes", 0)
        require(predicate(info.st_mode) and not (flags & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)),
                "unexpected type or link in store")

    def children(folder):
        verify(folder, stat.S_ISDIR)
        return {path.name: path for path in folder.iterdir()}

    def read(path):
        verify(path, stat.S_ISREG)
        return path.read_bytes()

    tree = children(root / "store")
    require("packages" in tree, "missing store/packages")
    raw = read(tree["packages"])
    names = package_names(raw)
    require(tree.keys() == {"index.json", "packages", *names}, "unexpected or missing store entry")
    files = {LISTING: raw, INDEX: read(tree["index.json"])}
    for name in names:
        folder = children(tree[name])
        require(folder.keys() == {"package.json", *PAYLOADS}, name + " directory contents")
        for leaf, path in folder.items():
            files[f"store/{name}/{leaf}"] = read(path)
    return files


def stamp(raw):
    return {"size": len(raw), "sha256": sha256(raw).hexdigest()}


def receipt(files):
    # sha256sum format with repository-relative paths sorted by byte value.
    rows = "".join(f"{sha256(files[p]).hexdigest()}  {p}\n" for p in sorted(files))
    return sha256(rows.encode("utf-8")).hexdigest()


def check_store(files):
    require(LISTING in files, "missing store/packages")
    names = package_names(files[LISTING])
    rows = boot_rows(names)
    expected = {LISTING} | {path for _, path in rows.values()}
    require(files.keys() == expected, "store files differ from the listing")
    index = strict_json(files[INDEX])
    require(index.keys() == {"index", "serial", "packages"} and index["index"] == 1
            and type(index["serial"]) is int and index["serial"] > 0, "catalogue header")
    entries = index["packages"]
    require(isinstance(entries, list) and len(entries) == len(names), "catalogue count")
    for name, entry in zip(names, entries):
        folder = f"store/{name}/"
        raw = files[folder + "package.json"]
        package = strict_json(raw)
        require(package.keys() == {*FIELDS, "files", "index"} and package["index"] == 1,
                name + " manifest fields")
        common = {key: package[key] for key in FIELDS}
        for key, value in common.items():
            if key != "memory":
                require(isinstance(value, str) and 0 < len(value.encode("utf-8")) <= 400
                        and not re.search(r"[\x00-\x1f\x7f|]", value), name + " text " + key)
        require(common["name"] == name and len(common["version"]) <= 32
                and re.fullmatch(r"[0-9]+(?:\.[0-9]+)*", common["version"]), name + " identity")
        require(common["kind"] == "app" and common["rights"] == "own" and common["memory"] == 64
                and common["program"] == "main.txt" and common["icon"] == "app.icon", name + " policy")
        parts = []
        for leaf in PAYLOADS:
            data = files[folder + leaf]
            require(data and b"\x00" not in data, name + " invalid " + leaf)
            data.decode("utf-8")
            parts.append({"path": leaf, **stamp(data)})
        require(package["files"] == parts, name + " payload paths, lengths or SHA-256")
        picture = files[folder + "app.icon"].decode("utf-8")
        require(entry == dict(common, package=stamp(raw), size=sum(p["size"] for p in parts),
                              picture=picture), name + " catalogue disagreement")
    return names, index["serial"]


def check_system(raw, rows):
    actual = {}
    for line in raw.decode("utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        fields = line.split(" ", 2)
        require(len(fields) == 3, "invalid system.txt row")
        kind, key, path = fields
        if key.startswith(("shop_", "store/")) or path.startswith("store/"):
            require(key not in actual, "duplicate system.txt entry")
            actual[key] = (kind, path)
    require(actual == rows, "system.txt does not map the complete Shop exactly once")


def check_public(files, fetch):
    for path in sorted(files):
        expected = files[path]
        require(fetch(path, len(expected)) == expected, "public file differs: " + path)


def download(path, size):
    # Direct public HTTPS only. No redirects, proxy settings, cookies or credentials.
    conn = HTTPSConnection(HOST, timeout=20)
    try:
        conn.request("GET", PREFIX + path, headers={"User-Agent": "Tailorbird-Shop-audit/1"})
        response = conn.getresponse()
        require(response.status == 200, f"HTTP {response.status} for {path}")
        require(response.getheader("Content-Encoding", "identity") == "identity",
                "encoded HTTP response for " + path)
        length = response.getheader("Content-Length")
        require(length in (None, str(size)), "HTTP length mismatch for " + path)
        return response.read(size + 1)
    finally:
        conn.close()

def image_parts(raw):
    """Follow the ISO path to the PE .rdata section. Never scan for a magic string."""
    def u32(at):
        return struct.unpack_from("<I", raw, at)[0]

    def extent(at):
        block, size = struct.unpack_from("<I4xI", raw, at + 2)
        require((block, size) == struct.unpack_from(">I4xI", raw, at + 6), "ISO byte order")
        start = block * 2048
        require(start and size and start + size <= len(raw), "ISO extent")
        return start, start + size

    pvd = 16 * 2048
    require(raw[pvd:pvd + 7] == b"\x01CD001\x01", "primary volume descriptor")
    record = pvd + 156
    for target in (b"EFI", b"BOOT", b"BOOTX64.EFI;1"):
        start, end = extent(record)
        matches = []
        while start < end and raw[start]:
            length = raw[start]
            require(34 <= length <= end - start and 33 + raw[start + 32] <= length, "ISO record")
            if raw[start + 33:start + 33 + raw[start + 32]] == target:
                matches.append(start)
            start += length
        require(len(matches) == 1, "missing or repeated EFI directory component")
        record = matches[0]
    base, end = extent(record)
    pe = base + u32(base + 60)
    require(raw[base:base + 2] == b"MZ" and raw[pe:pe + 6] == b"PE\0\0\x64\x86", "EFI header")
    count, optional = struct.unpack_from("<H12xH", raw, pe + 6)
    first = pe + 24 + optional
    require(first + 40 * count <= end, "PE section table")
    sections = [i for i in range(first, first + 40 * count, 40) if raw[i:i + 8] == b".rdata\0\0"]
    require(len(sections) == 1, "expected one .rdata section")
    size, relative = struct.unpack_from("<II", raw, sections[0] + 16)
    start = base + relative
    require(start + size <= end and raw[start:start + 8] == b"TAIRBOS1", "boot parcel")
    count, length = struct.unpack_from("<QQ", raw, start + 8)
    cursor = 64 * 401
    require(1 <= count <= 400 and cursor <= length <= size, "parcel bounds")
    found, seen = {}, set()
    for i in range(count):
        rec = struct.unpack_from("<32sQQQQ", raw, start + 64 * (i + 1))
        key, at, n, code, run = rec
        name = key.rstrip(b"\0").decode("utf-8")
        require(name and b"\0" in key and "\0" not in name and name not in seen, "parcel name")
        seen.add(name)
        require(cursor <= at and at % 16 == 0 and code == (at + n + 15) & ~15
                and code + run <= length, "parcel section bounds")
        cursor = (code + run + 15) & ~15
        if name.startswith(("shop_", "store/")):
            found[name] = (raw[start + at:start + at + n], raw[start + code:start + code + run])
    require(cursor == length, "parcel endpoint")
    return found


def check_image(files, rows, parts):
    require(parts.keys() == rows.keys(), "image Shop inventory mismatch")
    for key, (kind, path) in rows.items():
        body, native = parts[key]
        if kind == "file":
            require(body == files[path] and not native, "stale image file " + key)
        else:
            require(body and native, "missing compiled Shop program " + key)


def check_compiled(root, compiler, files, rows, parts):
    """As in shop_catalog.py, compile trusted local code only, without running an app."""
    with TemporaryDirectory() as temp:
        work = Path(temp)
        for lib in (root / "lib").glob("*.txt"):
            shutil.copyfile(lib, work / lib.name)
        for key, (kind, path) in rows.items():
            if kind != "program":
                continue
            source, bytecode, native = (work / (key + suffix) for suffix in (".txt", ".hb", ".eh"))
            source.write_bytes(files[path])
            for action, src, dst in (("make", source, bytecode), ("code", bytecode, native)):
                result = subprocess.run([compiler, action, src, dst], cwd=work,
                                        capture_output=True, timeout=90)
                require(result.returncode == 0, f"{action} failed for {key}")
            require(bytecode.read_bytes() == parts[key][0], key + " bytecode mismatch")
            require(native.read_bytes() == parts[key][1], key + " machine code mismatch")

def self_test(files, system, parts, names):
    """Exercise failures in memory, including the comparison path without an HTTP call."""
    rejected = []

    def reject(label, fn, *args):
        try:
            fn(*args)
        except ValueError:
            rejected.append(label)
        else:
            raise ValueError("control accepted " + label)

    def encode(obj):
        return json.dumps(obj, ensure_ascii=False).encode()

    name = names[0]
    key = "shop_" + name
    folder = "store/" + name + "/"
    source, icon, manifest = (folder + leaf for leaf in (*PAYLOADS, "package.json"))
    rows = boot_rows(names)
    for label, bad in (("duplicate key", b'{"x":{"n":0,"n":2}}'), ("nonfinite", b'{"x":NaN}'),
                       ("boolean", b'{"x":true}'), ("float", b'{"x":1.0}'),
                       ("trailing JSON", b"{}{}"), ("bad UTF-8", b'{"x":"\xff"}')):
        reject(label, strict_json, bad)
    for bad in (b"../name", b"index", b"list", b"a" * 13, b"name\nname"):
        reject("listing " + repr(bad), package_names, bad)
    reject("extra file", check_store, {**files, "store/unlisted": b"x"})
    reject("missing icon", check_store, {p: b for p, b in files.items() if p != icon})
    reject("source length", check_store, {**files, source: files[source] + b"x"})
    reject("source hash", check_store, {**files, source: bytes([files[source][0] ^ 1]) + files[source][1:]})
    for field, value in (("rights", "other"), ("version", "files"), ("memory", 129),
                         ("name", "../bad"), ("kind", "command"), ("title", "a|b")):
        pkg = strict_json(files[manifest])
        pkg[field] = value
        reject("metadata " + field, check_store, {**files, manifest: encode(pkg)})
    for field, value in (("from", "remote"), ("inside", "archive"), ("path", "../main.txt")):
        pkg = strict_json(files[manifest])
        pkg["files"][0][field] = value
        reject("file " + field, check_store, {**files, manifest: encode(pkg)})
    for field, value in (("picture", ""), ("size", 0), ("package", {})):
        doc = strict_json(files[INDEX])
        doc["packages"][0][field] = value
        reject("catalogue " + field, check_store, {**files, INDEX: encode(doc)})
    reject("duplicate mapping", check_system, system + b"\nfile store/index.json store/index.json\n", rows)
    reject("incorrect mapping", check_system, system.replace(source.encode(), b"store/missing"), rows)
    reject("stale image file", check_image, files, rows, {**parts, INDEX: (b"", b"")})
    reject("missing executable", check_image, files, rows, {**parts, key: (parts[key][0], b"")})
    reject("extra image file", check_image, files, rows, {**parts, LISTING: (files[LISTING], b"")})
    check_public(files, lambda path, n: files[path])
    reject("truncated response", check_public, files, lambda path, n: files[path][:-1])
    reject("oversized response", check_public, files, lambda path, n: files[path] + b"x")
    reject("different response", check_public, files, lambda path, n: bytes(n))
    return rejected


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    cli.add_argument("--image", type=Path, help="default is tailorbird.iso in the source root")
    cli.add_argument("--humboldt", type=Path, help="trusted compiler for bytecode and native parity")
    cli.add_argument("--self-test", action="store_true", help="run additional offline controls")
    cli.add_argument("--pinned", action="store_true", help="require the reviewed store digest offline")
    cli.add_argument("--remote", action="store_true", help="also compare each file to the pinned public commit")
    cli.add_argument("--json", action="store_true", help="print a machine-readable receipt")
    args = cli.parse_args()
    root = args.root.resolve()
    files = read_store(root)
    names, serial = check_store(files)
    digest = receipt(files)
    if args.pinned or args.remote:
        require(digest == STORE_DIGEST, "store differs from approved revision " + REVISION)
    rows = boot_rows(names)
    system = (root / "system.txt").read_bytes()
    check_system(system, rows)
    raw = (args.image or root / "tailorbird.iso").read_bytes()
    parts = image_parts(raw)
    check_image(files, rows, parts)
    compiler = args.humboldt.resolve() if args.humboldt else None
    if compiler:
        check_compiled(root, compiler, files, rows, parts)
    controls = self_test(files, system, parts, names) if args.self_test else []
    if args.remote:
        check_public(files, download)
    image_files = len(parts) - len(names)
    report = {
        "packages": names, "serial": serial, "files": {p: stamp(files[p]) for p in sorted(files)},
        "store_sha256": digest, "system_sha256": sha256(system).hexdigest(),
        "image_sha256": sha256(raw).hexdigest(), "image_files": image_files,
        "image_programs": len(names), "compiled_pairs_verified": len(names) if compiler else 0,
        "compiler_sha256": sha256(compiler.read_bytes()).hexdigest() if compiler else None,
        "pinned_store_revision": REVISION if args.pinned or args.remote else None,
        "remote": ("https://" + HOST + PREFIX + "store/") if args.remote else None,
        "remote_files_compared": len(files) if args.remote else 0, "controls_rejected": controls,
    }
    if args.json:
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        print(f"PASS {len(files)} store files, serial {serial}, {', '.join(names)}")
        print(f"PASS {image_files} matching image files and {len(names)} compiled programs present")
        if compiler:
            print(f"PASS {len(names)} bytecode and native pairs reproduced")
        if controls:
            print(f"PASS {len(controls)} negative controls rejected")
        if args.pinned or args.remote:
            print("PASS store digest for " + REVISION)
        if args.remote:
            print(f"PASS {len(files)} public files exactly matched via HTTPS")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, HTTPException, struct.error, RecursionError, subprocess.TimeoutExpired) as error:
        sys.exit(f"Shop repository audit failed: {error}")
