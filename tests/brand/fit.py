"""Brand fit on the host. Run python3 tests/brand/fit.py [HUMBOLDT] with Pillow.

Measure unkerned glyphs in the two shipped faces. Also replay the desk's tile
and notification functions using Tailorbird's font and wrapping code. The host
records text instead of painting windows. It does not validate the compositor.
Use --with-search on images containing the integrated keyboard menu changes.
"""
import argparse
from functools import lru_cache
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from PIL import ImageFont


def check(condition, message):
    if not condition:
        raise AssertionError(message)


@lru_cache(None)
def advance(path, px, letter):
    # The guest advances one glyph at a time without kerning.
    return round(face(path, px).getlength(letter) * 64)


@lru_cache(None)
def face(path, px):
    return ImageFont.truetype(str(path), px)


def width(path, scale, size, text):
    px = (size * scale + 2) // 4
    x = sum(advance(path, px, c) for c in text)
    return (x + 32) >> 6 if scale == 4 else ((x >> 4) + scale - 1) // scale


def records(path, fields):
    for line in path.read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            row = line.split("|")
            check(len(row) == fields, f"Bad {path.name} row {line!r}")
            yield row


def measure(apps, starters, files, scale):
    regular, bold = files["sans"], files["bold"]
    for key, title, description, _, _ in apps:
        icon = "taylor/mark44.sprite" if key == "tailorbird" else key + ".icon"
        check(icon in files and files[icon].stat().st_size, f"{key} has no packaged icon")
        for text, sizes, room in ((title, (15, 14, 13, 12), 110),
                                  (description.split(".")[0], (12, 11), 112)):
            check(text and any(width(regular, scale, n, text) <= room for n in sizes),
                  f"Launcher at {scale}/4 cannot fit {text!r} in {room} points")
    for title, prompt, caption in starters:
        for font, size, text in ((bold, 15, title), (regular, 12, caption)):
            check(text and width(font, scale, size, text) <= 240,
                  f"Starter at {scale}/4 cannot fit {text!r}")
        words = prompt.split()
        check(words and any(max(width(regular, scale, 14, " ".join(part))
                                for part in (words[:i], words[i:])) <= 240
                            for i in range(1, len(words) + 1)),
              f"Starter at {scale}/4 needs more than two lines for {prompt!r}")


# Only screen I/O is substituted. Cache each requested font on the test canvas.
HOST = r"""
fn missing(c, i, v) { return letter(c[C_MORE][i], v >> 2, v & 3) }
fn test_face(g, a) {
    c = g[G_C]
    i = a >> 8
    c[C_FONT] = i
    if kind(c[C_MORE][i]) != 3 {
        sheet_ = bytes(F_SIZE)
        c[C_FONTS][i] = sheet_
        c[C_MORE][i] = font(c[C_MORE][0], finer(i, c[C_SCALE]), sheet_)
    }
}
fn test_at(g, title, b, flags) {
    g[G_C][C_SIZE] = box(0, 0, bw(b), bh(b))
    put(join("N ", decimal(bw(b)), " ", decimal(bh(b)), "\n"))
    return g
}
fn test_text(c, b, t, colour) {
    put(join("T ", decimal(width(c, t)), " ", t, "\n"))
}
fn test_copy(c, d, b, p) { return 0 }
fn test_ignore(g) { return 0 }
fn test_fill(c, b, colour) { return 0 }
fn test_pill(c, b, colour, radius) { return 0 }
fn test_now() { return 0 }
fn main(data_, apps_, messages, scale) {
    s = list(128)
    g = list(25)
    c = canvas(bytes(4), 1, 1, 1)
    c[C_MORE] = list(32)
    c[C_MORE][0] = data_
    c[C_SCALE] = number(scale)
    g[G_C] = c
    g[G_COLOURS] = bytes(64)
    g[G_WIDE] = 1000
    g[G_EVENT] = 0
    g[G_X] = 0 g[G_Y] = 0
    g[G_HOTS] = bytes(2048)
    s[D_BAR] = g
    s[D_ROLL] = 0
    s[D_ICONS] = list(1)
    s[D_CHOICE] = -1
    # QUERY
    test_face(g, SANS | 15 << 8)
    at = 0
    while at < len(apps_) {
        e = find(apps_, 10, at)
        tile(s, g, apps_[at : e], 0)
        at = e + 1
    }
    at = 0
    while at < len(messages) {
        e = find(messages, 10, at)
        notify(s, messages[at : e])
        at = e + 1
    }
}
"""


def body(source, name):
    return re.search(rf"(?ms)^fn {name}\(.*?^}}", source)[0] + "\n"


def replay(root, compiler, files, apps, messages, scales, with_search):
    desk = (root / "programs/desk.txt").read_text()
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        for name in ("gui", "font", "stopped", "make", "screen", "files", "draw", "os", "words"):
            shutil.copy(root / "lib" / (name + ".txt"), d)
        gui = d / "gui.txt"
        # The wrapped lines must also reach the recorder, via flowing().
        source = re.sub(r"(?m)^fn missing\(.*$", "", gui.read_text())
        gui.write_text(re.sub(r"\bleft\(", "test_text(", source))
        program = "use font, stopped\n" + HOST
        if with_search:
            # Exercise just the empty-result row, leaving session and power actions out.
            empty = re.search(r"if n == 0\s*\{([^{}]+)\}", body(desk, "below_tiles"))
            check(empty, "No empty-search row was found")
            query = 's[D_FIND] = line_of("' + 'W' * 60 + '", 60) test_face(g, SANS | 13 << 8) '
            program = program.replace("# QUERY", query + empty[1].replace("centred(", "test_text("))
        program += "\n".join(re.findall(r"(?m)^const (?:D_\w+|HIGH) = .*", desk)) + "\n"
        native = "".join(body(desk, name) for name in ("piece_of", "tile_box", "tile", "notify"))
        for old, new in (("ui_at", "test_at(s[D_BAR], "), ("note_off", "test_ignore("),
                         ("centred", "test_text("), ("copy", "test_copy("), ("fill", "test_fill("),
                         ("face", "test_face("), ("clear", "test_ignore("), ("show", "test_ignore("),
                         ("now", "test_now("), ("pill", "test_pill(")):
            native = re.sub(r"\b" + old + r"\(", new, native)
        (d / "test.txt").write_text(program + native)
        (d / "apps").write_text("\n".join("|".join(row) for row in apps))
        (d / "notices").write_text("\n".join(messages + ["W" * 60, "é" * 400, "W" * 600]))
        subprocess.run([compiler, "make", "test.txt", "test.hb"], cwd=d, check=True)
        for scale in scales:
            output = subprocess.check_output([compiler, "run", "test.hb", files["sans"],
                "apps", "notices", f"={scale}", "--steps", "5000000000", "--memory", "128000000"],
                cwd=d, timeout=20, text=True)
            lines = iter(output.splitlines())
            if with_search:
                kind, points, label = next(lines).split(" ", 2)
                check(kind == "T" and label and int(points) <= 592 and not label.endswith("…"),
                      f"No-result message clipped at {scale}/4 with a 60-character query")
            for key, title, about, _, _ in apps:
                for wanted, room in ((title, 110), (about.split(".")[0], 112)):
                    kind, pixels, actual = next(lines).split(" ", 2)
                    check(kind == "T" and actual == wanted and int(pixels) <= room,
                          f"{key} at {scale}/4 clipped {wanted!r} to {actual!r}")
            for text in messages + ["W" * 60, "é" * 256 + " ...", None]:
                kind, w, h = next(lines).split()
                rows = (int(h) - 24) // 20
                check(kind == "N" and 1 <= rows <= 5 and int(w) <= 600, "Notice outside its bounds")
                parts = []
                for i in range(rows):
                    kind, pixels, part = next(lines).split(" ", 2)
                    check(kind == "T" and int(pixels) <= int(w) - 40, f"Clipped row {part!r}")
                    parts.append(part)
                if text is None:
                    check(rows == 5 and parts[-1].endswith("…"), "Oversize notice lost its continuation")
                else:
                    check("".join(parts).replace(" ", "") == text.replace(" ", ""),
                          f"Notice at {scale}/4 lost text {text!r}")
            check(next(lines, None) is None, "Unexpected rendered text")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("compiler", nargs="?", default=os.environ.get("HUMBOLDT", "../humboldt/humboldt"))
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--with-search", action="store_true", help="Also test the integrated launcher search")
    args = parser.parse_args()
    root = args.root.resolve()
    files = {}
    for line in (root / "system.txt").read_text().splitlines():
        if line.startswith("file "):
            _, name, path = line.split(maxsplit=2)
            files[name] = root / path
    apps = list(records(files["apps.txt"], 5))
    starters = list(records(files["starters.txt"], 3))
    desk = (root / "programs/desk.txt").read_text()
    lost = body(desk, "paint_lost")
    warnings = re.findall(r'\bwhy\s*=\s*"([^"]+)"', lost)
    packed = re.search(r'(?m)^data STATUS_TEXT\s*=\s*"([^"]+)"', desk)
    if packed:
        words = packed[1].split(r"\0")
        indexes = re.findall(r"\bwhy\s*=\s*status_text\((\d+)\)", lost)
        check(len(indexes) == 4, "Expected four packed storage warnings")
        warnings += [words[int(i)] for i in indexes]
    check(apps and starters and len(warnings) == (6 if packed else 4) and all(warnings),
          "Missing branding inputs or drive status")
    scales = range(3, 13)
    for scale in scales:
        measure(apps, starters, files, scale)
    replay(root, Path(args.compiler).resolve(), files, apps, warnings, scales, args.with_search)
    if args.with_search:
        print("Empty search fits after a 60-character query.")
    print(f"Brand fit passed. {len(apps)} icons and tiles, {len(starters)} starters, "
          f"{len(warnings)} storage notices and three long inputs at {len(scales)} scales.")


if __name__ == "__main__":
    main()
