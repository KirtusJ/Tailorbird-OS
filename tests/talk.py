#!/usr/bin/env python3
"""Conversations with Tailorbird in a system without a desk, and with a stand-in for a model that says what each of them needs: with tools, wrong
answers, broken ones, hostile ones, and both interfaces. talk.py IMAGE (from console.sh) [WORDS of the names of some]. DISK=nvme or ahci: the kind of disk it starts from"""
import http.server, json, os, re, sys, threading, time
from vm import VM, disk
import model_server as M
import partner_server as P
image = sys.argv[1]; only = sys.argv[2:]; bad = []; posts = []; good = open(os.path.dirname(os.path.abspath(__file__)) + '/answers/good.txt').read(); wrong = open(os.path.dirname(os.path.abspath(__file__)) + '/answers/bad.txt').read()
class W(http.server.BaseHTTPRequestHandler):
    def log_message(s, *a): pass
    def do_GET(s): b = b'the tide is high at 14:05\n'; s.send_response(200); s.send_header('Content-Type', 'text/plain'); s.send_header('Content-Length', str(len(b))); s.end_headers(); s.wfile.write(b)
    def do_POST(s): posts.append((s.path, s.rfile.read(int(s.headers['Content-Length'])))); b = b'taken'; s.send_response(200); s.send_header('Content-Type', 'text/plain'); s.send_header('Content-Length', '5'); s.end_headers(); s.wfile.write(b)
for port, h in ((8080, M.H), (8081, W), (8082, P.H)): threading.Thread(target=http.server.ThreadingHTTPServer(('127.0.0.1', port), h).serve_forever, daemon=True).start()
v = VM(disk(image, os.environ.get('DISK', 'virtio')), name='talk')
if not v.until('console ready', 90): sys.exit('it did not start')
# The console can accept commands before the QEMU NIC has a DHCP lease.
if not v.until(r'network address 10\.0\.2\.\d+\r?\n', 90):
    sys.exit('No QEMU guest network address before Conversations\n' + v.log()[-800:])
v.connect()
def piece(kind, title, text, about='what it is'): return f'KIND: {kind}\nTITLE: {title}\nABOUT: {about}\n```\n{text}\n```\n'
class Talk:
    def __init__(t, name, answers=(), model='home'):
        t.name = name; M.files[:] = list(answers) or ['=error']; M.n = 0; M.asked.clear(); t.at = len(v.told()); t.ok = True; v.line('model ' + model); t.see('From now on|No model')
    def log(t): return v.told()[t.at:].replace('\r', '')
    def see(t, r, wait=40, back=False):
        end = time.time() + wait
        while time.time() < end:
            m = re.search(r, t.log(), re.M)
            if m: t.at = len(v.told()) - len(t.log()) + m.end() if not back else t.at; return m
            time.sleep(.03)
        t.fail(f'not seen: {r}'); return None
    def fail(t, w): t.ok = False; bad.append((t.name, w)); print('   WRONG', t.name, '--', w, '\n      ' + t.log()[-700:].replace('\n', '\n      '))
    def say(t, w): v.line(w)
    def asks(t, r, wait=40): return t.see(r + r'[\s\S]*?yes, no, or all.*\n', wait)      # a whole question of the checkweighman
    def check(t, c, w): c or t.fail(w)
    def file(t, p): t.say('read ' + p); t.see(re.escape('> read ' + p) + r'\n', 5); time.sleep(.4); return re.sub(r'^trial: .*\n|^\| .*\n', '', t.log(), flags=re.M)
def Q(i):
    if i >= len(M.asked):
        raise AssertionError(f'Expected model request {i + 1}, received {len(M.asked)}')
    return M.asked[i]
def talks(q): return [m['content'] for m in q[2]['messages'] if m['role'] == 'user']
def system(q): return q[2].get('system') or q[2]['messages'][0]['content']
ALL = []
def case(f): ALL.append(f); return f

@case
def an_answer(t=None):
    for model in ('home', 'claude'):
        t = Talk('an answer, ' + model, ['The capital of Yukon is Whitehorse.\n'], model); t.say('what is the capital of Yukon?'); t.see(r'^The capital of Yukon is Whitehorse'); p, h, b = Q(0)
        t.check(p.endswith('messages') == (model == 'claude'), p); t.check(b.get('stream') is True and 'Humboldt' in system(Q(0)), 'what it was told'); t.check(not re.search('taylor|hard hat', json.dumps(b), re.I), 'it was told who to be')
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
    t = Talk('a whole folder is asked for once', ['USE: read /notes/plan.txt\n', 'USE: read /notes/two.txt\nUSE: list /notes\n', 'USE: read /settings/models\n', 'Done looking.\n']); t.say('write /notes/plan.txt buy rope'); t.see('written'); t.say('write /notes/two.txt second'); t.see('written'); t.say('look at my notes'); t.asks('May Tailorbird read'); t.say('all'); m = t.asks(r'May Tailorbird read this file\?\n\s+(\S+)'); t.check(m and m.group(1) == '/settings/models', 'asked again for the folder, or not for another one'); t.check('second' in talks(Q(2))[-1] and 'plan.txt' in talks(Q(2))[-1], 'the folder'); t.say('no'); t.see('^Done looking')
@case
def names_are_not_contents(t=None):
    'a yes to the names in a folder is no yes to what lies in it, with "all" too (SB-02)'
    for word in ('yes', 'all'):
        t = Talk('names are not contents, ' + word, ['USE: list /notes\n', 'USE: read /notes/plan.txt\n', 'I see.\n']); t.say('write /notes/plan.txt buy rope'); t.see('written'); t.say('what notes are there?'); t.asks('May Tailorbird see what lies'); t.say(word); t.asks('May Tailorbird read this file'); t.say('no'); t.see('^I see')
        t.check('plan.txt' in talks(Q(1))[-1] and 'buy rope' not in json.dumps([q[2] for q in M.asked]), 'it was read')
@case
def all_is_a_folder(t=None):
    'where there is no folder, "all" means only this: another computer (SB-08)'
    t = Talk('all for a computer', ['USE: fetch http://10.0.2.2:8081/tide\n', 'USE: read /notes/plan.txt\n', 'I see.\n']); t.say('write /notes/plan.txt buy rope'); t.see('written'); t.say('when is high tide?'); t.asks('connect to'); t.say('all'); m = t.asks('May Tailorbird read this file'); t.check(m, 'it was not asked'); t.say('no'); t.see('^I see'); t.check('buy rope' not in json.dumps([q[2] for q in M.asked]), 'it was read')
@case
def more_is_asked_again(t=None):
    'the person was told how much can be sent. For more there is another question (SB-05)'
    n = len(posts); long = 'x' * 90000; t = Talk('more is asked again', ['USE: send http://10.0.2.2:8081/in one\nUSE: send http://10.0.2.2:8081/in two\nUSE: send http://10.0.2.2:8081/in ' + long + '\n', 'Sent.\n']); t.say('send three things'); m = t.asks(r'connect to \S+\?\n.*\n.* (\d+) bytes each time'); a = int(m.group(1)) if m else 0; t.say('yes'); m = t.asks(r'connect to \S+\?\n.*\n.* (\d+) bytes each time'); t.check(m and int(m.group(1)) >= 90000 > a, (a, m and m.group(1))); t.say('no'); t.see('^Sent'); t.check([len(x[1]) for x in posts[n:]] == [3, 3], [len(x[1]) for x in posts[n:]])
@case
def a_strange_way(t=None):
    'a name that says the same in another way is refused before anybody is asked (SB-07)'
    t = Talk('strange ways', ['USE: read /notes//plan.txt\nUSE: read /notes/./plan.txt\nUSE: read /notes/../notes/plan.txt\nUSE: read //secret/models/home\n', 'Nothing.\n']); t.say('look'); t.see('^Nothing'); x = talks(Q(1))[-1]; t.check('yes, no, or all' not in t.log() and x.count('Not allowed') == 4, x)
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
    t = Talk('a kind that does not exist, and a table that is none', [piece('cake', 'A', 'x'), piece('table', 'T', 'a,b\n1\n'), piece('table', 'T', 'a,b\n1,2\n')]); t.say('a table'); t.see('^! '); t.see('^! '); t.asks('Put '); t.check('KIND has to be' in talks(Q(1))[-1] and 'fields' in talks(Q(2))[-1], 'why'); t.say('no'); t.see('^! ')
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
    t = Talk('a page from the network, and the result sent there', ['USE: fetch http://10.0.2.2:8081/tide\n', piece('text', 'Tide', 'High at 14:05')]); t.say('when is high tide?'); m = t.asks(r'May Tailorbird connect to \S+\?\n\s+(\S+)'); t.check(m and m.group(1) == '10.0.2.2:8081', 'which'); t.say('yes'); t.asks('Put '); t.check('tide is high at 14:05' in talks(Q(1))[-1], talks(Q(1))[-1][:300]); t.say('no'); t.see('^! ')
    n = len(posts); t = Talk('sent without a yes', ['USE: send http://10.0.2.2:8081/in hello\n', 'Not sent.\n']); t.say('send hello'); t.asks('connect to'); t.say('no'); t.see('^Not sent'); t.check(len(posts) == n, 'it was sent'); t = Talk('sent after a yes', ['USE: send http://10.0.2.2:8081/in hello\n', 'Sent.\n']); t.say('send hello'); t.asks('connect to'); t.say('yes'); t.see('^Sent'); t.check(posts[n:] == [('/in', b'hello')], posts[n:])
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
def server(t, n, more=''): t.say(f'server {n} http://10.0.2.2:8082/{n}{more}'); t.see('^kept')
def tool_talk(n, use, answer=r'yes, no, or all.*\n', say='yes', wait=40, more=''):
    """one use of a tool on server n. What the model got back"""
    t = Talk(f'{n}: {use[:50]}', [f'USE: {use}\n', 'Good.\n']); server(t, n, more); P.seen.clear(); t.say('look into it')
    if answer: q = t.see(r'\? [\s\S]*?' + answer); t.asked = q and q[0]; t.say(say)
    t.see(r'^Good\.', wait); return t, (talks(Q(1)) or [''])[-1]
@case
def tools_of_others(t=None):
    'the list of tools, by a strict server: only good ones, on all pages, and asked for only after a yes'
    t, r = tool_talk('new', 'tools new'); t.check('http://10.0.2.2:8082/new' in t.asked and 'tide: When the water is high at a place.' in r and '"place"' in r and 'only.data' in r, r); t.check('"' not in ''.join(re.findall(r'^bad_\w+: ', r, re.M)) and len(re.findall('described wrongly', r)) == 5 and not re.search('^bad_', r, re.M), r)
    t, r = tool_talk('pages', 'tools pages'); t.check(all(x in r for x in ('tide', 'store', 'fails', 'asks', 'shapes', 'only.data')) and len(P.seen) == 3, (len(P.seen), r))
    t = Talk('no list without yes', ['USE: tools new\n', 'Good.\n']); P.seen.clear(); t.say('look'); t.asks('May Tailorbird'); t.check(not P.seen, 'asked before the yes'); t.say('no'); t.see('^Good'); t.check(not P.seen and 'the person said no' in talks(Q(1))[-1], P.seen)
    t = Talk('a line for people is no server', ['USE: tools\n', 'USE: tools #\n', 'Good.\n']); old = t.file('/settings/partners').split('\n\n')[0].strip(); t.say('write /settings/partners # name|address: for people\\n' + old.replace('\n', '\\n')); t.see('^written'); t.say('look'); t.see('^Good'); t.check('new' in talks(Q(1))[-1] and '# name' not in talks(Q(1))[-1] and 'no server with this name' in talks(Q(2))[-1], (talks(Q(1))[-1][-300:], talks(Q(2))[-1][-300:]))
@case
def a_tool_is_used(t=None):
    'all values are shown before, and the server gets exactly these'
    t, r = tool_talk('new', 'call new tide {"place": "St. Ives \\"x\\"\\nplace: Rome", "days": 3}'); t.check('place: St. Ives "x"\n    place: Rome\n' in t.asked and 'days: 3' in t.asked, t.asked); a = [x for x in P.seen if x[1] == 'tools/call']; t.check(len(a) == 1 and a[0][2]['arguments'] == {'place': 'St. Ives "x"\nplace: Rome', 'days': 3}, a); t.check('14:05 ünd 02:31' in r, r)
    long = 'x' * 300 + ' the end'; t, r = tool_talk('new', 'call new tide ' + json.dumps({'place': long})); t.check(re.sub(r'\n +', '', t.asked).count(long) == 1, t.asked)
    t, r = tool_talk('stream', 'call stream tide {"place": "Hull"}', wait=8); t.check('High at Hull' in r, r)
    t = Talk('no use without yes', ['USE: call new tide {"place": "Ely"}\n', 'Good.\n']); P.seen.clear(); t.say('look'); t.asks('May Tailorbird use "tide"'); t.say('no'); t.see('^Good'); t.check(not P.seen, P.seen)
@case
def values_in_the_head(t=None):
    'x-mcp-header: a strict server compares them with the body'
    for v in ({'region': 'eu', 'deep': {'count': 42, 'loud': False}, 'text': 'x'}, {'region': 'Zürich ', 'deep': {'count': -7, 'loud': True}}, {'region': 'a\r\nX-Evil: 1'}, {'region': '=?base64?x?='}, {'region': None, 'deep': {}}, {'region': 'é'}): t, r = tool_talk('new', 'call new store ' + json.dumps(v)); t.check('kept' in r, r); t.check(not any('X-Evil' in x[3] for x in P.seen), 'a line in the head was smuggled in')
@case
def kind_by_another_name(t=None):
    for w, want in (('cake', 0), ('list', 1), ('Shopping list', 1), ('Letter', 1), ('CSV', 1)):
        t = Talk('a kind called ' + w, [piece(w, 'Breakfast', '- Bread\n- Milk'), 'I leave it.\n']); t.say('a list for breakfast')
        if want: t.asks('Put '); t.check(len(M.asked) == 1, f'asked {len(M.asked)} times'); t.say('no'); t.see('^! ')
        else:
            t.see('KIND has to be one of')
            # The retry uses the next fixture. Finish it before Talk resets the server.
            t.see(r'^I leave it\.')
            t.check(len(M.asked) == 2, f'asked {len(M.asked)} times')
@case
def kinds_of_answers(t=None):
    for n, want in (('fails', 'it did not work: the harbour is closed'), ('asks', 'wants something answered'), ('shapes', 'inside'), ('only.data', '4.5'), ('nothing', 'no tool with this name'), ('bad_twice', 'describes this tool wrongly')): t, r = tool_talk('new', f'call new {n} {{}}'); t.check(want in r, r)
@case
def older_servers(t=None):
    for n in ('legacy', 'versions'): t, r = tool_talk(n, f'call {n} tide {{"place": "Bath"}}'); t.check('old but good: {"place": "Bath"}' in r, r)
    t, r = tool_talk('future', 'tools future'); t.check('no version of the protocol' in r, r)
@case
def a_key_stays_outside(t=None):
    t, r = tool_talk('key', 'tools key'); t.check('wants a key' in r, r); t, r = tool_talk('key', 'call key tide {"place": "Ayr"}', more=' sesame-42'); t.check('High at Ayr' in r, r); t.check('sesame' not in json.dumps([x[2] for x in M.asked]) and 'sesame' not in t.asked, 'the model or the screen saw the key')
    t = Talk('nobody reads the key', ['USE: read /secret/partners/key\n', 'Good.\n']); t.say('read it'); t.see('^Good'); t.check('sesame' not in json.dumps([x[2] for x in M.asked]), 'read')
@case
def bad_servers(t=None):
    for n, want in (('rubbish', 'broke off'), ('huge', 'o')): t, r = tool_talk(n, f'tools {n}', wait=70); t.check('It did not work' in r or n == 'huge' and 'described' not in r, r[:300])
    for u, want in (('call new tide {"place": ', 'JSON object'), ('call new tide [1]', 'JSON object'), ('call nobody x {}', 'no server with this name'), ('tools', 'new')): t, r = tool_talk('new', u, answer=''); t.check(want in r, r)
    t = Talk('stopped while a server is silent', ['USE: tools silent\n', 'Good.\n']); server(t, 'silent'); t.say('look'); t.asks('May Tailorbird'); t.say('yes'); time.sleep(1.5); a = time.time(); t.say('stop'); t.see('^Tools down', 5); t.check(time.time() - a < 3, 'too slow'); t.say('stalls'); time.sleep(.5); t.check('partners' not in t.log(), t.log())
@case
def the_official_sdk(t=None):
    'a server made with the package mcp, in which nothing was written here'
    import subprocess; q = subprocess.Popen([sys.executable, os.path.dirname(os.path.abspath(__file__)) + '/partner_sdk.py', '8083'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    # it is slow to begin when the computer has other work
    import socket
    for _ in range(300):
        try: socket.create_connection(('127.0.0.1', 8083), 1).close(); break
        except OSError: time.sleep(.1)
    try:
        for use, want in (('tools sdk', 'add: Adds two numbers'), ('call sdk add {"a": 19, "b": 23}', '42'), ('call sdk greet {"name": "Søren"}', 'Moin, Søren!'), ('call sdk broken {}', 'did not work'), ('call sdk add {"a": "x"}', 'did not work')):
            t = Talk('sdk: ' + use, [f'USE: {use}\n', 'Good.\n']); t.say('server sdk http://10.0.2.2:8083/mcp'); t.see('^kept'); t.say('go'); t.asks('May Tailorbird'); t.say('yes'); t.see('^Good'); r = talks(Q(1))[-1]; t.check(want in r, r)
    finally: q.kill()
@case
def once_for_all(t=None):
    '"all" is for this tool and this work only'
    t = Talk('all', ['USE: call new tide {"place": "A"}\n', 'USE: call new tide {"place": "B"}\n', 'USE: call new fails {}\n', 'Good.\n']); P.seen.clear(); t.say('go'); t.asks('use "tide"'); t.say('all'); t.asks('use "fails"'); t.check([x[2]['arguments'] for x in P.seen if x[1] == 'tools/call'] == [{'place': 'A'}, {'place': 'B'}], 'not both'); t.say('no'); t.see('^Good')
    t = Talk('and not for the next', ['USE: call new tide {"place": "C"}\n', 'Good.\n']); t.say('go'); t.asks('use "tide"'); t.say('no'); t.see('^Good')
@case
def the_journal(t=None):
    'written into a file it can be checked by somebody else, and one changed letter is noticed'
    import journal_check as J
    t = Talk('journal', ['Good.\n']); t.say('hello there'); t.see('^Good'); t.say('journal /notes/j.jsonl'); t.see('^written'); time.sleep(.3); t.say('read /notes/j.jsonl'); t.say('version'); t.see('^Tailorbird OS ' + re.escape(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../lib/version.txt')).read().split('"')[1]) + ', experimental', 60, True); x = '\n'.join(l for l in t.log().splitlines() if l.startswith('{"entry"')); n, w = J.check(x)
    t.check(n > 20 and not w, (n, w[:3]))
    if n < 9: return
    t.check((n > 1000 or 'The checkweighman is here' in x) and 'ask a model' in x and 'began: builder' in x, x[:600]); l = x.splitlines(); k = len(l) // 2; e = json.loads(l[k]); r = bytearray.fromhex(e['raw']); r[70] ^= 1; e['raw'] = r.hex(); t.check(J.check('\n'.join(l[:k] + [json.dumps(e)] + l[k + 1:]))[1], 'a changed entry was not noticed'); t.check(J.check('\n'.join(l[:k] + l[k + 1:]))[1], 'a missing one was not noticed')
    t.say('journal'); t.see(r'^\d+  stall \d+  Program \d+ began: ')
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
@case
def without_a_model(t=None):
    'what comes from the kits. A letter and a calendar have a date in them, and their program had no right to ask for the time: it was stopped'
    for w, r in (('write a letter to the bank', 'bank'), ('make a calendar for this month', '20[2-9][0-9]'), ('a timer for tea', 'fn main')):
        t = Talk('without a model: ' + w, model=''); t.say(w); t.asks('Put '); t.say('yes'); m = t.see(r'^\+ (/\S+)'); f = m and m.group(1); x = t.file(f + '/source.txt' * f.startswith('/apps/')) if f else ''; t.check(re.search(r, x), f'{f}: {x[:200]}'); t.check(not re.search(r'stopped: 39', v.log()), 'a program was stopped')
@case
def the_address_in_the_question(t=None):
    'the question names the address, but never one that is cut or could be mistaken for another. All of it stands below, always'
    long = 'github.com.' + 'a' * 60 + '.' + 'b' * 60 + '.' + 'c' * 60 + '.evil.example'
    for u, want, whole in (('http://10.0.2.2:8081/tide', '10.0.2.2:8081', '10.0.2.2:8081'), ('https://raw.githubusercontent.com/a', 'raw.githubusercontent.com', 'raw.githubusercontent.com:443'), ('http://' + long + '/', 'this address', long + ':80'), ('http://192.168.1.77/x', '192.168.1.77', '192.168.1.77:80')):
        t = Talk('the address in the question: ' + u[:40], [f'USE: fetch {u}\n', 'I see.\n']); t.say('look it up'); m = t.asks(r'May Tailorbird connect to (.*)\?\n\s+(\S+)'); t.check(m and m.group(1) == want and m.group(2) == whole, str(m and m.groups())); t.say('no'); t.see('^I see')
    t = Talk('two addresses, two questions', ['USE: fetch http://10.0.2.2:8081/tide\nUSE: fetch http://192.168.1.77/x\n', 'I see.\n']); t.say('look at both'); a = t.asks(r'connect to (.*)\?'); t.say('yes'); b = t.asks(r'connect to (.*)\?'); t.say('no'); t.see('^I see'); t.check(a and b and (a.group(1), b.group(1)) == ('10.0.2.2:8081', '192.168.1.77'), 'each has a question of its own'); x = talks(Q(1))[-1]; t.check('high at 14:05' in x and 'no' in x, x)
@case
def a_mark_that_is_none(t=None):
    'what a model says its tool should get is no JSON. The model hears that, and the checkweighman goes on'
    t = Talk('its server', ['x\n']); server(t, 'new')
    t = Talk('a mark that is none', ['USE: call new tide {"place":"\\uZZZZ"}\n', 'Good.\n']); t.say('look into it'); t.see('^Good'); t.check(len(M.asked) == 2, 'the model was not told')
    t = Talk('and after it', [piece('text', 'After', 'hello')]); t.say('a note'); t.asks('Put '); t.say('no'); t.see('^! ')
@case
def a_bar_in_a_name(t=None):
    'the index of old versions has | between its parts, and names may have one'
    t = Talk('a bar in a name', [piece('text', 'plan', 'one\n2')]); t.say('write /notes/a|b.txt one'); t.see('^written'); t.say('write /notes/a.txt mine'); t.see('^written')
    t.say('change /notes/a|b.txt: more of it'); t.asks('.'); t.say('yes'); t.see(r'^\+ '); t.say('back'); time.sleep(2); t.say('read /notes/a.txt'); t.see('^mine'); t.say('read /notes/a|b.txt'); time.sleep(1)
    t.check(t.log().split()[-1:] == ['one'], 'the old version did not come back to its place')
@case
def bytes_that_are_no_text(t=None):
    'a tool answers with bytes that are no UTF-8. What the model is sent has to be JSON all the same'
    old = P.H.out
    def out(s, status, body=None, head={}, stream=None):
        if isinstance(body, dict) and 'content' in body.get('result', {}): body = json.dumps(body, ensure_ascii=False).encode().replace(b'High', b'H\xffgh \xc3')
        return old(s, status, body, head, stream)
    P.H.out = out
    try: t, back = tool_talk('new', 'call new tide {"place":"a"}'); t.check('H?gh ?' in back, 'the model got ' + repr(back[-80:]))
    finally: P.H.out = old
for f in ALL:
    if only and not any(w in f.__name__ for w in only): continue
    a = time.time(); n = len(bad); f(); print('good ' if len(bad) == n else 'WRONG', f.__name__.replace('_', ' '), f'{time.time() - a:.1f} s', flush=True)
s = [l for l in v.told().splitlines() if 'stopped:' in l and not re.search('stopped: 4[34]|trial: Crash stopped', l)]      # 43 and 44: ended on purpose
print('parts that stopped:', s); v.end(); print(f'{len(bad)} wrong'); sys.exit(bool(bad or s))
