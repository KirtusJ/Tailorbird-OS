"""G6 checks for the serial console, Taylor's critic and the model budget.

Run with HUMBOLDT=/path/to/humboldt python3 tests/g6/accounting.py.
Only temporary copies get stand-ins for OS services or omission controls.
No network, model, secrets or running OS are needed.
"""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
HUMBOLDT = Path(os.environ["HUMBOLDT"]).resolve()


def replace(text, old, new, count=1):
    if text.count(old) != count:
        raise ValueError(f"Expected {count} copies of {old!r}, found {text.count(old)}")
    return text.replace(old, new)


def check(issue, name, main, expected, omissions, edits=(), os_edits=()):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)
        shutil.copytree(ROOT / "lib", path, dirs_exist_ok=True)
        lib = path / "os.txt"
        source = lib.read_text()
        for change in os_edits:
            source = replace(source, *change)
        lib.write_text(source)
        text = (ROOT / "programs" / (name + ".txt")).read_text()
        text = replace(text, "fn main(", "fn original_main(")
        for change in edits:
            text = replace(text, *change)

        def run(variant, want):
            file = path / "case.txt"
            file.write_text(variant + "\n" + main)
            # Humboldt checks the powers of the whole program, including
            # functions the fixture never calls. Scope file I/O to a fresh
            # empty directory. This also forces the missing settings case.
            with tempfile.TemporaryDirectory(dir=path) as empty:
                p = subprocess.run(
                    [HUMBOLDT, "run", file, "--allow", "log", "--allow", "time",
                     "--allow", "random", "--allow", "functions", "--read", empty,
                     "--write", empty], cwd=path, capture_output=True, timeout=30)
            got = (p.stdout, p.stderr)
            if p.returncode or got != want:
                raise AssertionError(f"{issue} exit {p.returncode}, got {got!r}, expected {want!r}")

        run(text, expected)
        for old, new, symptom in omissions:
            if symptom == expected:
                raise ValueError("An omission must change the observed result")
            run(replace(text, old, new), symptom)
        print(f"{issue} passed. Omission controls reproduced: {len(omissions)}")


ASK = "return host(5, 1 | to << 8, a, b, c)"

# Exercise character handling through order(), including a declined key and a
# partner whose settings cannot be written. Humboldt sends log() to stderr.
CONSOLE = r'''
fn main() {
    c = list(3)
    c[C_LINE] = bytes(4096)
    c[C_LONG] = 0
    lines = "key sample plum\r\nkey other peach\nserver bird example pear\nmade\n"
    for i in 0 .. len(lines) { typed(c, nil, lines[i]) }
    return 0
}
'''
LOG = (b"> key sample ...\nkept\n> key other ...\n! It could not be kept.\n"
       b"> server bird example ...\n! It could not be kept.\n> made\nNothing yet.\n")
RAW = LOG.replace(b"...", b"plum", 1).replace(b"...", b"peach", 1).replace(b"...", b"pear", 1)

# Capture both M_ASK requests before they reach the model. The critic and
# repair requests each get one user turn, including the submitted text.
BUILDER = r'''
fn main() {
    s = list(20)
    s[S_COURSE] = bytes(128)
    s[S_SINCE] = 0
    s[S_STEPS] = ""
    s[S_MODEL] = "sample"
    s[S_WISH] = "a\x1eb"
    s[S_KIND] = "text"
    s[S_TITLE] = "c\x1ed"
    s[S_TEXT] = "e\x1ef"
    done_(s, DO_CRITICISE)
    s[S_TALK] = ""
    s[S_PAGE] = "repair"
    s[S_WHY] = "g\x1eh"
    done_(s, DO_REPAIR)
    return 0
}
'''
QUESTION = (b'critic\x1eSomebody asked for this:\n\na b\n\n'
            b'This is what was made (text, "c d"):\n\n```\ne f\n```\n\x1e')
SPLIT = QUESTION.replace(b"a b", b"a\x1eb").replace(b"c d", b"c\x1ed").replace(b"e f", b"e\x1ef")
REPAIR = (b"repair\x1eThat does not work yet: g h\n"
          b"Repair it and give the whole answer again, in the same form.\x1e")

# Stall 3, term 1 has 200 words. A request for 150 leaves too little for a
# second job. Deliver 18 bytes, then notify the broker about a different exit,
# the requester's exit, and its duplicate. The worker is a stand-in.
MODELS = r'''
fn main() {
    s = list(JOBS + 2)
    s[JOBS] = bytes(64 * 16)
    set8(s[JOBS], 48, 259)
    set8(s[JOBS], 56, 200)
    m = bytes(96)
    set8(m, 0, 11)
    set8(m, 64, 259)
    m[42] = 1
    set8(m, 32, 150)
    if begun(s, m, "sample", "question") != 0 { return 1 }
    set8(m, 0, 13)
    other = begun(s, m, "sample", "again")
    if other == "the words this work was given are used up" { put("held ") }
    else if other == 1 { put("extra ") } else { return 3 }
    set8(m, 0, 22)
    m[40] = 2
    set8(m, 16, 72 | 18 << 32)
    paste(m, 72, "sample answer here")
    if from_worker(s, m, M_PIECE) != 1 { return 2 }
    set8(m, 16, 1 << 12)
    stopped_(s, m)
    put(decimal(words_left(s, 259)), " ")
    set8(m, 16, 1 << 11)
    stopped_(s, m)
    stopped_(s, m)
    put(decimal(words_left(s, 259)), " ", decimal(kind(s[0])))
    return 0
}
'''


if __name__ == "__main__":
    check("SB-13", "console", CONSOLE, (b"0\n", LOG),
          [('join("> ", without_key(w))', 'join("> ", w)', (b"0\n", RAW))],
          os_edits=[(ASK, 'if to == (MODELS | M_KEY << 8) and a == "sample" and b == "plum" { return 1 } return nil')])
    check("SB-16", "builder", BUILDER, (QUESTION + REPAIR, b""),
          [(r'put_in(q, "\x1e", " ")', "q", (SPLIT + REPAIR, b"")),
           (r'put_in(copied(s[S_WHY]), "\x1e", " ")', "s[S_WHY]",
            (QUESTION + REPAIR.replace(b"g h", b"g\x1eh"), b""))],
          edits=[('return host(5, "course", s[S_COURSE], e, nil)', 'return 0'),
                 ('d = host(5, 12, join("kits/", n), 0)', 'd = "critic"')],
          os_edits=[("return host(0, 1)", "return 0"),
                    (ASK, 'if to == (MODELS | M_ASK << 8) { put(b) } return nil')])
    check("SB-17", "models", MODELS, (b"held 200 stop 22 197 0", b""),
          [("words_used(s, j) s[i] = nil", "s[i] = nil", (b"held 200 stop 22 200 0", b"")),
           ("left_ -= s[k][J_GIVEN]", "left_ -= 0", (b"extra 200 stop 22 197 0", b""))],
          edits=[('d = read("/settings/models")', 'd = "sample|local|file|sample|500"'),
                 ('n = commit(m, A_MODEL | words << 8, sha256(talk), name)', 'n = 1'),
                 ('p = begin("models", o)', 'p = 22 + i'),
                 ('host(5, 8, j[J_WORKER])', 'put("stop ", decimal(j[J_WORKER]), " ")', 2)],
          os_edits=[("return host(5, 11)", "return bytes(128 * 128)")])
