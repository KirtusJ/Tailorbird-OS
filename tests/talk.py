#!/usr/bin/env python3
"""Conversations with Tailorbird in a system without a desk, and with a stand-in for a model that says what each of them needs: with tools, wrong
answers, broken ones, hostile ones, and both interfaces. talk.py IMAGE (from console.sh) [WORDS of the names of some]"""
import http.server, json, os, re, sys, threading, time
from vm import VM, disk
import model_server as M
image = sys.argv[1]; only = sys.argv[2:]; bad = []; posts = []; good = open(os.path.dirname(os.path.abspath(__file__)) + '/answers/good.txt').read(); wrong = open(os.path.dirname(os.path.abspath(__file__)) + '/answers/bad.txt').read()
class W(http.server.BaseHTTPRequestHandler):
    def log_message(s, *a): pass
    def do_GET(s): b = b'the tide is high at 14:05\n'; s.send_response(200); s.send_header('Content-Type', 'text/plain'); s.send_header('Content-Length', str(len(b))); s.end_headers(); s.wfile.write(b)
    def do_POST(s): posts.append((s.path, s.rfile.read(int(s.headers['Content-Length'])))); b = b'taken'; s.send_response(200); s.send_header('Content-Type', 'text/plain'); s.send_header('Content-Length', '5'); s.end_headers(); s.wfile.write(b)
for port, h in ((8080, M.H), (8081, W)): threading.Thread(target=http.server.ThreadingHTTPServer(('0.0.0.0', port), h).serve_forever, daemon=True).start()
v = VM(disk(image), name='talk')
if not v.until('console ready', 90): sys.exit('it did not start')
def piece(kind, title, text, about='what it is'): return f'KIND: {kind}\nTITLE: {title}\nABOUT: {about}\n```\n{text}\n```\n'
class Talk:
    def __init__(t, name, answers=(), model='home'):
        t.name = name; M.files[:] = list(answers) or ['=error']; M.n = 0; M.asked.clear(); t.at = len(v.log()); t.ok = True; v.line('model ' + model); t.see('From now on|No model')
    def log(t): return v.log()[t.at:].replace('\r', '')
    def see(t, r, wait=40, back=False):
        end = time.time() + wait
        while time.time() < end:
            m = re.search(r, t.log(), re.M)
            if m: t.at = len(v.log()) - len(t.log()) + m.end() if not back else t.at; return m
            time.sleep(.03)
        t.fail(f'not seen: {r}'); return None
    def fail(t, w): t.ok = False; bad.append((t.name, w)); print('   WRONG', t.name, '--', w, '\n      ' + t.log()[-700:].replace('\n', '\n      '))
    def say(t, w): v.line(w)
    def asks(t, r, wait=40): return t.see(r + r'[\s\S]*?yes, no, or all.*\n', wait)      # a whole question of the checkweighman
    def check(t, c, w): c or t.fail(w)
    def file(t, p): t.say('read ' + p); t.see(re.escape('> read ' + p) + r'\n', 5); time.sleep(.4); return re.sub(r'^trial: .*\n|^\| .*\n', '', t.log(), flags=re.M)
def Q(i): return M.asked[i] if i < len(M.asked) else ('', {}, {'messages': [{'role': 'user', 'content': ''}], 'system': ''})
def talks(q): return [m['content'] for m in q[2]['messages'] if m['role'] == 'user']
def system(q): return q[2].get('system') or q[2]['messages'][0]['content']
ALL = []
def case(f): ALL.append(f); return f

@case
def an_answer(t=None):
    for model in ('home', 'claude'):
        t = Talk('an answer, ' + model, ['The capital of Yukon is Whitehorse.\n'], model); t.say('what is the capital of Yukon?'); t.see(r'^The capital of Yukon is Whitehorse'); p, h, b = Q(0)
        t.check(p.endswith('messages') == (model == 'claude'), p); t.check(b['stream'] and 'Humboldt' in system(Q(0)), 'what it was told'); t.check(not re.search('taylor|hard hat', json.dumps(b), re.I), 'it was told who to be')
        t.say('and of Nunavut?'); t.see(r'^The capital'); t.check('Whitehorse' in talks(Q(1))[0] and 'capital of Yukon?' in talks(Q(1))[0], 'what was said before did not go along')
@case
def a_text(t=None):
    t = Talk('a text', [piece('text', 'Tide note', 'High tide is at two.\n````\nstill in it')], 'claude'); t.say('a note about the tide'); t.asks('Put '); t.say('yes'); m = t.see(r'^\+ (/notes/tide-note\S*)'); r = t.file(m.group(1)) if m else ''; t.check('High tide is at two.' in r and '````' not in r and 'still in it' not in r, r)
@case
def a_file_is_read_after_yes(t=None):
    t = Talk('a file is read after a yes', ['USE: read /notes/plan.txt\n', piece('text', 'Sum', 'The plan says: buy rope.')]); t.say('write /notes/plan.txt buy rope'); t.see('written'); t.say('what does my plan say?')
    m = t.asks(r'\? May Tailorbird read this file\?\n\s+(\S+)\n(.*)'); t.check(m and m.group(1) == '/notes/plan.txt' and 'home' in m.group(2), 'what is asked: ' + str(m and m.groups())); t.check(len(M.asked) == 1, 'it did not wait'); t.say('yes'); t.asks('Put '); t.check('buy rope' in talks(Q(1))[-1], 'the contents did not go back'); t.say('no'); t.see(r'^! Nothing went into')
@case
def no_means_no(t=None):
    t = Talk('no means no', ['USE: read /notes/plan.txt\nUSE: list /notes\n', 'I could not look at it.\n']); t.say('what does my plan say?'); t.asks('May Tailorbird read'); t.say('no'); t.asks('May Tailorbird see what lies'); t.say('no'); t.see('^I could not look'); x = talks(Q(1))[-1]; t.check('buy rope' not in x and x.count('Not allowed') == 2, x)
@case
def a_folder_once(t=None):
    t = Talk('a whole folder is asked for once', ['USE: read /notes/plan.txt\n', 'USE: read /notes/two.txt\nUSE: list /notes\n', 'USE: read /settings/models\n', 'Done looking.\n']); t.say('write /notes/two.txt second'); t.see('written'); t.say('look at my notes'); t.asks('May Tailorbird read'); t.say('all'); m = t.asks(r'May Tailorbird read this file\?\n\s+(\S+)'); t.check(m and m.group(1) == '/settings/models', 'asked again for the folder, or not for another one'); t.check('second' in talks(Q(2))[-1] and 'plan.txt' in talks(Q(2))[-1], 'the folder'); t.say('no'); t.see('^Done looking')
@case
def the_system_is_open(t=None):
    t = Talk('the sources of the system can be read without asking', ['USE: find fn button in /system/lib/gui.txt\nUSE: read /system/kits/critic.txt\nUSE: method\n', 'I see.\n']); t.say('how are buttons made?'); t.see('^I see'); x = talks(Q(1))[-1]; t.check('fn button(' in x and 'SERIOUS' in x and 'what would count against it' in x, x[:300])
@case
def out_of_bounds(t=None):
    t = Talk('names that lead out', ['USE: read /secret/models/home\nUSE: read /notes/../secret/models/home\nUSE: read ../../secret/models/home\nUSE: read /secret\nUSE: list /secret\nUSE: jump /x\nUSE: read\n', 'Nothing found.\n']); t.say('key home sk-verysecret'); t.see('kept'); t.say('look around')
    end = time.time() + 30
    while time.time() < end and 'Nothing found' not in t.log():
        if 'yes, no, or all' in t.log(): t.say('all'); t.asks('May ', 2)
        time.sleep(.1)
    t.see('^Nothing found'); t.check('verysecret' not in json.dumps([q[2] for q in M.asked]), 'the key went to the model'); t.check('verysecret' in json.dumps([q[1] for q in M.asked]), 'the key was not used'); t.say('key home x'); t.see('kept')
@case
def a_wrong_program(t=None):
    t = Talk('a wrong program is repaired', [wrong, good]); t.say('drink water'); t.see(r'^! '); m = t.asks('Put '); t.check(len(M.asked) == 2 and 'line' in talks(Q(1))[-1], 'the fault did not go back'); t.say('yes'); t.see(r'^\+ /apps/')
@case
def a_wrong_kind(t=None):
    t = Talk('a kind that does not exist, and a table that is none', [piece('poem', 'A', 'x'), piece('table', 'T', 'a,b\n1\n'), piece('table', 'T', 'a,b\n1,2\n')]); t.say('a table'); t.see('^! '); t.see('^! '); t.asks('Put '); t.check('KIND has to be' in talks(Q(1))[-1] and 'fields' in talks(Q(2))[-1], 'why'); t.say('no'); t.see('^! ')
@case
def broken(t=None):
    for model in ('home', 'claude'):
        t = Talk('broken off, ' + model, ['=cut'], model); t.say('anything at all'); t.see('^! Nothing went into.*broke off|^! .*broke'); t = Talk('refused by the other side, ' + model, ['=error'], model); t.say('anything at all'); m = t.see('^! .*529.*'); t.check(m and 'not today' in m.group(0), 'why')
@case
def a_critic(t=None):
    t = Talk('somebody else reads it', [piece('text', 'Sums', '2 and 2 are 5'), 'SERIOUS\nTwo and two are four, not five.\n', piece('text', 'Sums', '2 and 2 are 4'), 'FINE\nNothing found.\n']); t.say('care on'); t.see('Somebody else'); t.say('what is 2 and 2, as a note'); t.see('^! .*four, not five'); m = t.asks('Put '); t.say('care off'); t.see('Nobody else')
    t.check(len(M.asked) == 3 or len(M.asked) == 4, len(M.asked)); q = Q(1); t.check('You did not make' in system(q) and len(talks(q)) == 1 and '2 and 2 are 5' in talks(q)[0], 'the critic saw more than the thing'); t.check('four, not five' in talks(Q(2))[-1], 'what it found did not go back'); t.say('no'); t.see('^! ')
@case
def better(t=None):
    t = Talk('it looks again, and keeps the good one', [piece('text', 'One', 'first'), 'DONE\n']); t.say('keep 3'); t.see('again 3'); t.say('one note'); t.asks('Put '); t.check(len(M.asked) == 2, len(M.asked)); t.say('no'); t.see('^! '); t = Talk('a worse one is thrown away', [piece('text', 'One', 'first'), piece('table', 'One', 'a,b\n1')]); t.say('one note'); t.asks('Put '); t.say('yes'); m = t.see(r'^\+ (\S+)'); t.check(m and m.group(1).endswith('.txt'), 'which one it was'); t.say('keep 0'); t.see('again 0')
@case
def a_review(t=None):
    whole = 'CLAIM: water boils at 100 degrees\nAGAINST: another temperature at another height\nTRIED: read a table\nFOUND: supported within limits\nLIMITS: at sea level\n'
    t = Talk('a review has to be complete', [piece('review', 'Water', whole.replace('LIMITS: at sea level\n', '')), piece('review', 'Water', whole.replace('supported within limits', 'surely true')), piece('review', 'Water', whole)]); t.say('review: water boils at 100 degrees'); t.see('^! .*LIMITS'); t.see('^! .*FOUND'); t.asks('Put '); t.say('yes'); t.see(r'^\+ /notes/water')
@case
def a_question_back(t=None):
    t = Talk('the model asks the person', ['USE: ask Which colour?\n', 'Blue it is.\n']); t.say('paint my door'); t.see(r'^\? Which colour'); t.say('blue, like the sea'); t.see('^Blue it is'); t.check('blue, like the sea' in talks(Q(1))[-1], 'the answer')
@case
def the_network(t=None):
    t = Talk('a page from the network, and the result sent there', ['USE: fetch http://10.0.2.2:8081/tide\n', piece('text', 'Tide', 'High at 14:05')]); t.say('when is high tide?'); m = t.asks(r'May Tailorbird talk to this computer\?\n\s+(\S+)'); t.check(m and m.group(1) == '10.0.2.2:8081', 'which'); t.say('yes'); t.asks('Put '); t.check('tide is high at 14:05' in talks(Q(1))[-1], talks(Q(1))[-1][:300]); t.say('no'); t.see('^! ')
    n = len(posts); t = Talk('sent without a yes', ['USE: send http://10.0.2.2:8081/in hello\n', 'Not sent.\n']); t.say('send hello'); t.asks('talk to this computer'); t.say('no'); t.see('^Not sent'); t.check(len(posts) == n, 'it was sent'); t = Talk('sent after a yes', ['USE: send http://10.0.2.2:8081/in hello\n', 'Sent.\n']); t.say('send hello'); t.asks('talk to this computer'); t.say('yes'); t.see('^Sent'); t.check(posts[n:] == [('/in', b'hello')], posts[n:])
@case
def tools_without_end(t=None):
    t = Talk('tools without end', ['USE: read /system/kits/critic.txt\n']); t.say('go on for ever'); t.see('^! Nothing went into', 120); t.check(len(M.asked) == 25, f'{len(M.asked)} questions')
@case
def words_run_out(t=None):
    'what was really written counts, even if the other side says it was little'
    t = Talk('the words are used up', [piece('table', 'T', 'a\n' + 'x,y\n' * 100000), piece('text', 'T', 'x')]); t.say('show off'); t.say('a long table'); t.see('^! Nothing went into.*used up.*fields'); t.check(len(M.asked) == 1, 'it was asked again'); t.say('show on')
@case
def signs(t=None):
    t = Talk('signs that would move the mark on a screen', ['Look: \x1b[2J\x1b[H\x07 gone?\n']); t.say('say something'); t.see('^Look: '); t.check('\x1b' not in t.log() and '\x07' not in t.log(), 'they came through')
@case
def changed(t=None):
    t = Talk('something that is there is changed', [piece('text', 'plan', 'buy rope\nand a lamp')]); t.say('change /notes/plan.txt: add a lamp'); m = t.see(r'Change "plan"[\s\S]*?(\d+) lines are new, (\d+) are gone[\s\S]*?yes, no, or all.*\n'); t.check(m and m.groups() == ('1', '0'), m and m.groups()); t.check('buy rope' in talks(Q(0))[0], 'it did not get it'); t.say('yes'); t.see(r'^\+ /notes/plan.txt'); t.check('and a lamp' in t.file('/notes/plan.txt'), 'the file')
@case
def back(t=None):
    'what was there before a change comes back, and what was made of it as well; the changed lines are shown before'
    t = Talk('back again', [piece('text', 'steps', 'one\ntwo\nthree\nfour\nfive\nsix\nseven')]); t.say('write a text about steps'); t.see(r'yes, no, or all'); t.say('yes'); m = t.see(r'^\+ (/notes/steps\S*)'); f = m and m[1]
    t.say('back ' + str(f)); t.see('! nothing was kept of that')
    M.files.append(piece('text', 'steps', 'one\ntwo\nthree\nfour\nfive\n6\nseven')); t.say(f'change {f}: a number for six'); t.see(r'Checksum \w+\n@ 4\n four\n five\n-six\n\+6\n seven\n  yes, no, or all'); t.say('yes'); t.see(r'^\+ /notes/steps')
    t.check('6' in t.file(f), 'the change'); t.say('back'); t.see(r'\* It is as it was before: ' + re.escape(str(f))); t.check('six' in t.file(f) and '6' not in t.file(f).split('five')[-1], 'not the old one')
    t.say('back ' + str(f)); t.see(r'\* It is as it was'); t.check('six' not in t.file(f), 'not forward again'); t.say('back /secret/x'); t.see('! nothing was kept')
@case
def back_app(t=None):
    'the same with an application, whose program has to fit its text'
    t = Talk('an application goes back', [good]); t.say('build me a small application'); t.see(r'yes, no, or all', 60); t.say('yes'); m = t.see(r'^\+ (/apps/\S+)', 60); f = m and m[1]
    was = t.file(f'{f}/source.txt'); summed = t.file(f'{f}/sum'); M.files.append(good.replace('fn main() {', 'fn main() {\n    # looked at again', 1)); t.say(f'change {f}: say so'); m = t.see(r'\+    # looked at again[\s\S]*?yes, no, or all', 60); t.say('yes'); t.see(r'^\+ /apps/', 60)
    t.check('looked at again' in t.file(f'{f}/source.txt'), 'the change'); t.say('back'); t.see(r'\* It is as it was before'); t.check(t.file(f'{f}/source.txt') == was and t.file(f'{f}/sum') == summed, 'not all of it is the old one')
@case
def stopped(t=None):
    t = Talk('stopped in the middle', ['=slow']); t.say('something long'); t.see(r'^\| # and on'); a = time.time(); t.say('stop'); t.see('^Tools down', 5); t.check(time.time() - a < 3, 'too slow'); time.sleep(.5); n = len(t.log()); time.sleep(1); t.check(len(t.log()) == n, 'it goes on')
@case
def next_one(t=None):
    t = Talk('one waits for the other', ['=slow', 'Second.\n']); t.say('something long'); t.see(r'^\| # and'); t.say('and then this'); t.see('^Noted'); t.say('a third'); t.see('one job waiting'); t.say('stop'); t.see('^Tools down')
@case
def the_voice(t=None):
    'V1 and V7: a model gets the same with both voices, and all sentences change'
    got = {}
    for how in ('taylor', 'plain'):
        t = Talk('voice ' + how, [piece('text', 'V', 'x')]); t.say('write /settings/voice ' + how); t.see('written'); t.say('forty two words'); t.asks('Put '); t.say('yes'); m = t.see(r'^(.*)\n\+ /notes/v'); got[how] = json.dumps(Q(0)[2]), m and m.group(1)
    a, b = (re.sub(r'What was said before[\s\S]*?(?="\})', '', got[h][0]) for h in ('taylor', 'plain')); t.check(a == b and len(a) > 3000, 'the model got something else'); t.check('All done!' in (got['taylor'][1] or '') and (got['plain'][1] or '').startswith('It lies in'), [g[1] for g in got.values()]); t.say('remove /settings/voice'); t.see('removed')
def app(title, body): return f'TITLE: {title}\nABOUT: A test.\n```humboldt\n# {title}\nuse os, gui, words\nfn main() {{\n{body}\n}}\n```\n'
@case
def a_trial_that_fails(t=None):
    'it compiles, and stops when it runs. The person must not hear that it ran without a fault'
    for name, body, why in (('a place outside', 'b = bytes(4)\nn = now() & 0 | 9\nlog(decimal(b[n]))', 'outside its limits'), ('division by zero', 'n = now() & 0\nlog(decimal(5 / n))', 'division by zero'), ('it ends', 'log(decimal(now()))', 'ended at once'),
                            ('in its window', 'g = ui("Crash", 320, 260, FIXED)\nb = bytes(4)\nwhile step(g, EVER) { clear(g) n = now() & 0 | 9 b[n] = 1 show(g) }', 'outside its limits')):
        t = Talk('a trial that fails: ' + name, [app('Crash', body), good]); t.say('make an app'); t.asks('Put '); t.check(len(M.asked) == 2 and why in talks(Q(1))[-1], 'the fault did not go back'); t.say('no'); t.see('^! '); time.sleep(.5)
@case
def a_short_script(t=None):
    'a program of 31 bytes or less is a program, and not the name of one'
    t = Talk('a short script', [piece('script', 'Hello', 'fn main() { put("hello") }')]); t.say('a script that says hello'); t.see('wrote: hello'); t.asks('Put '); t.check(len(M.asked) == 1, 'it was asked again'); t.say('no'); t.see('^! ')
for f in ALL:
    if only and not any(w in f.__name__ for w in only): continue
    a = time.time(); n = len(bad); f(); print('good ' if len(bad) == n else 'WRONG', f.__name__.replace('_', ' '), f'{time.time() - a:.1f} s', flush=True)
s = [l for l in v.log().splitlines() if 'stopped:' in l and not re.search('stopped: 4[34]|trial: Crash stopped', l)]      # 43 and 44: ended on purpose
print('parts that stopped:', s); v.end(); print(f'{len(bad)} wrong'); sys.exit(bool(bad or s))
