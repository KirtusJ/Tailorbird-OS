"""Compile Taylor's real window and command clients, then exercise their request boundary.

The second build substitutes only lab services, note I/O, and a driver. It grants
no network access. Only a throwaway folder has read and write grants.
The captured strings are what the clients hand off
to W_WORK or to an outstanding model question, not evidence of network behavior.
"""
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
LISTING = "alpha|local|device|first|100|no\nbeta|openai|https://test.invalid|second|100|no\n"

# The service IDs come from the actual os and stall constants at link time.
SERVICES = r'''
fn ask(to, a, b, c) {
    if to == (MODELS | M_LIST << 8) { return read("models") }
    if to == (FILES | REMOVE << 8) {
        r = number(read("remove"))
        if r == 1 { return 1 }
        if r == 2 { return 0 }
        if r == 3 { return "refused" }
        return nil
    }
    if to == (WEIGH | W_WORK << 8) { put(join("[", b, "]", a, "\n~\n")) return 3 }
    if to == (WEIGH | W_STOP << 8) { return 1 }
    return nil
}
fn note_write(path, d) { return 1 }
fn answer_to_model(w) { put(join("reply=", w, "\n")) }
fn incoming(k, text) {
    m = bytes(96 + len(text))
    set8(m, 0, 70)
    set8(m, 8, T_TELL)
    set8(m, 16, k)
    set8(m, 24, 96 | len(text) << 32)
    m[40] = 1
    m[41] = 2
    set8(m, 64, 3)
    paste(m, 96, text)
    return m
}
'''

DRIVER = r'''
fn main(actions, selected) {
    @INIT
    at = 0
    while at < len(actions) {
        end = find(actions, '\n', at)
        k = actions[at]
        w = actions[at + 1 : end]
        at = end + 1
        if k == 'm' { @CHOOSE }
        if k == 's' { @STALE }
        if k == 'u' { @HEAR }
        if k == 'a' { @TOLD(x, incoming(B_ANSWER, w)) }
        if k == 'q' { @TOLD(x, incoming(B_ASK, w)) }
        if k == 'f' { @TOLD(x, incoming(B_FAILED, w)) }
        if k == 'w' { @DRAIN }
    }
    return 0
}
'''
WINDOW = {
    "INIT": '''x = list(42)
    for i in 0 .. 42 { x[i] = 0 }
    x[S_TALK] = list(TALKS) x[S_TIMES] = list(TALKS) x[S_HIGHS] = list(TALKS)
    x[S_NEXT] = "" x[S_TARGET] = "" x[S_LAST] = "" x[S_TITLE] = ""
    x[S_RECENT] = "" x[S_PENDING] = "" x[S_MODELS] = selected''',
    "CHOOSE": "choose_model(x, number(w))",
    "STALE": "x[S_MODELS] = selected",
    "HEAR": "x[S_WISH] = line_of(w, 2000) if x[S_STALL] == 0 { hear(x) } else { hear_beside(x) }",
    "TOLD": "told",
    "DRAIN": 'if x[S_STALL] == 0 and len(x[S_NEXT]) > 0 { y = x[S_NEXT] x[S_NEXT] = "" begin_work(x, y) }',
}
LINES = {
    "INIT": "x = talk_begins()",
    "CHOOSE": '''if w == "1" { talk_hears(x, "model alpha") } else if w == "2" { talk_hears(x, "model beta") } else { talk_hears(x, "model") }''',
    "STALE": "x[T_PROFILE] = model_profile(selected, x[T_MODEL])",
    "HEAR": "talk_hears(x, w)",
    "TOLD": "talk_told",
    "DRAIN": "talk_looks(x)",
}


def instrument(path, pattern, replacement):
    text, count = re.subn(pattern, lambda _: replacement, path.read_text("utf8"), flags=re.M | re.S)
    if count != 1:
        raise ValueError((path.name, pattern, count))
    path.write_bytes(text.encode())


def exercise(humboldt, tmp):
    def invoke(*args):
        return subprocess.check_output([humboldt, *args], cwd=tmp, timeout=40).decode("utf8")

    for path in (ROOT / "lib").glob("*.txt"):
        shutil.copyfile(path, tmp / path.name)
    for name in ("tailorbird", "terminal", "console"):
        shutil.copyfile(ROOT / "programs" / (name + ".txt"), tmp / (name + ".txt"))
        invoke("make", name + ".txt", name + ".hb")
    instrument(tmp / "os.txt", r"^fn ask\([^\n]+", SERVICES)
    instrument(tmp / "os.txt", r"^fn reply\([^\n]+", "fn reply(m, v) { return 1 }")
    instrument(tmp / "os.txt", r"^fn now\([^\n]+", "fn now() { return 1 }")
    instrument(tmp / "stall.txt", r"^fn still\(m\).*?^\}", "fn still(m) { return 1 }")
    instrument(tmp / "voice.txt", r"^fn said_as\(.*?^\}", r'''fn said_as(name, a, b) { put(join("voice=", name, "\n")) return name }''')
    instrument(tmp / "tailorbird.txt", r"^fn main\(wish\)", "fn original_main(wish)")
    for path, memory, waiting in (("tailorbird", "MEMORY", "s[S_QUESTION]"), ("talk", '"/notes/What Taylor should remember.txt"', "t[T_ASKED]")):
        file = tmp / (path + ".txt")
        text = file.read_text("utf8")
        text = text.replace(f"read({memory})", 'read("note")').replace(f"write({memory},", f"note_write({memory},")
        file.write_bytes(text.encode())
        instrument(file, re.escape("host(5, 3, " + waiting + ", w)"), "answer_to_model(w)")
    (tmp / "note").write_bytes(b"LOCAL_NOTE_703")
    (tmp / "models").write_bytes(LISTING.encode())

    for name, client, driver in (
        ("window", (tmp / "tailorbird.txt").read_text("utf8"), WINDOW),
        ("lines", "use talk\nfn say_line(t, text) { return 1 }\n", LINES),
    ):
        body = DRIVER
        for key, value in driver.items():
            body = body.replace("@" + key, value)
        (tmp / "session.txt").write_bytes((client + "\n" + body).encode())
        invoke("make", "session.txt", "session.hb")

        def play(actions, prior=LISTING, removed=True):
            (tmp / "actions").write_bytes(actions.encode())
            (tmp / "selected").write_bytes(prior.encode())
            (tmp / "remove").write_bytes(str(int(removed)).encode())
            return invoke("run", "session.hb", "actions", "selected", "--read", ".",
                          "--write", ".", "--allow", "time", "--allow", "functions")

        def require(value, log):
            if not value:
                raise ValueError((name, log))

        exchange = "m1\nuQUESTION_471\naANSWER_351\n"
        log = play(exchange + "uFOLLOWUP_832\n")
        require("[alpha]FOLLOWUP_832" in log and log.count("QUESTION_471") == 2 and "ANSWER_351" in log, log)
        log = play(exchange + "uSECOND_231\naSECOND_REPLY_194\nuTHIRD_197\n")
        following = log.split("[alpha]THIRD_197")[-1]
        require("SECOND_231" in following and "SECOND_REPLY_194" in following and "QUESTION_471" not in following, log)
        log = play("uOFFLINE_701\naKIT_701\nm1\nuremember that PRIVATE_976\nusystem check\nuwhat do you remember\nuFRESH_187\n")
        require("[alpha]FRESH_187\n~" in log and "voice=noted" in log and "LOCAL_NOTE_703" not in log, log)
        log = play(exchange + "m2\nuOTHER_732\nm1\n")
        require("[beta]OTHER_732\n~" in log and "voice=bad_busy" in log, log)
        for reply in (1, 0, 2, 3):
            success = reply == 1
            log = play(exchange + "uforget everything\nuAFTER_689\n", removed=reply)
            expected = "voice=forgotten" if success else "voice=bad_forget"
            require(expected in log and "[alpha]AFTER_689\n~" in log and ("voice=forgotten" in log) == success, log)
        log = play("m1\nuBUSY_926\nqUP_183\nuremember that LOCAL_263\nusystem privacy\nuforget everything\nm2\nuREPLY_695\naANSWER_754\nuFOLLOW_932\n")
        require(log.count("voice=bad_busy") == 2 and log.count("reply=") == 1 and "reply=REPLY_695" in log
                and "[alpha]FOLLOW_932" in log and "LOCAL_263" not in log, log)
        log = play("m1\nuEARLY_901\nuPENDING_297\nm2\nustop\nw\nm2\nuCLEAN_129\n")
        require("voice=bad_busy" in log and "PENDING_297" not in log and "[beta]CLEAN_129\n~" in log, log)
        log = play("m1\nuFAILED_121\nuPENDING_714\nfABORTED_392\nw\nuNEW_842\n")
        require("PENDING_714" not in log and "[alpha]NEW_842\n~" in log and log.count("FAILED_121") == 1, log)
        for old in (LISTING.replace("device", "previous"), LISTING + LISTING, ""):
            log = play("m1\ns\nuWITHHELD_939\n", prior=old)
            require("voice=bad_changed" in log and "WITHHELD_939" not in log, log)
        # Decline all replies and discard queued work if the destination changed.
        prior = LISTING.replace("first", "different")
        log = play("m1\nuPRIMARY_186\nqFOLLOW_182\ns\nuWITHHELD_589\nw\n", prior=prior)
        require("voice=bad_changed" in log and "WITHHELD_589" not in log and "reply=" not in log, log)
        log = play("m1\nuPAUSE_980\nuQUEUED_642\ns\naANSWER_648\nw\n", prior=prior)
        require("voice=bad_changed" in log and "QUEUED_642" not in log, log)
        # A local command, even with polite prefixes, never becomes a model answer.
        log = play("m1\nuQUESTION_705\nqREPLY_347\nuTaylor, please remember that LOCAL_381\n"
                   "uPlease system check!\nuwhat do you remember?\nuMY_ANSWER_193\n")
        require("voice=noted" in log and log.count("reply=") == 1 and "reply=MY_ANSWER_193" in log
                and "LOCAL_381" not in log and "LOCAL_NOTE_703" not in log, log)
        # Truncating context must not split UTF-8 characters.
        question = "x" * 1499 + "☀"
        answer = "y" * 2999 + "☀"
        log = play("m1\nu" + question + "\na" + answer + "\nuCHANGED_462\n")
        after = log.split("[alpha]CHANGED_462")[-1]
        require("x" * 1499 in after and "y" * 2999 in after and "☀" not in after, log[-120:])
        if name == "lines":
            log = play(exchange + "umodel unknown\nuNO_PREVIOUS_928\n")
            require("voice=bad_changed" in log and "[]NO_PREVIOUS_928\n~" in log, log)
            log = play(exchange + "uModel beta\nuCHANGED_729\n")
            require("[beta]CHANGED_729\n~" in log, log)
        print(name, "passed", 20 if name == "lines" else 18, "Taylor request and refusal scenarios")


if __name__ == "__main__":
    executable = Path(sys.argv[1] if len(sys.argv) > 1 else os.environ["HUMBOLDT"]).resolve()
    with tempfile.TemporaryDirectory() as folder:
        exercise(executable, Path(folder))

