#!/usr/bin/env python3
"""Goes through the windows as a person would, and takes pictures. Started by look.sh."""
import http.server, os, re, sys, threading, time
from vm import VM, disk, USER
import model_server as M
import partner_server as P
for port, h in ((8080, M.H), (8082, P.H)): threading.Thread(target=http.server.ThreadingHTTPServer(('0.0.0.0', port), h).serve_forever, daemon=True).start()
image, size = sys.argv[1:3]; only = sys.argv[3:]; W, H = map(int, size.split('x')); O = os.environ['OUT'] + '/'
v = VM(disk(image), USER, vga='none', name='look') if 0 else VM(disk(image), USER + (f' -global VGA.xres={W} -global VGA.yres={H}' if (W, H) != (1280, 800) else ''), name='look')
if not v.until('ready after', 120): sys.exit('it did not start')
time.sleep(3); v.x, v.y = W // 2, H // 2
def piece(kind, title, text, about='what it is'): return f'KIND: {kind}\nTITLE: {title}\nABOUT: {about}\n```\n{text}\n```\n'
def shot(n, wait=1.5): time.sleep(wait); v.picture().save(O + n + '.png'); print(n, flush=True)
def model(*a): M.files[:] = list(a); M.n = 0; M.asked.clear()
def tell(t): v.click(X + 300, Y + 575); time.sleep(.2); v.key('ctrl-a'); v.type(t + '\n')
X, Y = (W - 1000) // 2 - 24, None
def window():
    """where the window of Tailorbird lies: it is dark blue inside, and nothing else is"""
    global X, Y
    p = v.picture().convert('RGB'); s = [(x, y) for y in range(40, H, 2) for x in range(0, W, 4) if p.getpixel((x, y)) == (0x10, 0x28, 0x3f)]
    if s: X, Y = min(x for x, y in s), min(y for x, y in s)
TABS = [428, 556, 683, 805, 929]      # the middle of each page's name, in the order in which they stand
def asked(n):
    'waits for the window of the Safety check: the yellow of its scales, where nothing else is yellow. Then a picture of it'
    end = time.time() + 40
    while time.time() < end:
        p = v.picture().convert('RGB').crop((W // 2 - 350, 60, W // 2 - 250, H - 200))
        if sum(c for c, k in p.getcolors(1 << 20) if k == (0xf2, 0xc2, 0x30)) > 60: break
        time.sleep(.3)
    else: print('NOT ASKED:', n, flush=True)
    shot(n, 2.2)
def tab(i): v.click(X + TABS[i], Y + 30); time.sleep(.6)
def desk(): shot('desk', 0); v.key('meta_l'); shot('menu'); v.key('esc'); time.sleep(.5)
def tailorbird():
    v.open('tailorbird'); time.sleep(3); window(); print('window at', X, Y); shot('start')
    v.click(X + 100, Y + 620); shot('models-menu', .8); v.click(X + 200, Y + 461); time.sleep(.5)      # the list of AI models: the first is none, the second is home
    v.click(X + 260, Y + 620); shot('check-menu', .8); v.key('esc'); shot('model-chosen', .5)
def text():
    model(piece('text', 'Plan', 'Buy rope.\nAsk Ada about the lamp.\nMeet at nine at the headframe.\nBring gloves for everybody.\nCall the baker.', 'A plan for Saturday, in five steps.')); tell('a plan for saturday'); asked('text-asked'); yes(580); shot('text-done', 2)
def yes(h): h = min(h, H - 90); v.click(W // 2 + 290, max(66, (H - h) // 2 + 17) + h - 36); time.sleep(1.2)      # the button at the right of the Safety check
def change():
    model(piece('text', 'Plan', 'Buy rope and two hooks.\nAsk Ada about the lamp.\nMeet at eight at the headframe.\nBring gloves for everybody.\nCall the baker.\nLeave a note on the door, and write on it where we are, when we come back, and whom to call if nobody has seen us by eleven in the evening.', 'Two hooks more, an hour earlier, and a note.')); tell('make it an hour earlier and add hooks'); asked('change-asked')
    yes(690); shot('change-done', 2); tell('undo'); shot('taken-back', 2)
def permission():
    model('USE: read /notes/plan.txt\n', 'The plan is clear. The weakest place: nobody is named for the hooks.\n'); tell('review /notes/plan.txt'); asked('may-read'); yes(350); shot('may-read-done', 3)
def tools():
    model('USE: call harbour store {"region": "Cape Breton", "deep": {"count": 3, "loud": true}, "text": "Buy rope. Ask Ada about the lamp. Meet at nine at the headframe, and bring gloves for everybody who comes along."}\n', 'It is kept with the harbour.\n'); tell('keep my plan with the harbour'); asked('tool-asked'); yes(560); shot('tool-done', 4)
def app():
    good = open(os.path.dirname(os.path.abspath(__file__)) + '/answers/good.txt').read(); model(good); tell('count my glasses of water'); asked('app-asked'); yes(530); shot('app-done', 2)
def pages():
    for i, n in ((1, 'made'), (2, 'models'), (3, 'taylors-settings'), (4, 'log')): tab(i); shot(n, 1)
    tab(0)
def servers():
    'a server with tools: chosen by its kind, typed in, and kept'
    tab(2); shot('form', .5); v.click(X + 640, Y + FORM); time.sleep(.5); v.click(X + 100, Y + FORM + 63); v.type('yard'); v.click(X + 600, Y + FORM + 63); v.type('https://yard.example/mcp'); time.sleep(1); v.click(X + 300, Y + FORM + 124); v.type('sesame'); time.sleep(.5); shot('server-typed', .5); v.click(X + 950, Y + FORM + 168); shot('server-kept', 1); tab(0)
FORM = 340      # where the four kinds stand
def programs():
    v.click(X + 980, Y - 17); time.sleep(.8)
    for n in ('terminal', 'files', 'ai models', 'guide'): v.open(n); shot(n, 2.5); v.key('alt-f4'); time.sleep(.8)
for f in (desk, tailorbird, text, change, permission, tools, app, pages, servers, programs):
    if only and f.__name__ not in only and f.__name__ != 'tailorbird': continue
    f()
s = [l for l in v.log().splitlines() if 'stopped:' in l and not re.search('stopped: 4[34]', l)]; print('parts that stopped:', s); v.end(); sys.exit(bool(s))
