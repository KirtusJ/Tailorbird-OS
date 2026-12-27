#!/usr/bin/env python3
"""What does a person read when a program stops by itself? Kirtus Justus, 26 December 2026: "The crash was isolated too. But, no error message."
stopped.py HUMBOLDT KERNEL.canary [WORDS of the names of some]
It builds the system from a copy in which some programs fail when a certain key is typed, and in which the machine code of one was
damaged. (One changed bit is not always enough: the check asks whether the code can do harm, not whether it is the right one.) There the desk
also writes into the log what its message says. What is shown is not changed. The gate is made to stop by a hardware error from the emulator."""
import os, re, shutil, subprocess, sys, tempfile, time
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); H, K = (os.path.abspath(x) for x in sys.argv[1:3]); only = sys.argv[3:]
from vm import *
T = tempfile.mkdtemp(prefix='stopped'); image = T + '/image.img'; bad = []; ALL = []
def build():
    D = T + '/tree'; shutil.copytree(R, D, ignore=shutil.ignore_patterns('.git', '*.iso', '*.img', 'canary.made', 'humboldt', 'source')); shutil.copy(K, D + '/kernel.canary')
    def put(f, old, new):
        s = open(f'{D}/{f}').read()
        if s.count(old) < 1: sys.exit(f'{f}: the place for the fault is not there: {old!r}')
        open(f'{D}/{f}', 'w').write(s.replace(old, new, 1))
    k = '    if key(g, K_ESC) { line_set(l, "") again(g) }\n'; put('programs/calculator.txt', k, k + "    if g[G_EVENT] == E_KEY and g[G_CHAR] == 'x' { l[0] = 1 / (g[G_KEY] - g[G_KEY]) }\n")
    k = '    if g[G_EVENT] == E_KEY { s[S_SAYS] = "" }\n'; put('programs/text.txt', k, k + "    if g[G_EVENT] == E_KEY and g[G_CHAR] == '~' { s[g[G_CHAR] * 100] = 1 }\n")
    k = '    if g[G_EVENT] == E_KEY {\n'; put('programs/ice.txt', k, k + "        if g[G_CHAR] == 'x' { z = list(1000000) i = 0 while 1 { z[i] = bytes(1000000) i += 1 } }\n")
    k = '    if g[G_EVENT] != E_KEY { return 0 }\n'; put('programs/web.txt', k, k + "    if g[G_CHAR] == '~' { write(\"/notes/not-allowed\", 1) host(5, 11) }\n")
    put('build.txt', '    return part(s, name, p, c)\n', '    if name == "drawing" { for i in 0 .. 16 { c[len(c) / 2 + i] = 15 } }\n    return part(s, name, p, c)\n')
    put('programs/desk.txt', '    paint_card(s, s[D_CARD])\n}', '''    l = app(s, app_called(s, t[T_WHICH]))
    log(join("CARD ", stop_title(t, piece_of(l, 1)), "|", join(stop_cause(t[T_WHY]), "|", stop_lost(t, may_of(s, t)), "|"), join(stop_more(waiting(s)), "|", decimal(s[D_CARD][G_HIGH]), "\\n")))
    if s[D_OPEN] { d = copied(stop_details(t)) for i in 0 .. len(d) { if d[i] < 32 { d[i] = ';' } } log(join("DETAILS ", d, "\\n")) }
    paint_card(s, s[D_CARD])\n}''')
    put('programs/desk.txt', '    if kind(t) != 3 { return 0 }\n    c = s[D_BAR][G_C]', '    if kind(t) != 3 { log("CARD none\\n") return 0 }\n    c = s[D_BAR][G_C]')
    s = open(D + '/system.txt').read(); s = s.replace('program start programs/start.txt', 'program start tests/programs/stopping.txt\nprogram start_ programs/start.txt'); open(D + '/system.txt', 'w').write(s)
    r = subprocess.run([H, 'run', 'build.txt', 'system.txt', '--read', '.', '--allow', 'programs', '--allow', 'log', '--memory', '1800000000', '--steps', '1000000000000', '--output', image], cwd=D, capture_output=True, text=True)
    if r.returncode: sys.exit('it does not build: ' + (r.stdout + r.stderr)[-600:])
def say(ok, w): print('good ' if ok else 'WRONG', w, flush=True); ok or bad.append(w)
def case(f): ALL.append(f); return f
class Desk(VM):
    def cards(s): return re.findall(r'^CARD ([^\r\n]*)', s.log(), re.M)
    def card(s, wait=1.5): time.sleep(wait); return (s.cards() or ['none'])[-1].split('|')
    def high(s): return int(s.card(0)[4])
    def press(s, which, wait=1.2):
        'the right one, the one beside it, or Details'
        y = 44 + s.high() - 32; s.click({'right': 1215, 'left': 1100, 'details': 930}[which], y); time.sleep(wait)
    def windows(s, wait=1.2): time.sleep(wait); l = re.findall(r'^WINDOWS ([^\r\n]*)', s.log(), re.M)[-1:] or ['']; return sorted(w.split('|')[0] for w in l[0].split(';') if '|' in w)
    def shot(s, n): time.sleep(.3); s.picture().save(OUT + 'stopped-' + n + '.png')
    def shown(s): p = s.picture().convert('RGB'); return p.getpixel((1262, 60)) == p.getpixel((1262, 70)) == (0xfa, 0xf7, 0xf0) or p.getpixel((1262, 60))
def start(n): v = Desk(disk(image), name='stopped-' + n); v.until('ready after', 90); v.until('MADE', 60); time.sleep(3); return v
LOST, SAFE = 'Anything you had not saved in it is lost. The rest of the system is still running.', 'Your files were not touched. The rest of the system is still running.'
@case
def text(v):
    v.key('meta_l-t'); time.sleep(2); v.type('write /notes/a.txt one\nopen text /notes/a.txt\n'); time.sleep(2); say('/notes/a.txt' in v.windows(), f'a text is open: {v.windows(0)}'); v.key('shift-grave_accent'); c = v.card()
    say(c[0] == 'Mockingbird has stopped' and c[2] == LOST and c[3] == '', f'it stops, and the message says {c[:3]}'); say(v.shown() is True, f'the message is on the screen {v.shown()}'); say('/notes/a.txt' not in v.windows(), 'its window is gone'); v.shot('text')
    v.press('details'); d = re.findall(r'^DETAILS ([^\r\n]*)', v.log(), re.M); say(bool(d) and 'Program: text;Reason 33: a place, size or value outside its limits;Place in its code: ' in d[-1], f'details: {d[-1:]}'); v.shot('details')
    v.press('right', 2.5); say('/notes/a.txt' in v.windows() and v.card(0)[0] == 'none', f'Open again brings the same file, and the message is gone: {v.windows(0)}')
    v.key('shift-grave_accent'); c = v.card(); say(c[0] == 'Mockingbird has stopped again', f'at once once more: {c[0]}'); v.shot('again'); v.press('right'); say(v.card(0)[0] == 'none' and '/notes/a.txt' not in v.windows(), 'the main button is Close then')
@case
def quiet(v):
    'nothing is said of what a person closed or ended'
    v.open('Calculator'); v.key('alt-f4'); v.open('Mockingbird'); v.key('alt-f4'); v.key('meta_l-t'); time.sleep(2); v.type('open clock\n'); time.sleep(1.5); v.click(210, 16); time.sleep(.4); v.type('echo calculator\n'); v.type('open calculator\n'); time.sleep(1.5)
    n = re.findall(r'^WINDOWS ([^\r\n]*)', v.log(), re.M)[-1]; p = [w.split('|')[2] for w in n.split(';') if w.startswith('Calculator')]; v.click(210, 16); time.sleep(.4)
    if p: v.type(f'stop {p[0]}\n')
    say(bool(p) and 'Calculator' not in v.windows(2), 'the Calculator was ended by a person'); say(not v.cards(), f'no message: {v.cards()}')
@case
def three(v):
    v.open('Calculator'); v.type('x'); a = v.card(); v.open('Mockingbird'); v.key('shift-grave_accent'); b = v.card(); v.open('Thin Ice'); v.type('x'); c = v.card(4); v.shot('three')
    say(a[0] == 'Calculator has stopped' and a[2] == SAFE and 'fault in the program' in a[1], f'the first: {a[:3]}'); say(b[0] == 'Mockingbird has stopped' and b[3].startswith('One more program'), f'the second: {b[0]}, {b[3]}')
    say(c[0] == 'Thin Ice has stopped' and 'more memory' in c[1] and c[3].startswith('2 more programs'), f'the third: {c[:2]}, {c[3]}'); t = []
    for _ in range(3): v.press('left'); t.append(v.card(0)[0])
    say(t == ['Mockingbird has stopped', 'Calculator has stopped', 'none'], f'closed one after the other: {t}')
    for _ in range(3): v.open('Calculator'); time.sleep(.3)
    v.type('x'); v.card(); v.press('left', 2); say(v.windows().count('Calculator') == 1 and v.card(0)[0] == 'none', f'a program with one window has one after Open again: {v.windows(0)}')
@case
def surf(v): v.open('Surfbird'); time.sleep(1); v.click(700, 700); v.key('shift-grave_accent'); c = v.card(); say(c[0] == 'Surfbird has stopped' and 'no permission' in c[1] and c[2] == LOST, f'something it may not do: {c[:3]}'); v.shot('surf')
@case
def installed(v):
    v.open('Tea timer'); time.sleep(1.5); say('Tea timer' in v.windows(), 'an installed application'); v.type('a'); c = v.card(2.5); say(c[0] == 'Tea timer has stopped' and c[2] == LOST, f'it stops: {c[:3]}'); v.press('right', 3); say('Tea timer' in v.windows(), 'Open again opens it'); v.key('alt-f4')
    v.open('Bent spoon'); c = v.card(3); say(c[0] == 'Bent spoon could not be opened' and 'did not pass the check' in c[1], f'its code was changed: {c[:3]}'); v.shot('bent')
@case
def refused(v): v.open('Drawing'); c = v.card(2.5); say(c[0] == 'Drawing could not be opened' and 'did not pass the check' in c[1] and c[2].startswith('Your files were not touched'), f'a program of the system whose code was changed: {c[:3]}'); v.shot('refused'); v.press('right'); say(v.card(0)[0] == 'none', 'the main button is Close')
@case
def screen(v):
    v.open('Calculator'); v.key('meta_l-t'); time.sleep(2); v.type('write /notes/end screen\n'); t = time.time(); v.until('CARD The screen', 30); say(time.time() - t < 6, f'the desk is back {time.time() - t:.1f} s after the part for the screen was ended'); c = v.card(2); say(c[0] == 'The screen had to start again', f'and says {c[:3]}'); v.shot('screen'); v.press('right'); v.open('Mockingbird'); say('Something new' in v.windows(), f'and works: {v.windows(0)}')
@case
def gate(v):
    v.open('Mockingbird'); v.type('hello'); time.sleep(.5); a = v.picture().convert('RGB'); v.do('nmi'); time.sleep(3); b = v.picture().convert('RGB'); v.shot('gate'); say('has to stop' in v.log(), 'the gate has to stop')
    say(b.getpixel((284, 236)) == (0xb5, 0x53, 0x2f) and b.getpixel((300, 545)) == (0x15, 0x23, 0x2b), f'its message is on the screen: {b.getpixel((284, 236))} {b.getpixel((300, 545))}'); say(a.crop((0, 0, 280, 800)).tobytes() == b.crop((0, 0, 280, 800)).tobytes(), 'what was there beside it can still be read')
if __name__ == '__main__':
    build()
    for f in ALL:
        if only and f.__name__ not in only: continue
        v = start(f.__name__); f(v); f.__name__ == 'gate' or say('has to stop' not in v.log(), f'{f.__name__}: the system runs'); v.end()
    shutil.rmtree(T); print(f'{len(bad)} wrong'); sys.exit(bool(bad))
