#!/usr/bin/env python3
"""Does every link in every document lead somewhere? Files and folders, headings, and files that are named as `code`. Links into the internet are only listed with --out."""
import os, re, sys
from urllib.parse import unquote
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
def slug(h): h = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', h).replace('`', '').replace('*', '').strip().lower(); return re.sub(r'[^\w\- ]', '', h).replace(' ', '-')
def heads(t): return {slug(l.lstrip('#')) for l in re.sub(r'```.*?```', '', t, flags=re.S).split('\n') if re.match(r'#{1,6} ', l)} | set(re.findall(r'<a (?:id|name)="([^"]+)"', t))
MADE = {'kernel.canary', 'hall.humboldt', 'made.iso', 'canary.made', 'made.log', 'out.img', 'lines.img'}
def faults(f, t):
    bad = []; here = os.path.dirname(f); plain = re.sub(r'```.*?```', '', t, flags=re.S)
    for a in re.findall(r'\]\(([^)\s]+)\)', plain) + re.findall(r'(?:src|srcset)="([^"]+)"', plain):
        if re.match(r'https?:|mailto:', a): continue
        p, _, h = a.partition('#'); q = os.path.normpath(os.path.join(here, unquote(p))) if p else f
        if not os.path.exists(q): bad.append(f'{f}: {a} is not there'); continue
        if h and q.endswith('.md') and h not in heads(open(q, encoding='utf8').read()): bad.append(f'{f}: {a} has no such heading')
    for a in re.findall(r'`((?:tests|lib|programs|kernel|gate|tools|assets|guide|hall|engine|kits|lamp|macaw|acr|docs|design)/[\w./-]+\.\w+)`', plain):
        if not os.path.exists(a) and not os.path.exists(os.path.join(here, a)) and os.path.basename(a) not in MADE: bad.append(f'{f}: `{a}` is not there')
    return bad
if __name__ == '__main__':
    for t in ('[a](nowhere.md)', '[a](README.md#no-such-heading)', '`tests/nothing.py`'): assert faults('README.md', t), 'a planted fault was not seen'
    assert not faults('README.md', '[a](README.md#build-and-start-it) `tests/links.py` [b](https://x.y)')
    all_ = [os.path.join(p, x)[2:] for p, d, l in os.walk('.') if '/.git' not in p and '/tmp' not in p for x in l if x.endswith('.md')] + ['RELEASE']; bad = [b for f in sorted(all_) for b in faults(f, open(f, encoding='utf8').read())]
    print('\n'.join(bad) or f'{len(all_)} documents, every link and every named file is there'); sys.exit(bool(bad))
