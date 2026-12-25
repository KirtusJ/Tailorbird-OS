"""Makes assets/zones.txt from the time zone database (public domain, https://www.iana.org/time-zones) of the machine it runs on:
one line for each place, `city|country|part of the country|rule|exceptions`. The rule is the last line of its TZif file: what counts when
nothing else is said. Exceptions are changes from 2026 on that follow no rule (Ramadan, a law of this year): `when:minutes ...`, when in seconds
since 1970. After the last of them the rule counts.
    python3 assets/make/zones.py > assets/zones.txt"""
Z = '/usr/share/zoneinfo/'
import datetime as D, io, struct, zoneinfo
def later(id, rule):
    d = open(Z + id, 'rb').read(); n = struct.unpack('>6I', d[20:44]); at = 44 + n[3] * 5 + n[4] * 6 + n[5] + n[2] * 8 + n[1] + n[0]
    n = struct.unpack('>6I', d[at + 20:at + 44]); at += 44; T = struct.unpack(f'>{n[3]}q', d[at:at + 8 * n[3]]); I = d[at + 8 * n[3]:at + 9 * n[3]]; at += 9 * n[3]
    off = [struct.unpack('>i', d[at + 6 * i:at + 6 * i + 4])[0] // 60 for i in range(n[4])]
    L = [(t, off[i]) for t, i in zip(T, I) if t > 1767225600]      # from 2026 on
    # what came before them counts as well, so the first one says it
    B = [off[i] for t, i in zip(T, I) if t <= 1767225600]
    # a place that only follows its rule needs nothing. The last change ends the table: then the rule counts
    return [(0, B[-1])] + L if L and B else []
def by_rule(rule):
    "a reader that knows nothing but the rule: a TZif file without any change, and the rule at its end"
    b = b'TZif2' + bytes(15) + struct.pack('>6I', 0, 0, 0, 0, 1, 4) + struct.pack('>iBB', 0, 0, 0) + b'UTC\0'
    return zoneinfo.ZoneInfo.from_file(io.BytesIO(b + b + b'\n' + rule.encode() + b'\n'))
def differs(rule, L):
    "is anything in the table from the end of 2026 on not what the rule says?"
    z = by_rule(rule); off = lambda t: z.utcoffset(D.datetime.fromtimestamp(t, D.timezone.utc).astimezone(z)).total_seconds() // 60; now = 1798156800; L = [(now, [o for t, o in L if t <= now][-1])] + [(t, o) for t, o in L if t > now] if L else []
    return any(off(t) != o or k and off(t - 1) != L[k - 1][1] for k, (t, o) in enumerate(L))
names = dict(l.rstrip('\n').split('\t')[:2] for l in open(Z + 'iso3166.tab', encoding='utf8') if l[0] != '#')
names['GB'] = 'United Kingdom'; names['MM'] = 'Myanmar'; names['US'] = 'United States'
out = []
for l in open(Z + 'zone.tab', encoding='utf8'):
    if l[0] == '#': continue
    p = l.rstrip('\n').split('\t'); id = p[2]
    rule = open(Z + id, 'rb').read().rstrip(b'\n').split(b'\n')[-1].decode()
    q = id.split('/'); city = q[-1].replace('_', ' ')
    if len(q) > 2: city += ', ' + q[1].replace('_', ' ')
    if id.startswith('Antarctica'): continue
    L = later(id, rule); L = L if differs(rule, L) else []; part = p[3] if len(p) > 3 else ''
    part = {'MST - BC (most areas)': 'British Columbia'}.get(part, part)
    out.append((names[p[0]], city, part, rule, L))
out.sort(key=lambda a: (a[1].lower(), a[0]))
v = open(Z + 'tzdata.zi').readline().split()[-1]
print(f'# city|country|part of it|rule|exceptions. Made by assets/make/zones.py from the time zone database {v}, which belongs to everybody')
for c, t, n, r, L in out: print('|'.join((t, c, n, r, ' '.join(f'{a}:{b}' for a, b in L))))
