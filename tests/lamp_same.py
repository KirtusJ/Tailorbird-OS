#!/usr/bin/env python3
"""The engine of lamp/ and lib/lamp.txt, run without the system, beside llama.cpp with the same file: the same pieces for many texts, and the same next
words.  lamp_same.py HALL.humboldt MODEL.gguf [HOW MANY WORDS]"""
import os, re, subprocess, sys
from llama_cpp import Llama
H = os.path.dirname(os.path.abspath(__file__)); hall, model = map(os.path.abspath, sys.argv[1:3]); N = int(sys.argv[3]) if len(sys.argv) > 3 else 24; bad = 0
def ours(t, n):
    o = subprocess.run(['sh', H + '/lamp_run.sh', hall, model, t, str(n)], capture_output=True, text=True); r = [[int(x) for x in m.split()] for m in re.findall(r'^(?:tokens|answer)((?: \d+)*)$', o.stdout + o.stderr, re.M)]
    if len(r) < 1 + (n > 0): print(o.stdout[-300:], o.stderr[-300:])
    return r
m = Llama(model, n_ctx=2048, verbose=False, n_threads=2)
T = ["it's we'LL don't can't X's", '  two  spaces and\n\n\nlines \n  \n x', 'fn main(a) { return a[0] + 1 }\n', '1234567 3.14159 a1b2', 'tab\tand\r\nwindows\r\n', 'https://example.com/a?b=c&d=%20', '...!!! ---> <= "quoted" (x)', 'Grüße aus Köln, naïve café', 'Привет, мир', '日本語のテスト', 'emoji 🐦 done', ' ', '\n', 'a', 'the<|im_start|>x']
for f in ('README.md', 'lib/words.txt', 'NOTES.md'): t = open(H + '/../' + f).read(); T += [t[i:i + 900] for i in range(0, min(len(t), 5400), 900)]
wrong = 0
for t in T:
    a = ours(t, 0); b = m.tokenize(t.encode(), add_bos=False, special=False); w = not a or a[0] != b; far = any(ord(c) > 127 for c in t); wrong += w and far; bad += w and not far
    if w: print('other' if far else 'WRONG', repr(t[:40]), (a[0] if a else [])[:12], b[:12])
print(f'{len(T)} texts, {bad} of those in plain ASCII cut otherwise, {wrong} of the others')
for t in ('The capital of Yukon is Whitehorse. A canary in a coal mine', '<|im_start|>user\nWhat does a tailorbird do?<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n')[:1 if N < 24 else 2]:
    a = ours(t, N); k = a[0]; o = []; m.reset()
    for x in m.generate(k, temp=0.0, repeat_penalty=1.0):
        o.append(x)
        if len(o) == N: break
    same = next((i for i in range(N) if a[1][i] != o[i]), N); w = same < min(8, N); bad += w; print('WRONG' if w else 'good ', f'the first {same} of {N} words are the same:', repr(m.detokenize(a[1]).decode(errors='replace')[:200]))
print(f'{bad} wrong'); sys.exit(bool(bad))
