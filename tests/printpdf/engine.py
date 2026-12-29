#!/usr/bin/env python3
"""Compile the real Print to PDF library. Require Humboldt and Poppler's pdfinfo and pdftotext."""
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
H = os.environ.get("HUMBOLDT", str(ROOT.parent / "humboldt" / "humboldt"))
DRIVER = """use printpdf
fn main(source, paper, pages) {
    if paper == "preview" {
        rows_ = pdf_lines(source)
        if kind(rows_) == 0 { return "refused" }
        for i in 0 .. len(rows_) { put(rows_[i]) put("\\n") }
        return 0
    }
    hint = pdf_check(source)
    count_ = pdf_pages(source)
    output = pdf_make(source, paper == "A4")
    if decimal(count_) != pages { return decimal(count_) }
    if count_ == 0 {
        if kind(output) == 0 and kind(hint) == 2 and len(hint) > 0 { return "refused" }
        return "missing refusal or explanation"
    }
    if hint != "" or kind(output) != 2 { return "inconsistent acceptance" }
    return output
}
"""


def run(args, data=b""):
    result = subprocess.run(args, input=data, capture_output=True, timeout=60,
                            env=dict(os.environ, LC_ALL="C"))
    if result.returncode or result.stderr:
        raise SystemExit(f"{args[0]} failed or emitted diagnostics\n"
                         + (result.stderr or result.stdout[:300]).decode(errors="replace"))
    return result.stdout


def xref(pdf, name):
    # Poppler can silently repair broken offsets in classic cross-reference tables.
    footer = re.search(rb"startxref\n(\d+)\n%%EOF\n?\Z", pdf)
    if not footer:
        raise SystemExit(f"{name} missing PDF footer")
    table = pdf[int(footer[1]):].splitlines()
    if len(table) < 3 or table[0] != b"xref" or not re.fullmatch(rb"0 [0-9]+", table[1]):
        raise SystemExit(f"{name} invalid startxref")
    size = int(table[1][2:])
    if size < 2 or len(table) <= size + 2 or table[size + 2] != b"trailer":
        raise SystemExit(f"{name} wrong number of cross references")
    for i in range(1, size):
        entry = table[2 + i]
        if not re.fullmatch(rb"[0-9]{10} 00000 n ", entry):
            raise SystemExit(f"{name} invalid cross reference {i}")
        offset = int(entry[:10])
        if not pdf.startswith(f"{i} 0 obj\n".encode(), offset):
            raise SystemExit(f"{name} wrong offset for object {i}")


def check(binary, name, source, lines, paper="Letter"):
    # The oracle uses explicit expected lines. 58 rows fit on either paper.
    count = (len(lines) + 57) // 58
    preview = run([H, "run", binary, "-", "=preview", "=" + str(count)], source)
    expected_preview = ("\n".join(lines) + "\n").encode() if lines else b"refused"
    if preview != expected_preview:
        raise SystemExit(f"{name} unexpected text or line breaks in preview")
    pdf = run([H, "run", binary, "-", "=" + paper, "=" + str(count)], source)
    if not count:
        if pdf != b"refused":
            raise SystemExit(f"{name} needed refusal with a reason, got {pdf[:60]!r}")
        return
    if not pdf.startswith(b"%PDF-") or len(pdf) > 600000:
        raise SystemExit(f"{name} expected {count} page(s), got {len(pdf)} bytes starting {pdf[:60]!r}")
    xref(pdf, name)
    meta = run(["pdfinfo", "-"], pdf).decode()
    width, height = (595, 842) if paper == "A4" else (612, 792)
    if not (re.search(rf"^Pages:\s+{count}$", meta, re.M)
            and re.search(rf"^Page size:\s+{width} x {height} pts", meta, re.M)):
        raise SystemExit(f"{name} wrong page count or size\n{meta}")
    # Courier 10pt has a 6pt advance. Ignore page margins but keep interior spaces.
    pages = run(["pdftotext", "-layout", "-fixed", "6", "-enc", "UTF-8", "-", "-"], pdf)
    pages = pages.decode().split("\f")
    if len(pages) != count + 1 or pages[-1]:
        raise SystemExit(f"{name} missing page boundary")
    for page in range(count):
        actual = [row.strip() for row in pages[page].splitlines() if row.strip()]
        expected = [row.strip() for row in lines[58 * page:58 * (page + 1)] if row.strip()]
        if actual != expected:
            i = next((i for i, pair in enumerate(zip(actual, expected)) if pair[0] != pair[1]),
                     min(len(actual), len(expected)))
            raise SystemExit(f"{name} page {page + 1}, visible row {i + 1} "
                             f"expected {expected[i:i+1]!r}, got {actual[i:i+1]!r}")


def main():
    escaped = r") Tj ET ( \(literal\) C:\Docs\report % # / <>& \\ )"
    accent = "Café, jalapeño and “quotes”"
    # Independently enumerate WinAnsi without undefined slots, DEL, NBSP or soft hyphen.
    glyphs = "".join(bytes([i]).decode("cp1252", errors="ignore") for i in range(33, 256)
                     if i not in (127, 160, 173))
    full = ["row%04d" % n for n in range(58 * 64)]
    good = [
        ("escapes", escaped.encode(), [escaped]),
        ("mixed breaks", b"one\rtwo\r\nthree\nfour", ["one", "two", "three", "four"]),
        ("tabs", b"A\tB\tC\nABCD\tE", ["A   B   C", "ABCD    E"]),
        ("glyphs", glyphs.encode(), [glyphs[i:i + 80] for i in range(0, len(glyphs), 80)]),
        ("UTF-8 with BOM", accent.encode("utf-8-sig"), [accent]),
        ("tab at edge", b"X" * 79 + b"\tY", ["X" * 79 + " ", "Y"]),
        ("blank row", b"a\n\nb", ["a", "", "b"]),
        ("exact width", b"X" * 80 + b"\nend", ["X" * 80, "end"]),
        ("wrap", b"A" * 80 + b"B" * 80 + b"Z", ["A" * 80, "B" * 80, "Z"]),
        ("wrap at page edge", b"\n" * 57 + b"A" * 80 + b"tail", [""] * 57 + ["A" * 80, "tail"]),
        ("last newline", ("\n".join(full[:58]) + "\n").encode(), full[:58]),
        ("second page", "\n".join(full[:59]).encode(), full[:59], "A4"),
        ("page limit", "\n".join(full).encode(), full, "A4"),
        ("byte limit", b"a" * 65536, ["a" * 80] * 819 + ["a" * 16]),
        ("tab expansion", b"\t" * 65536, [" " * 80] * 3276 + [" " * 64]),
    ]
    bad = {
        "empty": b"", "only BOM": b"\xef\xbb\xbf", "binary": b"a\0b",
        "control": b"bad\x1f", "malformed UTF-8": b"bad\xc3",
        "overlong UTF-8": b"\xe0\x82\xa1", "DEL": b"x\x7f",
        "nonbreaking space": "a\u00a0b".encode(), "soft hyphen": "a\u00adb".encode(),
        "unsupported glyph": "note 🐦".encode(), "oversize": b"x" * 65537,
        "too many pages": b"\n" * (58 * 64) + b"x",
    }
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        shutil.copyfile(ROOT / "lib/printpdf.txt", root / "printpdf.txt")
        (root / "driver.txt").write_text(DRIVER)
        binary = root / "driver.hb"
        run([H, "make", root / "driver.txt", binary])
        for case in good:
            check(binary, *case)
        for name, data in bad.items():
            check(binary, name, data, [])
    print(f"Print to PDF passed {len(good)} Poppler readbacks and {len(bad)} refusals")


if __name__ == "__main__":
    main()
