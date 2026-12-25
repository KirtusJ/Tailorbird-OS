"""The style sheets of a page as Google Chrome has them, in their order, each with those it imports in front, as one text for each"""
import re
from urllib.parse import urljoin
def sheets_of(g, s):
    o = []
    def add(text, base, media, deep=0):
        for m in re.finditer(r'''@import\s+(?:url\(\s*)?['"]?([^'")\s;]+)['"]?\s*\)?\s*([^;]*);''', re.sub(r'/\*.*?\*/', '', text, flags=re.S)):
            x = s.get(urljoin(base, m[1]))
            if x and deep < 4: add(x[0].decode('utf-8', 'replace'), urljoin(base, m[1]), m[2].strip(), deep + 1)
        o.append((f'@media {media} {{' + text + '\n}' if media and media != 'all' else text).encode())
    for e in g.query_selector_all('style, link[rel~="stylesheet" i]'):
        x = e.evaluate("e => [e.tagName, e.href || '', e.media || '', e.textContent, (e.rel || '').includes('alternate')]")
        if x[0].upper() == 'STYLE': add(x[3], s.url, x[2])
        elif not x[4]:
            y = s.get(x[1])
            if y: add(y[0].decode('utf-8', 'replace'), x[1], x[2])
    return o
