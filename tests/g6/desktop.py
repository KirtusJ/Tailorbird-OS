#!/usr/bin/env python3
"""Exercise SH-05, NW-05 and NW-08 offline. Run from the OS tree with
HUMBOLDT=/path/to/humboldt python3 tests/g6/desktop.py.

Each case runs whole functions selected from the working tree. Only temporary
copies lose a guard. A compile error, crash or unrelated change never counts
as detecting an omission. No socket, display, image or device is required.
"""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from source import select

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
HUMBOLDT = os.environ.get("HUMBOLDT", ROOT.parent / "Humboldt/humboldt")


def case(code, fixture, source, checks, controls):
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        for lib in ("words", "url"):
            shutil.copyfile(ROOT / f"lib/{lib}.txt", root / f"{lib}.txt")
        program = root / "case.txt"
        driver = (HERE / f"desktop-{fixture}.txt").read_text(encoding="utf8")

        permissions = ["--allow", "log"] if fixture == "dhcp" else []

        def run(label, body, failed=()):
            program.write_text(driver + "\n" + body, encoding="utf8")
            p = subprocess.run([HUMBOLDT, "run", program, *permissions], capture_output=True,
                               text=True, timeout=30, stdin=subprocess.DEVNULL)
            want = "".join(f"{name} {int(name not in failed)}\n" for name in checks.split())
            if p.returncode or p.stdout != want:
                raise SystemExit(f"{code} {label} failed ({p.returncode})\n"
                                 f"expected\n{want}received\n{p.stdout}{p.stderr}")
            print(code, label, "PASS", *failed, flush=True)

        run("production", source)
        for guard, failed in controls:
            if not failed.split() or not set(failed.split()) <= set(checks.split()):
                raise ValueError(f"{code} unknown omission result {failed!r}")
            # An opening brace means omit the whole one-line guard.
            # Human-readable error strings can change without changing this test.
            if guard.endswith("{"):
                lines = [line.strip() for line in source.splitlines()
                         if line.strip().startswith(guard) and line.endswith("}")]
                if len(lines) != 1:
                    raise ValueError(f"{code} could not isolate {guard}")
                guard = lines[0]
            if source.count(guard) != 1:
                raise ValueError(f"{code} could not isolate {guard}")
            run("omission detected", source.replace(guard, ""), failed.split())


def main():
    case("SH-05", "screen",
         select("lib/os", "arg int", "SEES")
         + select("lib/screen", "", "BARE ABOVE BELOW GHOST POPUP ROUND_ FIXED T_PAPER")
         + select("lib/draw", "box bx by bw bh larger smaller moved common")
         + select("programs/screen",
                  "num put_num u bar open paper_on windows_of wbox flags hidden on_screen usable show",
                  "S_N S_WIN S_SHEETS S_WAITERS WIN W_OWNER W_FLAGS W_STALL W_ROWS W_BOX "
                  "W_STATE N_SCALE N_WIDE N_HIGH N_WAITERS"),
         "frame reserve desk waiters",
         [("v = v & -1 - ((ABOVE | BELOW | GHOST | POPUP | BARE | ROUND_) << 32)", "frame"),
          ("if n > 25 { return nil }", "reserve"),
          ("if n == 64 { return reply(m, 1) }", "waiters")])

    # Pull only fields used by the current DHCP handler. Renewal no longer
    # needs the previous-address slot once the network service tracks mode.
    dhcp = select("programs/net", "dhcp_in")
    if "only_plain(" in dhcp:
        dhcp += select("programs/net", "only_plain")
    if "lease_times(" in dhcp:
        dhcp += select("programs/net", "lease_times dhcp_transaction", "N_REQUESTED N_REBIND N_HELD")
        dhcp += "fn lease_fixture(s) { s[N_REQUESTED] = now() s[N_HELD] = bytes(8 * 1640) }\n"
    else:
        dhcp += "fn lease_fixture(s) {}\n"
    old = " N_OLD" if "N_OLD" in dhcp else ""
    case("NW-05", "dhcp",
         select("lib/os", "", "SECOND")
         + dhcp + select("programs/net", "",
                  "N_MAC N_IP N_MASK N_WAY N_NAMES N_DHCP N_DHCPTIME N_DHCPID N_SERVER "
                  "N_LEASE N_END N_SIGN N_UP N_FIRST N_T REC FREE LISTENS" + old),
         "valid byte1 byte2 byte3 byte4",
         [(" or get4b(d, 236) != 0x63825363", "byte1 byte2 byte3 byte4")])

    case("NW-08", "http",
         select("lib/os", "", "SECOND")
         + select("lib/http", "fetch all_of length_said length_in behind header",
                  "H_STATUS H_TYPE H_URL H_BODY H_JAR MOST"),
         "downgrade host port same changed remote complete short",
         [("if u[0] and not x[0] {", "downgrade"),
          ('if o[H_STATUS] > 306 and way != "GET" and (x[1] != u[1] or x[2] != u[2]) {', "host port"),
          ("if want >= 0 or next >= 0 {", "short")])


if __name__ == "__main__":
    main()
