"""Do the front page and RELEASE offer both images in one and the same version? same_version.py [README RELEASE]
Every version that the table under "Get it" names has to be the first line of RELEASE."""
import re, sys
def faults(readme, release):
    want = release.split('\n')[0].strip().lstrip('v'); rows = {k: next((l for l in readme.split('\n') if l.startswith('|') and k in l.split('|')[1]), None) for k in ('The default', 'With Qwen')}; bad = []
    if not re.fullmatch(r'\d+\.\d+\.\d+', want): bad.append(f'RELEASE begins with {want!r}, which is no version')
    for k, l in rows.items():
        if l is None: bad.append(f'{k}: no such row in the table'); continue
        said = set(re.findall(r'(?<![\d.])v?(\d+\.\d+\.\d+)(?![\d.])', l))
        if said != {want}: bad.append(f'{k}: names {", ".join(sorted(said)) or "no version"}, and RELEASE says {want}')
    return bad
if __name__ == '__main__':
    good = '| **The default** | a, version 1.2.3 |\n| **With Qwen3.5 9B** | [release 1.2.3](x/v1.2.3) |'
    for r in (good.replace('version 1.2.3', 'version 1.2.4'), good.replace('v1.2.3', 'v1.2.2'), good.replace(', version 1.2.3', ''), good.split('\n')[0]): assert faults(r, 'v1.2.3\n'), 'a planted fault was not seen'
    assert not faults(good, 'v1.2.3\n')
    a = sys.argv[1:] or ['README.md', 'RELEASE']; bad = faults(*(open(f, encoding='utf8').read() for f in a))
    print('\n'.join(bad) or 'both images are offered in the same version'); sys.exit(bool(bad))
