"""Compare the shipped enrollment KDF with hashlib. Usage: python3 tests/password.py ./hall.humboldt"""
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
H = str(Path(sys.argv[1]).resolve())
with tempfile.TemporaryDirectory() as folder:
    tmp = Path(folder)
    for src in ("crypto", "sha", "password"):
        shutil.copy(ROOT / "lib" / (src + ".txt"), tmp)
    (tmp / "check.txt").write_text("""use password
fn main(p, s) {
    k = password_key(p, s)
    if kind(k) != 2 { put("refused") return 0 }
    put(k)
}
""")
    subprocess.run([H, "make", "check.txt", "check.hb"], cwd=tmp, check=True)
    for length, salt_size in ((15, 32), (64, 32), (65, 32), (96, 32), (15, 31), (15, 33)):
        password = bytes(range(length))
        salt = bytes(range(salt_size))
        (tmp / "input").write_bytes(password)
        (tmp / "salt").write_bytes(salt)
        out = subprocess.check_output([H, "run", "check.hb", "input", "salt",
                                       "--allow", "functions"], cwd=tmp)
        expected = (hashlib.pbkdf2_hmac("sha256", password, salt, 600000, 32)
                    if salt_size == 32 else b"refused")
        if out != expected:
            raise SystemExit(f"KDF disagreement for input {length} and salt {salt_size}")
print("PBKDF2-HMAC-SHA256 at 600000 rounds agreed for lengths 15, 64, 65, 96. Both invalid salt lengths refused.")

# The published vectors have a shorter salt and fewer rounds. Adapt only the
# isolated driver's two input constants, retaining the compiled hall unchanged.
# Our 32-byte KDF produces block 1 of each RFC 7914 section 11 vector.
with tempfile.TemporaryDirectory() as folder:
    tmp = Path(folder)
    for src in ("crypto", "sha"):
        shutil.copy(ROOT / "lib" / (src + ".txt"), tmp)
    (tmp / "vector.txt").write_text("use password\nfn main(p, s) { put(password_key(p, s)) }\n")
    for p, s, rounds, hex_key in (
        ("passwd", "salt", 1, "55ac046e56e3089fec1691c22544b605f94185216dde0465e68b9d57c20dacbc"),
        ("Password", "NaCl", 80000, "4ddcd8f60b98be21830cee5ef22701f9641a4418d04c0414aeff08876b34ab56"),
    ):
        code = (ROOT / "lib/password.txt").read_text().replace("len(salt) != 32", "len(salt) != 4")
        (tmp / "password.txt").write_text(code.replace("PASSWORD_ROUNDS = 600000", f"PASSWORD_ROUNDS = {rounds}"))
        out = subprocess.check_output([H, "run", "vector.txt", "=" + p, "=" + s,
                                       "--allow", "functions"], cwd=tmp)
        if out != bytes.fromhex(hex_key):
            raise SystemExit(f"RFC 7914 block 1 differs for c={rounds}")
print("Both RFC 7914 section 11 vectors agreed for the first 32 bytes.")
