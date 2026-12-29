"""One temporary trust root, two local QEMU adapters, no host-facing network."""
from contextlib import contextmanager
import re

from guest import require
from net_paths import Site, identity


def configure(root, tmp, mode):
    context = identity(tmp, root / 'assets')
    if mode == 'repository':
        lib = root / 'lib/repository.txt'
        require(lib.exists() and (root / 'programs/shopget.txt').exists(),
                'Repository mode needs the integrated Shop worker')
        source = lib.read_text()
        pattern = r'https://raw\.githubusercontent\.com/KirtusJ/Tailorbird-OS/([0-9a-f]{40})/store/'
        matches = re.findall(pattern, source)
        require(len(matches) == 1, 'Expected one pinned Tailorbird store root')
        print('Repository source pin', matches[0], flush=True)
        lib.write_text(re.sub(pattern, 'https://link.test/store/', source))
    return context


class Catalogue(Site):
    def __init__(self, ctx, road, files, interrupt):
        self.files = files
        self.interrupt = interrupt
        self.requested = []
        super().__init__(ctx, road)

    def response(self, request):
        line = request.split(b'\r\n', 1)[0]
        files = {f'GET /store/{path} HTTP/1.1'.encode(): path for path in self.files}
        name = files[line]
        self.requested.append(name)
        body = self.files[name]
        if self.interrupt:
            require(name == 'index.json' and len(body) > 512, 'Expected a catalogue prefix')
            return body[:512], len(body)
        return body, len(body)


@contextmanager
def links(context, root, interrupt, mode, stop):
    names = ['index.json', 'convert/package.json', 'convert/main.txt', 'convert/app.icon']
    files = {name: (root / 'store' / name).read_bytes() for name in names}
    wire = Catalogue(context, 'wire', files, interrupt)
    usb = Catalogue(context, 'usb', files, False)
    try:
        yield wire, usb
        require(wire.requested == ['index.json'], f'Unexpected wired requests {wire.requested}')
        expected = ['index.json'] if interrupt else []
        if mode == 'repository' and interrupt:
            expected += names
        if stop:
            expected = []
        require(usb.requested == expected, f'Unexpected USB requests {usb.requested}')
        print('Local HTTPS', wire.requested, '→', usb.requested, flush=True)
    finally:
        for site in (wire, usb):
            site.peer.send(b'')
            site.peer.close()
