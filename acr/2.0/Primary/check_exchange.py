"""From the Git repository root run python -IB acr/2.0/Primary/check_exchange.py PATH_TO_LATTICE.
Full history is needed to corroborate early packets and sheets against their original generation.
"""
from pathlib import Path
p=Path('acr/2.0/Primary')
import sys,subprocess,json
sys.path.insert(0,str(Path(sys.argv[1]).resolve(strict=True)))
from core import document,handoff,bird
if not __debug__:sys.exit('Run with assertions enabled')
report=json.loads(subprocess.check_output([sys.executable,'-IB',str(p/'reviews/06/check_payloads.py'),'.',sys.path[0]]))
def git(*a):return subprocess.check_output(['git',*a])
for row in report['files']:
    if row['status'] in ('valid','matched'):continue
    lane=row['file'].split('/')[0]
    repo='acr/2.0/'
    path=repo+row['file']
    raw=Path(path).read_bytes()
    ws=next((Path(repo)/lane).glob('*workspace.json')).as_posix()
    for rev in git('log','--format=%H','--',ws).decode().split():
        obj=document.validate(document.loads(git('show',rev+':'+ws)))
        if row['kind']=='packet':
            packet=document.loads(raw)
            if obj['generation']!=packet['generation']:continue
            row['receipt']=handoff.check_packet(packet,against=obj)
        else:
            if document.digest(obj)!=row['snapshot']:continue
            assert bird.sheet(obj,row['output'])==raw
        row.update(status='matched at historical revision',source=ws,commit=rev,generation=obj['generation'])
        row.pop('reason',None)
        print(row['file'],rev[:8],row['generation'])
        break
    else:print('UNMATCHED',row['file'])
assert not report['errors'] and all(r['status'].startswith(('valid','matched')) for r in report['files'])
print(report['workspaces'],report['packets'],report['sheets'])
(p/'receipts/exchange.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n',encoding='utf-8',newline='\n')
