"""signs.py > assets/surf/signs: the 2,231 names of signs of HTML (&amp; and the like) as lib/markup.txt reads them. The list is that of the standard
(https://html.spec.whatwg.org/entities.json), which Python carries as html.entities.html5. Sorted by bytes: u16 how many, u16 the place of each,
and there: length, name, length, what it stands for in UTF-8."""
import html.entities, struct, sys
l = sorted((k.encode(), v.encode()) for k, v in html.entities.html5.items()); o = 2 + 2 * len(l); at = []; b = b''
for k, v in l: at.append(o + len(b)); b += bytes([len(k)]) + k + bytes([len(v)]) + v
sys.stdout.buffer.write(struct.pack('<H', len(l)) + b''.join(struct.pack('<H', a) for a in at) + b)
