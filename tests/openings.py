#!/usr/bin/env python3
"""How many windows are there, after somebody clicked the same thing again and again? Reported by Kirtus Justus on 25 December 2026: each click on
"Connected" opened one more Settings. Programs with the word `single` in assets/apps.txt have one window, and a file is open in one window of a program.
usage: openings.py IMAGE [WORDS of the names of some], with IMAGE from: image_with.sh HUMBOLDT KERNEL.canary tests/programs/windows_seen.txt IMAGE"""
import os, re, sys, time
from vm import *
image = os.path.abspath(sys.argv[1]); only = sys.argv[2:]; bad = []; ALL = []
def say(ok, w): print('good ' if ok else 'WRONG', w, flush=True); ok or bad.append(w)
def case(f): ALL.append(f); return f
class Seen(VM):
    def windows(s, wait=1.2):
        'title, hidden, in front, number of the program, x, y'
        time.sleep(wait); l = re.findall(r'^WINDOWS ([^\r\n]*)', s.log(), re.M)[-1:] or ['']
        return [(t, int(a) & 1, int(a) >> 1 & 1, int(p), int(x), int(y)) for t, a, p, x, y in (w.split('|') for w in l[0].split(';') if w.count('|') == 4)]
    def titles(s, wait=1.2): return sorted(w[0] for w in s.windows(wait))
    def file(s, k): x = re.findall(r'^FILE_' + k + r' ([^\r\n]*)', s.log(), re.M); return x[-1] if x else None
    def connected(s): s.click(1100, 16)
    def line(s, t, wait=1.8): s.type(t + '\n'); time.sleep(wait)
    def page(s):
        'which page of Settings is chosen, by its colour'
        w = [w for w in s.windows(.3) if w[0] == 'Settings'][-1]; p = s.picture().convert('RGB'); c = [p.getpixel((w[4] + 12 + 150, w[5] + 12 + i * 38 + 17)) for i in range(7)]; k = [i for i in range(7) if c.count(c[i]) == 1]; return k[0] if len(k) == 1 else c
def start(n): v = Seen(disk(image), name='openings-' + n); v.until('ready after', 90); time.sleep(6); return v
SINGLE = {'Settings': 'Settings', 'AI models': 'Models', 'Guide': 'Guide', 'Task Manager': 'System', 'Clock': 'Clock', 'Calculator': 'Calculator', 'Thin Ice': 'Thin Ice', 'Tailorbird': 'Tailorbird'}

@case
def connected(v):
    for _ in range(8): v.connected(); time.sleep(.05)
    w = v.windows(3); say(len(w) == 1 and w[0][0] == 'Settings', f'eight quick clicks on Connected: {[x[0] for x in w]}'); say(v.page() == 3, f'and it is the page about the network: {v.page()}')
    for _ in range(3): v.connected(); time.sleep(.6)
    w = v.windows(); say(len(w) == 1 and w[0][1:3] == (0, 1), 'three slow ones: one window, in front, not put away')
    v.click(w[0][4] + 60, w[0][5] + 28); time.sleep(.5); say(v.page() == 0, 'another page is chosen'); v.connected(); time.sleep(1.5); say(v.page() == 3, f'Connected brings the network back: {v.page()}')
    v.click(200, 16); w = v.windows(); say(w[0][1] == 1, 'it is put away'); v.connected(); w = v.windows(); say(len(w) == 1 and w[0][1:3] == (0, 1), 'Connected brings it out again')
    v.key('meta_l-t'); w = v.windows(2); say(len(w) == 2 and not dict((x[0], x[2]) for x in w)['Settings'], 'a Terminal lies in front'); v.connected(); w = v.windows(); say(len(w) == 2 and dict((x[0], x[2]) for x in w)['Settings'] == 1, 'Connected brings Settings to the front')
@case
def early(v):
    'Settings from the menu, and Connected before its window is there: the later wish counts'
    v.key('meta_l'); time.sleep(.6); v.type('Settings'); time.sleep(.3); v.key('ret'); v.connected(); v.connected(); w = v.windows(3); say(len(w) == 1 and v.page() == 3, f'Connected right after Settings: {len(w)} window, page {v.page()}')
@case
def gone(v):
    'one that was stopped, and one that is closing, must not stand in the way'
    v.connected(); a = v.windows(2)[0][3]; v.key('meta_l-t'); time.sleep(2); p = [w[3] for w in v.windows() if w[0] == 'Settings'][0]
    v.line(f'stop {p}'); say('Settings' not in v.titles(), 'Settings was stopped'); v.connected(); w = [x for x in v.windows(2.5) if x[0] == 'Settings']; say(len(w) == 1, 'Connected starts it again')
    for i in range(4): v.key('alt-f4'); v.connected(); time.sleep(.1 * i)
    w = v.titles(3); say(w.count('Settings') == 1, f'closed and opened four times at once: {w}')
@case
def singles(v):
    for n, t in SINGLE.items():
        for _ in range(3): v.open(n)
        w = v.titles(1.5 if n != 'Tailorbird' else 4); say(sum(x.startswith(t) for x in w) == 1, f'{n}, three times from the menu: {w}')
    for _ in range(2): v.key('meta_l-t'); time.sleep(1)
    v.open('Files'); v.open('Files'); w = v.titles(); say(w.count('Terminal') == 2 and sum(x.startswith('Files') for x in w) == 2, 'Terminal and Files can have several')
@case
def lost(v):
    'the same file opened twice, a change saved from each window that there is: is the first one still in it?'
    v.key('meta_l-t'); time.sleep(2); v.line('write /notes/a.txt one\nopen text /notes/a.txt'); v.click(210, 16); time.sleep(.5); v.line('open text /notes/a.txt'); n = len(v.windows()); v.key('ctrl-end'); v.type(' two'); v.key('ctrl-s'); time.sleep(1)
    if n > 2: v.click(380, 16); time.sleep(.6)
    v.key('ctrl-end'); v.type(' three'); v.key('ctrl-s'); time.sleep(1.5); x = v.file('A') or ''; say('two' in x and 'three' in x, f'{n - 1} window(s) with it, and the file has {x!r}')
@case
def file(v):
    'one file, one window'
    v.key('meta_l-t'); time.sleep(2); v.line('write /notes/a.txt one'); v.line('open text /notes/a.txt'); n = len(v.windows()); v.windows(); v.click(640, 300)
    def term(t): v.click(200, 16); time.sleep(.5); (dict((x[0], x[2]) for x in v.windows(.3)).get('Terminal') or v.click(200, 16)); time.sleep(.5); v.line(t)
    term('open text /notes/a.txt'); a = v.windows(); term('edit /notes/a.txt'); b = v.windows(); say(len(a) == len(b) == 2 and b[1][2] == 1, f'the same text three times: {[x[0] for x in b]}, and it is in front')
    v.key('ctrl-end'); v.type(' two'); v.key('ctrl-s'); time.sleep(1); term('open text /notes/a.txt'); v.key('ctrl-end'); v.type(' three'); v.key('ctrl-s'); time.sleep(1); x = v.file('A') or ''; say('one' in x and 'two' in x and 'three' in x, f'what was typed after each opening is in the file, nothing was lost: {x!r}')
    v.type(' four'); v.key('alt-f4'); time.sleep(1); term('open text /notes/a.txt'); w = v.windows(); say(len(w) == 2, 'while it asks about something unsaved: no second window'); v.picture().save(OUT + 'openings-asks.png')
    # another text, and its new name is the one of the first
    term('open text'); w = v.windows(); say(len(w) == 3, 'a text without a name gets a window of its own'); v.type('new'); v.key('ctrl-s'); time.sleep(1.5); v.type('a.txt'); v.key('ret'); time.sleep(1.2); v.key('ret'); time.sleep(1.2); v.picture().save(OUT + 'openings-taken.png'); say('one' in (v.file('A') or ''), 'it cannot be saved over the file of the other window')
    for _ in range(5): v.key('backspace')
    v.type('b.txt'); v.key('ret'); time.sleep(1.5); say((v.file('B') or '').startswith('new'), 'under another name it can'); term('open text /notes/b.txt'); w = v.windows(); say(len(w) == 3, f'the new name counts as well: {[x[0] for x in w]}')
    term('open drawing'); v.drag(500, 400, 700, 500); v.key('ctrl-s'); time.sleep(1.5); v.key('ret'); time.sleep(2.5)
    for p in ('pictures', 'macaw'):
        term(f'open {p} /pictures/Drawing.png'); time.sleep(3); n = len(v.windows()); term(f'open {p} /pictures/Drawing.png'); time.sleep(2); say(len(v.windows()) == n, f'the same picture twice in {p}: {v.titles()}')
if __name__ == '__main__':
    for f in ALL:
        if only and f.__name__ not in only: continue
        v = start(f.__name__); f(v); l = re.findall(r'(\w+ stopped: (?!0\b|43\b)\d+[^\r\n]*)', v.log()); say(not l, f'{f.__name__}: no program stopped by itself {l or ""}'); v.end()
    print(f'{len(bad)} wrong'); sys.exit(bool(bad))
