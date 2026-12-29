"""Exercise the desk, maker and checkweighman with offline OS fixtures."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from source import ROOT, select

HERE = Path(__file__).resolve().parent
HUMBOLDT = Path(os.environ["HUMBOLDT"]).resolve()


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"Expected one {old!r} in the selected source")
    return text.replace(old, new)


def verify(label, fixture, source, expected, controls):
    with tempfile.TemporaryDirectory() as directory:
        folder = Path(directory)
        for name in ("words", "json"):
            shutil.copyfile(ROOT / "lib" / (name + ".txt"), folder / (name + ".txt"))
        file = folder / "case.txt"
        driver = (HERE / ("work-" + fixture + ".txt")).read_text()

        def run(code, want):
            file.write_text(driver + "\n" + code)
            p = subprocess.run([HUMBOLDT, "run", file, "--steps", "50000000", "--memory", "64000000"],
                               stdin=subprocess.DEVNULL, text=True, capture_output=True, timeout=20)
            if p.returncode or p.stdout != want:
                raise AssertionError(f"{label} exit {p.returncode}, expected {want!r}, "
                                     f"got {p.stdout!r} {p.stderr}")

        run(source, expected)
        for old, new, symptom in controls:
            if symptom == expected:
                raise ValueError("A control must predict a different observation")
            run(once(source, old, new), symptom)
        print(f"{label} passed. Controls reproduced: {len(controls)}")


def picker():
    code = (select("lib/os", "arg int") + select("lib/stall", "stall_of")
            + select("lib/files", "last_of folder_of")
            + select("lib/browse", "", "B_ZONE") + select("lib/gui", "", "G_AGAIN G_FIELD")
            + select("programs/desk", "choose_file", "D_PICK D_FOR D_SAVE D_SURE D_LOOK D_NAME"))
    verify("SB-03", "picker", code, "shown " * 5 + "declined end",
           [(" and s[D_SAVE] != 1", " and s[D_SAVE] > 2", "shown " * 6 + "end")])


def maker():
    code = (select("lib/os", "two options", "TIMES RANDOMS LOGS SECOND")
            + select("programs/maker", "part_name start smaller_one larger_one",
                     "M_WHO M_IN M_LIMITS M_HOW M_ANSWER M_OUT SIZE_"))
    code = code.replace("begin(", "fake_begin(").replace("now()", "clock(c[M_WHO])")
    code = once(code, "lives(c[M_WHO])", "fake_lives(c[M_WHO])")
    code = once(code, "host(5, 9, p)", "poll(c[M_WHO])")
    code = once(code, "host(5, 8, p)", "fake_stop(c[M_WHO])")
    expected = "768:/0/01 512:stop3/3/00 512:stop1/3/00 16:stop3/3/00 end"
    verify("SB-10", "maker", code, expected, [
        ("1 << 29", "1 << 30", expected.replace("512:", "768:")),
        ("180 * SECOND", "181 * SECOND", expected.replace("stop3/3/00", "/0/01")),
        ("not fake_lives(c[M_WHO]) or ", "", expected.replace("stop1", "stop3")),
    ])


def weigh(functions):
    text = (ROOT / "programs/weigh.txt").read_text()
    constants = " ".join(x.split()[1] for x in text.splitlines() if x.startswith("const "))
    return (select("programs/weigh", functions, constants)
            + select("lib/draw", "smaller") + select("lib/os", "arg", "SECOND")
            + select("lib/stall", "stall_of", "W_USE"))


def tools():
    code = weigh("may_use room_of single_line only_text partner_names partner_line has_line "
                 "use_line run_partner values_in behind_word folded clean")
    code = code.replace("read(", "fake_read(")
    code = once(code, "host(5, 33, 68,", "journal(token, 68,")
    code = code.replace("host(5, 3, token,", "refused(token,")
    expected = "ask name name call full end"
    verify("SB-01", "tools", code, expected, [
        ("not single_line(t)", "not only_text(t)", "ask ask ask call full end")])
    verify("SB-06", "tools", code, expected, [
        ("- s[S_SEEN] > 900", "- s[S_SEEN] > 901", "ask name name call call end")])


def paths():
    code = weigh("folder_name free_name free_file path_for third_line") + select("lib/files", "last_of")
    expected = "/programs/words-script-2.txt /programs/garden.txt /notes/words.txt"
    verify("SB-11", "path", code, expected, [
        ('n = join(n, "-script")', 'n = n', expected.replace("words-script-2", "words"))])


def install():
    code = weigh("install room_of first_line third_line only_text clean")
    code = code.replace("read(", "fake_read(").replace("sha256(", "digest(")
    expected = "empty kind libs ask end"
    verify("SB-09", "install", code, expected, [
        ('if len(t) == 0 { return reply(m, "there is nothing in it") }', "", "ask kind libs ask end"),
        ("find(k, ' ', 0) < len(k) or ", "", "empty ask libs ask end"),
        ('if kind(x) != 2 { x = "" }', 'if kind(x) != 2 { x = more }', "empty kind compile ask end"),
    ])


def record():
    code = (weigh("run folder_name hex_of purse")
            + select("lib/os", "options none two",
                     "FILES SCREEN DESK SYSTEM TIMES RANDOMS LOGS READS WRITES")
            + select("lib/files", "", "FOLDER"))
    code = code.replace("read(", "record_read(").replace("sha256(", "digest(")
    # Observe the value at the comparison boundary. A missing sum must
    # already have been normalized. Stop the control before a type error.
    test = "if hex_of(digest(p)) != x"
    code = once(code, test, 'if kind(x) != 2 { return "unhandled" } ' + test)
    refusal = "its program is not the one that was installed\n"
    verify("SB-09 record", "record", code, refusal * 2 + "started", [
        ('if kind(x) != 2 { x = "" }', "", "unhandled\n" + refusal + "started")])


if __name__ == "__main__":
    picker()
    maker()
    tools()
    paths()
    install()
    record()
