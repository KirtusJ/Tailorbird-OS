"""Check the public download, version strings and actual boot image together."""
from pathlib import Path
import hashlib
import re
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
APPS = {"web": "Surfbird", "text": "Mockingbird", "macaw": "Macaw", "lattice": "Lattice", "store": "Shop", "installer": "Install Tailorbird"}


def catalogue(raw):
    # Data layout in build.txt, part(). The signature also occurs in program code.
    for match in re.finditer(b"TAIRBOS1", raw):
        start = match.start()
        count, length = struct.unpack_from("<QQ", raw, start + 8)
        if 1 <= count <= 400 and 25664 <= length <= len(raw) - start:
            break
    else:
        raise ValueError("Missing boot catalogue")
    data = {}
    for index in range(count):
        key, at, size, code, run = struct.unpack_from("<32sQQQQ", raw, start + 64 + 64 * index)
        name = key.rstrip(b"\0").decode()
        if not name or name in data or at + size > length or code + run > length:
            raise ValueError("Invalid boot entry " + name)
        data[name] = (raw[start + at:start + at + size], run)
    return data


def check_apps(titles):
    for name, title in APPS.items():
        if titles.get(name) != title:
            raise ValueError("Missing launcher entry " + title)


def check(readme, release, iso):
    version = release.read_text("utf8").splitlines()[0].removeprefix("v")
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise ValueError("Invalid RELEASE version")
    page = readme.read_text("utf8")
    if "# Tailorbird OS " + version + "\n" not in page or page.count("/raw/main/tailorbird.iso)") != 1:
        raise ValueError("Front page must identify the default image and version")
    if any(t != version for t in re.findall(r"/releases/(?:tag|download)/v([\d.]+)", page)):
        raise ValueError("Front page sends readers to another release")
    raw = iso.read_bytes()
    data = catalogue(raw)
    expected = {"install.stub"}
    for row in (ROOT / "system.txt").read_text("utf8").splitlines():
        if not row or row.startswith("#"):
            continue
        kind, name, path = row.split(maxsplit=2)
        if name in expected:
            raise ValueError("Duplicate manifest entry " + name)
        expected.add(name)
        content, run = data[name]
        if kind == "file" and path != "kernel.canary" and content != (ROOT / path).read_bytes():
            raise ValueError("Stale image content " + name)
        if kind == "program" and not (content and run):
            raise ValueError("Missing program " + name)
    if set(data) != expected:
        raise ValueError("Manifest and image differ " + str(sorted(set(data) ^ expected)))
    apps = [s.split("|") for s in data["apps.txt"][0].decode().splitlines() if s and not s.startswith("#")]
    check_apps({row[0]: row[1] for row in apps})
    if len({row[0] for row in apps}) != len(apps):
        raise ValueError("Duplicate launcher entry")
    for name in APPS:
        if not data[name][1] or not data[name + ".icon"][0]:
            raise ValueError("Missing code or icon " + name)
    if f'OS_VERSION = "{version}"' not in data["lib/version.txt"][0].decode():
        raise ValueError("Booted version differs from RELEASE")
    for name in ("pages/1.txt", "new/notes/Welcome.txt"):
        if "Tailorbird OS " + version not in data[name][0].decode():
            raise ValueError("Stale documentation " + name)
    digest = hashlib.sha256(raw).hexdigest()
    if not any(version in line and digest in line for line in (ROOT / "CHANGES.md").read_text("utf8").splitlines()):
        raise ValueError("Image digest missing from version history")
    print("Tailorbird OS", version, len(data), "entries,", ", ".join(APPS.values()), digest)


if __name__ == "__main__":
    for old in (dict(APPS, web="Web"), dict(APPS, text="Text"), dict(APPS, lattice=""), dict(APPS, store=""), dict(APPS, installer="")):
        try:
            check_apps(old)
        except ValueError:
            continue
        raise AssertionError("Missed stale application list")
    args = [Path(s) for s in sys.argv[1:]] or [ROOT / "README.md", ROOT / "RELEASE"]
    check(*args, ROOT / "tailorbird.iso")
