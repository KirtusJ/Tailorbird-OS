#!/usr/bin/env python3
"""lib/hands.txt: sentences about the desk and what they become, and sentences about something else, which must become nothing"""
import os, shutil, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); H = os.environ.get('HUMBOLDT', ROOT + '/../humboldt/humboldt')
d = tempfile.mkdtemp(); [shutil.copy(f'{ROOT}/lib/{f}', d) for f in ('hands.txt', 'words.txt', 'plain.txt')]; shutil.copy(ROOT + '/tests/programs/hands.txt', d + '/t.txt')
r = subprocess.run([H, 'make', d + '/t.txt', '--output', d + '/t.hb'], capture_output=True, text=True); assert r.returncode == 0, r
def hands(t, w='Files\nSomething new\nClock\n'): r = subprocess.run([H, 'run', d + '/t.hb', '=' + t, '=' + w], capture_output=True, text=True); assert r.returncode == 0, (t, r); return r.stdout
Q = [('open files', 'open files_\n'), ('Please open the terminal!', 'open terminal\n'), ('Taylor, can you open files and text?', 'open files_\nopen text\n'), ('open my shopping list', 'open @shopping-list\n'), ('open it', 'open @shopping-list\nsit Shopping list\n'), ('open the browser', 'open web\n'),
     ('close the clock', 'close Clock\n'), ('put files to the left', 'put Files\tleft\n'), ('move the clock window to the right', 'put Clock\tright\n'), ('put files on the left and the clock on the right', 'put Files\tleft\nput Clock\tright\n'), ('make files full screen', 'put Files\tfull\n'),
     ('files and clock side by side', 'put Files\tleft\nput Clock\tright\n'), ('open settings and text side by side', 'open settings\nput \tleft\nopen text\nput \tright\n'), ('put the clock next to files', 'put Clock\tleft\nput Files\tright\n'),
     ('make it dark', 'theme dark\n'), ('dark mode', 'theme dark\n'), ('make it light, then open files', 'theme light\nopen files_\n'), ('come here', 'bar\nsay Here I am.\n'), ('go home', 'home\n'), ('what is running?', 'open monitor\nsit System\n'),
     ('tidy up', 'put Files\tupper-left\nput Something new\tupper-right\nput Clock\tlower-left\n'), ('sit on the clock', 'sit Clock\n')]
N = ['a shopping list with milk, bread and apples', 'open a bakery in my story', 'make it blue', 'make the clock bigger and red', 'write a letter to the bank', 'a timer for eggs', 'close the deal letter', 'put milk on the list', 'make me a table with left and right columns', 'what is the capital of France?', 'open', 'close', 'the', '', 'and', ', , ,', 'open files and a letter to my aunt',
     'move', 'dark chocolate recipe', 'a picture of a house and a tree', 'open the window of my heart', 'x' * 300, 'open ' * 30]
wrong = 0
for a, w in Q:
    if hands(a) != w: wrong += 1; print('wrong:', a, repr(hands(a)), 'expected', repr(w))
for a in N:
    if hands(a): wrong += 1; print('taken for the desk:', a[:60], repr(hands(a)))
print(len(Q), 'sentences about the desk,', len(N), 'about something else:', wrong, 'wrong'); sys.exit(wrong > 0)
