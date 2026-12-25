"""leaving.py IMAGE: switching off with something unsaved. The computer has to stay on until a person has answered, to switch off by itself
when nothing is unsaved, and to do it without asking when a person says it a second time. Whether it is on, QEMU says; what a file holds, the files say."""
import sys
from vm import *
W, H = 1280, 800; bad = 0
MX, MY = 8, 38                                      # where the menu lies
def say(ok, t):
    global bad; bad += not ok; print(('good  ' if ok else 'WRONG ') + t, flush=True)
def start(n):
    v = VM(disk(sys.argv[1]), ' -nic none', name='leaving' + n); v.until('network|desk|ready', 90); time.sleep(6); return v
def choose(v, off=True):
    v.key('meta_l'); time.sleep(1); v.click(MX + (476 if off else 372) + 40, MY + 512 + 16); time.sleep(.3)
def gone(v, t):
    end = time.time() + t
    while time.time() < end and v.on(): time.sleep(.1)
    return not v.on()
def drawn(v):
    v.open('drawing'); time.sleep(1.5); v.drag(500, 400, 700, 500); time.sleep(.5)
only = sys.argv[2:]
def want(n): return not only or n in only
if want('empty'):
    v = start('1'); choose(v); say(gone(v, 6), 'with no window it switches off at once'); v.end()
if want('saved'):
    v = start('2'); v.open('clock'); v.open('drawing'); v.open('text'); time.sleep(1); choose(v); say(gone(v, 8), 'three windows with nothing unsaved: they close, and it switches off'); v.end()
for how, off in (('Switch off', True), ('Start again', False)):
    if not want(how.split()[0].lower()): continue
    v = start('3' + how[0]); drawn(v); choose(v, off); on = not gone(v, 5); say(on, f'{how}: a drawing that no file has keeps it on')
    if on:
        v.picture().save(OUT + f'leaving-{how[0]}.png')
        time.sleep(22); say(v.on(), f'{how}: it is still on when nobody answers')
        choose(v, off); say(not gone(v, 5), f'{how}: a new day, a new question'); choose(v, off); say(gone(v, 5), f'{how}: said once more, it does it')
    v.end()
if want('typed'):
    v = start('4'); v.open('text'); time.sleep(1); v.type('something'); time.sleep(.5); v.open('terminal'); time.sleep(1); v.type('off\n'); say(not gone(v, 6), 'off in the Terminal asks for a text, too')
    if v.on(): v.picture().save(OUT + 'leaving-t.png')
    v.end()
if want('closing'):
    v = start('5'); drawn(v); a = v.picture(); v.key('alt-f4'); time.sleep(1); b = v.picture(); b.save(OUT + 'leaving-c.png'); v.key('alt-f4'); time.sleep(1); c = v.picture()
    p = (600, 450); say(a.getpixel(p) == b.getpixel(p) == c.getpixel(p), 'the cross of Drawing asks, twice as well'); v.end()
print(bad, 'wrong'); sys.exit(bool(bad))
