"""Offline independent check of the stock guest FAT captures and source metadata."""
import json
import os
from pathlib import Path
import re
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial import PIN, ISO, ROOT, HOST, PREFIX, FILES, digest, ensure, identity, expected_inputs, readback

def check(run):
    ensure(re.fullmatch('[a-z0-9_-]{1,32}',run),'invalid name')
    out=Path(os.environ['TAILORBIRD_TRIALS']).resolve(strict=True)/run
    j=json.loads((out/'report.json').read_text())
    ensure(j['success'] and j['iso_and_media_backing_unchanged'] and j['qemu_exit']==0,'run did not finish')
    ensure(j['pin']==PIN and j['iso_sha256']==ISO and j['base']=='https://'+HOST+PREFIX,'different inputs')
    expect=expected_inputs()
    ensure(len(j['downloads'])==len(FILES)==len(j['host']),'missing result')
    last=readback(out/'blank.img')
    ensure(set(last)==set(expect) and not any(last.values()),'preexisting data')
    for i,(key,path) in enumerate(FILES.items()):
        image=out/f'export-{i}.img'
        current=readback(image)
        ensure(current==dict(last,**{key:expect[key]}),'unexpected FAT delta at '+key)
        ensure(j['host'][i]['status']==200 and j['host'][i]['path']==path,'host request mismatch')
        for field,value in identity(expect[key]).items():
            ensure(j['host'][i][field]==value,'host bytes changed')
        result=j['downloads'][i]
        ensure(result['equal'] and result['path']==path and result['received']==identity(current[key])
               and result['expected']==identity(expect[key]),'guest bytes mismatch')
        png=f'result-{i}.png'
        ensure(j[png]['sha256']==digest(out/png),'screen capture mismatch')
        print(path,len(current[key]),identity(current[key])['sha256'])
        last=current
    index=json.loads(last['INDEX.TXT'])
    tally=next(e for e in index['packages'] if e['name']=='tally')
    ensure(tally['package']==identity(last['MANIFEST.TXT']),'guest manifest mismatch')
    package=json.loads(last['MANIFEST.TXT'])
    ensure(package['name']=='tally' and package['version']==tally['version'],'manifest identity')
    ensure(package['files']==[dict(path='main.txt',**identity(last['MAIN.TXT'])),
                              dict(path='app.icon',**identity(last['APP.ICO']))],'guest assets differ')
    print('All four cumulative FAT captures agree with the pinned Git blobs and the downloaded catalogue.')

if __name__=='__main__':check(sys.argv[1])
