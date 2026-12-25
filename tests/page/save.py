"""save.py FOLDER [NUMBER...]: saves the real pages listed in PAGES.md with their style sheets and pictures, so that they can be laid out again and
again by Google Chrome and by Surfbird from the same bytes. Each page is a folder with index.json (address -> file, kind). Pages are never committed."""
import json, os, re, subprocess, sys, hashlib, concurrent.futures as cf
from urllib.parse import urljoin, urldefrag
import lxml.html
UA = 'Mozilla/5.0 (X11; TailorbirdOS x86_64) Surfbird/1.0'
HERE = os.path.dirname(os.path.abspath(__file__))
def pages():
    """number -> (name, address), from the table in PAGES.md"""
    o = {}
    for l in open(os.path.join(HERE, 'PAGES.md'), encoding='utf-8'):
        m = re.match(r'\|\s*(\d+)\s*\|\s*([\w.-]+)\s*\|\s*<?(https?://[^\s|>]+)>?\s*\|', l)
        if m: o[int(m[1])] = (m[2], m[3])
    return o
def get(u):
    r = subprocess.run(['curl', '-sS', '-L', '--compressed', '-m', '40', '-A', UA, '-H', 'Accept: text/html,application/xhtml+xml,text/css,image/webp,image/png,image/*,*/*;q=0.8', '-H', 'Accept-Language: en', '-w', '\n%{http_code}\t%{content_type}\t%{url_effective}', u], capture_output=True)
    body, _, last = r.stdout.rpartition(b'\n'); code, kind, final = (last.decode('utf-8', 'replace').split('\t') + ['', '', ''])[:3]
    return (body, kind, final) if code == '200' else (None, code, u)
def save(folder, name, url):
    d = os.path.join(folder, name); os.makedirs(d, exist_ok=True); index = {}; seen = set(); base = url
    def put(u, body, kind):
        f = hashlib.sha1(u.encode()).hexdigest()[:16]; open(os.path.join(d, f), 'wb').write(body); index[u] = [f, kind]
    body, kind, final = get(url)
    if body is None: print(name, 'no', kind); return
    put(url, body, kind); put(final, body, kind); base = final
    t = lxml.html.fromstring(body); b = t.find('.//base')
    if b is not None and b.get('href'): base = urljoin(base, b.get('href'))
    want = []
    for e in t.iter('link'):
        if 'stylesheet' in (e.get('rel') or '').lower() and e.get('href'): want.append(urljoin(base, e.get('href')))
    for e in t.iter('img', 'source', 'input', 'video'):
        for a in ('src', 'poster'):
            if e.get(a): want.append(urljoin(base, e.get(a)))
        for s in (e.get('srcset') or '').split(','):
            if s.strip(): want.append(urljoin(base, s.split()[0]))
    css = [(body.decode('utf-8', 'replace'), base)]
    def refs(text, at): return [urljoin(at, m[1].strip()) for m in re.finditer(r'''url\(\s*['"]?([^'")]+)['"]?\s*\)''', text) if not m[1].startswith('data:')] + [urljoin(at, m[1]) for m in re.finditer(r'''@import\s+['"]([^'"]+)['"]''', text)]
    # pictures in style elements and attributes
    want += refs(css[0][0], base)
    for depth in range(4):
        todo = [u for u in dict.fromkeys(urldefrag(u)[0] for u in want) if u.startswith('http') and u not in seen][:400]; want = []; seen |= set(todo)
        if not todo: break
        with cf.ThreadPoolExecutor(8) as x:
            for u, (body, kind, final) in zip(todo, x.map(get, todo)):
                if body is None or len(body) > 8000000 or kind.startswith(('video', 'audio', 'text/html')): continue
                put(u, body, kind)
                if 'css' in kind: want += refs(body.decode('utf-8', 'replace'), final)
    json.dump({'url': base if False else (final if False else url), 'final': base, 'files': index}, open(os.path.join(d, 'index.json'), 'w'), indent=0)
    print(name, len(index), 'files', sum(os.path.getsize(os.path.join(d, f)) for f in {v[0] for v in index.values()}), 'bytes')
if __name__ == '__main__':
    p = pages(); w = [int(a) for a in sys.argv[2:]] or sorted(p)
    for i in w: save(sys.argv[1], *p[i])
