"""Check the read-only /system projection with the production shelf handlers.

Usage: python3 tests/system_tree.py HUMBOLDT
Only the part byte/size and IPC argument calls are simulated. The Python
tree oracle uses actual part names from system.txt and synthetic aliases.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import re
import shutil
import struct
import subprocess
import sys

ROOT = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else Path(__file__).resolve().parents[1]
H = Path(sys.argv[1] if len(sys.argv) > 1 else os.environ['HUMBOLDT']).resolve()
SHELF = Path(sys.argv[3]) if len(sys.argv) > 3 else ROOT / 'programs/files.txt'


def require(predicate, msg):
    if not predicate:
        raise RuntimeError(msg)


def fn(text, name):
    start = re.search(r'^fn ' + name + r'\(.*$', text, re.M)
    if not start:
        raise ValueError(name)
    if start[0].endswith('}'):
        return start[0]
    return text[start.start():text.index('\n}', start.end())+2]


def fixture(work):
    src = SHELF.read_text(encoding='utf8')
    library = (ROOT / 'lib/files.txt').read_text(encoding='utf8')
    for path in (ROOT / 'lib').glob('*.txt'):
        shutil.copyfile(path, work / path.name)
    shutil.copyfile(SHELF, work / 'service.txt')
    subprocess.run([H, 'make', 'service.txt', 'service.hb'], cwd=work, check=True)
    functions = ['system', 'whole_part', 'about_part', 'in_list', 'one_line']
    if '\nfn part_folder(' in src:
        functions.append('part_folder')
    code = '\n'.join(fn(src, name) for name in functions)
    code = code.replace('host(5, 12, ', 'sample_part(').replace('int(m, ', 'argument(m, ')
    constants = ['LIST', 'REMOVE', 'RENAME', 'FOLDER', 'FACTS', 'SOME', 'A_FILE', 'A_FOLDER']
    parts = [re.search('^const ' + key + r' = \d+',library,re.M)[0] for key in constants]
    parts += [fn(library, k) for k in ['name_in', 'after', 'inside_of']]
    parts.append(fn((ROOT / 'lib/words.txt').read_text(encoding='utf8'),'smaller_'))
    parts.append(code)
    parts.append('''const S_PARTS = 0
fn sample_part(n, k) { if k == 2 { return len(n) } return n }
fn argument(m, i) { return 0 }
fn main(names, requests) {
    s = list(1) s[S_PARTS] = names
    at = 0
    while at < len(requests) {
        end = find(requests, 0, at + 1)
        out = system(s, nil, requests[at], requests[at + 1 : end])
        if kind(out) != 2 { out = "" }
        size = bytes(4)
        set4(size, 0, len(out))
        put(size) put(out)
        at = end + 1
    }
}
''')
    (work / 'project.txt').write_text('\n'.join(parts), encoding='utf8', newline='\n')
    subprocess.run([H,'make','project.txt','projection.hb'], cwd=work, check=True)


def exercise(work, names):
    folders = {''}
    for path in names:
        parts = path.split('/')
        folders.update('/'.join(parts[:i]) for i in range(1,len(parts)))
    leaves = set(names) - folders
    aliases = sorted(set(names) & folders)
    requests = [(3,key) for key in sorted(folders)] + [(op,key) for op in (7,1) for key in aliases]
    requests.append((7,'plain' if 'plain' in leaves else 'kernel.canary'))
    (work/'parts').write_bytes(('\0'.join(names)+'\0\0').encode())
    (work/'requests').write_bytes(b''.join(bytes([op])+('/system' + ('/'+path if path else '') + '\0').encode()
                                         for op,path in requests))
    result = subprocess.check_output([H,'run','projection.hb','parts','requests','--steps','50000000'],
                                     cwd=work,timeout=30)
    cursor = 0
    observed = set()
    for op,key in requests:
        size, = struct.unpack_from('<I',result,cursor)
        data = result[cursor+4:cursor+4+size]
        cursor += 4 + size
        require(len(data)==size,'truncated reply')
        if op == 7:
            require(len(data)==17 and data[0]==(2 if key in folders else 1),'wrong FACTS '+key)
        elif op == 1:
            require(data == key.encode(),'named read changed '+key)
        else:
            expected = {p.rsplit('/',1)[-1]:(2 if p in folders else 1)
                        for p in folders|leaves if p and p.rpartition('/')[0]==key}
            listing = {}
            i = 0
            while i < size:
                n,k,length,stamp=struct.unpack_from('<HBQQ',data,i)
                name=data[i+19:i+19+n].decode()
                require(name and name not in listing,'duplicate part '+name)
                full=key+'/'+name if key else name
                require(length==(len(full.encode()) if k==1 else 0),'entry length '+full)
                if k==1:
                    observed.add(full)
                listing[name]=k
                i+=19+n
            missing = [p for p in expected if expected[p] != listing.get(p)]
            require(i==size and listing==expected, 'bad directory '+(key or '/system')+' '+str(missing))
    require(cursor==len(result) and observed==leaves,'mismatch in projected leaf set')
    return len(folders),len(leaves),aliases


def main():
    current=[line.split()[1] for line in (ROOT/'system.txt').read_text(encoding='utf8').splitlines()
             if line.strip() and not line.startswith('#')]
    if 'installer' in current:
        current.append('install.stub')
    synthetic=['app','app/repo','app/repo/code.txt','apple','app2','app2/logo','plain']
    with TemporaryDirectory() as folder:
        work=Path(folder)
        fixture(work)
        a=exercise(work,current)
        for group in (current,synthetic):
            require(exercise(work,group)==exercise(work,list(reversed(group))),'order dependence')
    print('System tree passed for',a[0],'directories and',a[1],'visible parts. Aliases',', '.join(a[2]))
    print('Real catalogue and nested case passed in both orders. LIST, FACTS and direct reads checked.')


if __name__=='__main__':
    main()
