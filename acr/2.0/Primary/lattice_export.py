"""Update the Primary Lattice with accepted evidence. Never import peer assertions as our observations."""
import hashlib,json,sys,argparse,os
from pathlib import Path
home=Path(__file__).resolve().parent
if os.name=='nt' and home.drive.upper()!='E:':sys.exit('Keep the Primary Lattice on E:')
stack=Path(os.environ.get('PRIMARY_LATTICE',home.parents[3]/'lattice')).resolve()
if os.name=='nt' and stack.drive.upper()!='E:':sys.exit('Use the E: Lattice stack')
sys.path.insert(0,str(stack))
from core import document as doc,workspace as ws,bird,query,handoff
out=home/'Primary.workspace.json'
def links(keys):return [dict(to=k,propagate=True) for k in keys]
def event(k,t,b,keys=(),facts=None):
    return dict(op='create',id=k,title=t,author='Director Codex Primary',body=b,links=links(keys),facts=facts or {})
def run(d,*ops):return ws.apply(d,list(ops),d['generation'])[0]
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def load():
    if out.exists() and not os.environ.get('PRIMARY_INIT'):return doc.validate(doc.loads(out.read_bytes()))
    d=doc.blank('Tailorbird 2.0 / Primary integration')
    d=run(d,event('brief','Principal request','One main, one reviewed boot image, everyday desktop and laptop readiness considered separately.'),
          event('input','Root of integration','Start only at cb269496096fc30b97993efab3ea14d5721df196.',('brief',)),
          event('test','What establishes readiness?','Initial hypothesis. Individually demonstrated features are sufficient.',('brief',)))
    roles=['Storage and Macaw','Accounts and lock','Shop','Connectivity','Desktop','Installer','Power cuts','Regression coverage']
    d=run(d,*[event('team'+k,k+' / '+v,'Await source, scope and evidence.',('input',)) for k,v in zip('ABCDEFGH',roles)])
    d=run(d,event('image','Integrated artifact','Pending boot, contents and reproducibility.',('test',*('team'+x for x in 'ABCDEFGH'))),
          event('decision','Daily-driver decision','Pending.',('image',)),dict(op='lock',name='Opening'))
    d=run(d,event('r1','Two model responses','VM evidence cannot establish physical-device operation. Test the final image and verify transfers at subsystem boundaries.',('input',),
                  {p.stem:digest(p) for p in (home/'harness').glob('r1-*.txt')}),
          dict(op='revise',id='test',body='Require a joined build, cross-feature controls and separate physical computer and human evidence.',links=links(['brief','r1'])))
    return d
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--changes',type=Path)
    parser.add_argument('--lock')
    a=parser.parse_args()
    d=load()
    if a.changes:d=run(d,*json.loads(a.changes.read_text(encoding='utf-8-sig')))
    if a.lock:d=run(d,dict(op='lock',name=a.lock))
    graph=ws.View(d).graph('decision')
    assert not any(i['cycle'] for i in graph['nodes'])
    stale={i['id']:i['risk'] for i in graph['nodes'] if i['risk']}
    snapshot={'generation':d['generation'],'digest':doc.digest(d),'stale':stale,'graph':graph}
    raw=doc.encoded(d)
    assert doc.digest(doc.validate(doc.loads(raw)))==snapshot['digest']
    packet=query.packet(ws.RevisionView(d),'decision')
    handoff.check_packet(packet,against=d)
    sheet=bird.sheet(d,'decision')
    (home/'Decision.packet.json').write_bytes(doc.encoded(packet))
    (home/'Decision.bird').write_bytes(sheet)
    temp=out.with_suffix('.tmp');temp.write_bytes(raw);temp.replace(out)
    (home/'impact.json').write_text(json.dumps(snapshot,indent=2)+'\n',encoding='utf8',newline='\n')
    print(snapshot['generation'],snapshot['digest'],stale)
if __name__=='__main__':main()
