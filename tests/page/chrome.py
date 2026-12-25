"""Google Chrome as a judge: opens a saved page (save.py) or a small one without the network, without scripts and with the letters of Tailorbird OS, and
says what it made of it. Used by style.py, layout.py and compare.py. All families that are no names of fonts here become IBM Plex, in both browsers."""
import json, os, re, shutil, subprocess, sys, tempfile
from urllib.parse import urljoin, urldefrag
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
SANS = 'Arial Helvetica HelveticaNeue Verdana Tahoma Roboto Inter Ubuntu Cantarell'.split() + ['Segoe UI', 'Helvetica Neue', 'Open Sans', 'Noto Sans', 'Lucida Grande', 'Trebuchet MS', 'Liberation Sans', 'DejaVu Sans']
SERIF = ['Georgia', 'Times', 'Times New Roman', 'Cambria', 'Palatino']; MONO = ['Consolas', 'Menlo', 'Monaco', 'Courier', 'Courier New', 'SFMono-Regular', 'Liberation Mono', 'DejaVu Sans Mono', 'Lucida Console']
def fonts():
    d = tempfile.mkdtemp(prefix='fonts'); alias = lambda names, to: ''.join(f'<match target="pattern"><test name="family" compare="eq"><string>{n}</string></test><edit name="family" mode="assign" binding="same"><string>{to}</string></edit></match>' for n in names)
    open(d + '/fonts.conf', 'w').write(f'<?xml version="1.0"?><!DOCTYPE fontconfig SYSTEM "fonts.dtd"><fontconfig><dir>{ROOT}/assets/fonts</dir><cachedir>{d}/cache</cachedir>' + alias(SANS + ['sans-serif', 'system-ui', 'ui-sans-serif'], 'IBM Plex Sans') + alias(SERIF + ['serif'], 'IBM Plex Serif') + alias(MONO + ['monospace', 'ui-monospace'], 'IBM Plex Mono') + '</fontconfig>')
    return d + '/fonts.conf'
class Saved:
    """A saved page: its bytes, and those of everything it needs"""
    def __init__(self, folder):
        self.folder = folder; x = json.load(open(os.path.join(folder, 'index.json'))); self.url = x['url']; self.files = x['files']
    def get(self, u):
        f = self.files.get(u) or self.files.get(urldefrag(u)[0]); return (open(os.path.join(self.folder, f[0]), 'rb').read(), f[1]) if f else None
class Made:
    """A small page of our own"""
    def __init__(self, html, files={}): self.url = 'http://test.example/'; self.files = {self.url: (html if isinstance(html, bytes) else html.encode(), 'text/html; charset=utf-8'), **files}
    def get(self, u): return self.files.get(u)
class Chrome:
    def __init__(self, wide=1000, high=700, dark=0, fine=1):
        os.environ['FONTCONFIG_FILE'] = fonts()
        from playwright.sync_api import sync_playwright
        self.p = sync_playwright().start()
        self.b = self.p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox', '--font-render-hinting=none', '--disable-font-subpixel-positioning=false', '--enable-font-subpixel-positioning', '--hide-scrollbars'])
        self.c = self.b.new_context(java_script_enabled=False, viewport={'width': wide, 'height': high}, color_scheme='dark' if dark else 'light', device_scale_factor=fine)
    def open(self, s, pictures=True, webfonts=False):
        g = self.c.new_page(); self.missing = []
        def route(r):
            u = r.request.url; x = s.get(u)
            if x is None or (not pictures and r.request.resource_type == 'image') or (not webfonts and r.request.resource_type == 'font'): self.missing.append(u); return r.abort()
            r.fulfill(status=200, body=x[0], headers={'content-type': x[1] or 'application/octet-stream', 'access-control-allow-origin': '*'})
        g.route('**/*', route)
        g.goto(s.url, wait_until='load', timeout=60000); return g
    def end(self): self.b.close(); self.p.stop()
