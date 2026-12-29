"""Offline Tailorbird build and QEMU smoke lab. Fresh E: output per invocation."""
import argparse
import datetime
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time

PINS = {
    'canary.exe':'81d773005b8f7eb72d7db0a27aa603079e61eef8f84b85c097353261db3aa646',
    'humboldt/humboldt.exe':'05aeed9d3b72d90c73aeddfd677cf3e65db0643dcdb33613cab6ffabb36ac270',
    'humboldt/humboldt':'c78645390d945f449e1641b918d857e2d8fd304234eccc57c333fe3386611294'
}
BASE = Path('E:/Tailorbird2/Primary')
KERNEL = 'layout frames own memory process sheets message say sha journal stalls end lend begin random devices rooms power event boot doors'.split()
HALL = ('hall','engine','macaw/kernels')
EXCLUDE = ('.github/', 'acr/', 'docs/', 'design/', 'tailorbird.iso')
def ensure(ok,reason):
    if not ok:raise ValueError(reason)
def utc():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def sha(data):return hashlib.sha256(data).hexdigest()
def digest(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def emit(path,d):path.write_text(json.dumps(d,indent=2,sort_keys=True)+'\n',encoding='utf8',newline='\n')
def portable(p):
    return p and p.isascii() and all(x not in ('','.','..','.git') and not re.search(r'[\\:*?"<>|]',x) for x in p.split('/'))
def invoke(argv,work,timeout=1200):
    proc=subprocess.run([str(a) for a in argv],cwd=work,stdin=subprocess.DEVNULL,capture_output=True,timeout=timeout)
    if proc.returncode:
        raise RuntimeError(f'{Path(argv[0]).name} {argv[1]} exited {proc.returncode}\n'+(proc.stdout+proc.stderr).decode('utf8','replace')[-2400:])
    return proc.stdout
def git(repo,*argv):
    return invoke(['git','-c','safe.directory='+repo.as_posix(),'-c','core.autocrlf=false',*argv],repo,timeout=120)
def snapshot(repo,rev,work,tree):
    ensure(repo.drive.upper()=='E:' and repo.is_dir(),'use an E: Git checkout')
    commit=git(repo,'rev-parse','--verify','--end-of-options',rev+'^{commit}').decode().strip()
    ensure(re.fullmatch('[a-f0-9]{40,64}',commit),'need a commit')
    files={}
    if tree:
        ensure(rev=='HEAD','use --tree only with HEAD')
        paths=git(repo,'ls-files','-z').decode().strip('\0').split('\0')
        for name in paths:
            if name.startswith(EXCLUDE):continue
            p=repo/name
            ensure(portable(name) and p.is_file() and p.resolve()==p and not p.is_symlink(),'expected tracked regular file '+name)
            target=work/name
            target.parent.mkdir(parents=True,exist_ok=True)
            data=p.read_bytes()
            target.write_bytes(data)
            files[name]=sha(data)
        for name,h in files.items():
            ensure(digest(repo/name)==h,'working file changed during copy '+name)
        ensure(git(repo,'rev-parse','HEAD').decode().strip()==commit,'HEAD changed during copy')
    else:
        raw=git(repo,'archive','--format=tar',commit,'--','.',*[':(exclude)'+key.rstrip('/') for key in EXCLUDE])
        with tarfile.open(fileobj=io.BytesIO(raw),mode='r:') as archive:
            seen=set()
            for entry in archive:
                if entry.isdir():continue
                name=entry.name
                ensure(entry.isfile() and portable(name) and name.casefold() not in seen,'unexpected archive entry '+name)
                seen.add(name.casefold())
                data=archive.extractfile(entry).read()
                target=work/name
                target.parent.mkdir(parents=True,exist_ok=True)
                target.write_bytes(data)
                files[name]=sha(data)
    ensure(set(('system.txt','build.txt','kernel/make.sh','hall/make.sh','lib/version.txt'))<=files.keys(),'incomplete source')
    emit(work.parent/'inputs.json',files)
    return {'base':commit,'working_tree':tree,'count':len(files),'manifest':digest(work.parent/'inputs.json')}
def group(work,tools,cache,kind,names,report,cold):
    start=time.monotonic()
    out=work.parent
    native=kind+'.canary'
    label=native if kind=='kernel' else 'hall.humboldt'
    key=sha(json.dumps({'schema':2,'pins':PINS,'kind':kind,'inputs':[(x,digest(work/x)) for x in names]},sort_keys=True).encode())
    folder=cache/key
    rec={'key':key,'files':names,'cache':False}
    report[kind]=rec
    c=tools/'canary.exe'
    print(f'{kind} {key[:16]}',flush=True)
    if folder.is_dir() and not cold:
        values=json.loads((folder/'objects.json').read_text())
        ensure(set(values)=={native,label},'invalid cache record')
        for name,h in values.items():
            ensure(digest(folder/name)==h,'cached module changed. Quarantine the affected cache entry first')
            shutil.copyfile(folder/name,work/name)
        rec['cache']=True
    else:
        invoke([c,'make',*names,'-o',native],work)
    raw=invoke([c,'show',native],work)
    (out/(kind+'.contracts.txt')).write_bytes(raw)
    declarations=len(re.findall(rb'(?m)^fn ',raw))
    ensure(declarations and raw.count(b'always ends')==declarations and b'may never end' not in raw,kind+' lacks full termination checks')
    if kind=='hall' and not rec['cache']:
        invoke([c,'humboldt',native,tools/'humboldt/humboldt','-o',label,'--needs','avx2'],work)
    values={f:digest(work/f) for f in sorted({native,label})}
    if not folder.exists():
        stage=Path(tempfile.mkdtemp(dir=cache,prefix='new-'))
        for name in values:shutil.copyfile(work/name,stage/name)
        emit(stage/'objects.json',values)
        try:stage.rename(folder)
        except FileExistsError:pass
    ensure(json.loads((folder/'objects.json').read_text())==values,'cached and newly compiled objects disagree')
    ensure(all(digest(folder/k)==v for k,v in values.items()),'cached and fresh objects disagree')
    rec.update(sha256=values,functions=declarations,seconds=round(time.monotonic()-start,3))
    print(kind,rec['seconds'],'s',values,flush=True)

def compile_modules(work,tools,cache,report,cold):
    for name,h in PINS.items():ensure(digest(tools/name)==h,'unexpected build tool '+name)
    report['tools']=PINS
    pieces=['kernel/'+name+'.txt' for name in KERNEL if (work/'kernel'/(name+'.txt')).is_file()]
    ensure(set(pieces)=={p.relative_to(work).as_posix() for p in (work/'kernel').glob('*.txt')},'kernel source list changed, inspect kernel/make.sh')
    group(work,tools,cache,'kernel',pieces,report,cold)
    rows=[p.relative_to(work).as_posix() for d in HALL for p in sorted((work/d).glob('*.txt'),key=lambda p:p.name)]
    rows+=['lamp/loops.txt','lamp/rows.txt']
    group(work,tools,cache,'hall',rows,report,cold)

def assemble(work,tools,report,console):
    start=time.monotonic()
    out=work.parent
    manifest='system.txt'
    image=out/('console.img' if console else 'made.iso')
    if console:
        manifest='test-console.list'
        (work/manifest).write_bytes((work/'system.txt').read_bytes().rstrip(b'\r\n')+b'\nfile new/settings/start tests/console/start\n')
    raw=invoke([tools/'humboldt/humboldt.exe','run','build.txt',manifest,'--read','.','--allow','programs','--allow','log','--memory','1800000000','--steps','1000000000000','--output',image],work)
    (out/(image.stem+'.build.log')).write_bytes(raw)
    ensure(image.is_file() and image.stat().st_size>1048576 and image.stat().st_size%2048==0,'invalid image size')
    rec={'sha256':digest(image),'size':image.stat().st_size,'seconds':round(time.monotonic()-start,3)}
    from parcel import verify
    rec["catalogue"]=verify(image, work, manifest)
    report[image.name]=rec
    print(image.name,rec,flush=True)
    return image

def version(work):
    source=(work/'lib/version.txt').read_text(encoding='utf8')
    return re.search(r'data OS_VERSION\s*=\s*"(\d+\.\d+\.\d+)"',source)[1]

def options():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo',type=Path,default=BASE/'os')
    p.add_argument('--lab',type=Path,default=BASE/'lab')
    p.add_argument('--tools',type=Path,default=Path('E:/RookLab/upstream'))
    p.add_argument('--qemu',type=Path,default=os.environ.get('TAILORBIRD_QEMU'),
                   help='path to qemu-system-x86_64.exe, or set TAILORBIRD_QEMU')
    p.add_argument('--firmware',type=Path,default=os.environ.get('TAILORBIRD_FIRMWARE'),
                   help='UEFI firmware directory, or set TAILORBIRD_FIRMWARE')
    p.add_argument('--ref',default='HEAD')
    p.add_argument('--tree',action='store_true',help='read current tracked working files, including unstaged changes')
    p.add_argument('--name',required=True)
    p.add_argument('--cold',action='store_true',help='recompile even when there is a cache')
    p.add_argument('--mode',choices=['modules','desktop','console','both'],default='both')
    p.add_argument('--build-only',action='store_true')
    p.add_argument('--boot-run',help='reuse a completed, hash-verified image build from this lab')
    p.add_argument('--disk',choices=['virtio','ahci','nvme','usb'],default='virtio')
    p.add_argument('--ram',type=int,choices=[512,768,1024,1536,2048],default=1024)
    p.add_argument('--restart',action='store_true',help='require persistence after guest restart in one console overlay')
    p.add_argument('--appearance',action='store_true',help='exercise Super+B, theme change, preview, wake')
    p.add_argument('--profiles',action='store_true',help='exercise synthetic local profile on supported desktop installations')
    p.add_argument('--match',action='store_true',help='require the resulting model-free ISO to equal the tracked artifact')
    return p.parse_args()

def main():
    a=options()
    lab=a.lab.resolve()
    ensure(lab.drive.upper()=='E:' and not lab.is_relative_to(a.repo.resolve()),'the lab must be on E: outside the source tree')
    ensure(re.fullmatch('[a-zA-Z0-9_-]{1,48}',a.name),'choose a short unique run name')
    ensure(not a.appearance or (a.mode in ('desktop', 'both') and not a.build_only), '--appearance needs a desktop boot')
    ensure(not a.profiles or (a.mode in ('desktop', 'both') and not a.build_only), '--profiles needs a desktop boot')
    ensure(not a.restart or (a.mode in ('console', 'both') and not a.build_only), '--restart needs a console boot')
    ensure(not a.boot_run or a.ref=='HEAD','--boot-run already identifies the source build')
    ensure(not a.match or a.mode in ('both','desktop'),'--match requires desktop')
    if not a.build_only and a.mode != 'modules':
        ensure(a.qemu and a.qemu.is_file(), 'supply --qemu or TAILORBIRD_QEMU')
        ensure(a.firmware and a.firmware.is_dir(), 'supply --firmware or TAILORBIRD_FIRMWARE')
        for file in ('edk2-x86_64-code.fd', 'edk2-i386-vars.fd'):
            ensure((a.firmware / file).is_file(), 'missing firmware ' + file)
    out=lab/'runs'/a.name
    out.mkdir(parents=True)
    work=out/'source';work.mkdir()
    cache=lab/'cache';cache.mkdir(exist_ok=True)
    tmp=out/'tmp';tmp.mkdir()
    os.environ.update(TMP=str(tmp),TEMP=str(tmp),TMPDIR=str(tmp),PYTHONDONTWRITEBYTECODE='1',GIT_TERMINAL_PROMPT='0')
    tempfile.tempdir=str(tmp)
    report={'start_utc':utc(),'mode':a.mode,'success':False}
    start=time.monotonic()
    try:
        sys.path.insert(0,str(Path(__file__).resolve().parent))
        from guest import boot
        report['_output']=str(out)
        if a.boot_run:
            ensure(re.fullmatch('[a-zA-Z0-9_-]{1,48}',a.boot_run) and not a.match and not a.tree and not a.cold and not a.build_only and a.mode!='modules','choose only existing build and boot options')
            old=lab/'runs'/a.boot_run
            earlier=json.loads((old/'report.json').read_text())
            ensure(earlier['success'],'base run incomplete')
            report['input']=earlier['input']
            report['boot_run']=a.boot_run
            report['version']=earlier.get('version') or version(old/'source')
            for variant in ('desktop','console'):
                if a.mode not in ('both',variant):continue
                image=old/('console.img' if variant=='console' else 'made.iso')
                ensure(earlier[image.name]['sha256']==digest(image),'rebuild changed image')
                report[image.name]=earlier[image.name]
                boot(a,image,report,variant=='console')
            report['success']=True
            return
        repo=a.repo.resolve()
        report['input']=snapshot(repo,a.ref,work,a.tree)
        report['version']=version(work)
        print(report['input'],flush=True)
        emit(out/'report.json',report)
        compile_modules(work,a.tools.resolve(),cache,report,a.cold)
        emit(out/'report.json',report)
        for variant in ['desktop','console']:
            if a.mode not in ('both',variant):continue
            console=variant=='console'
            image=assemble(work,a.tools.resolve(),report,console)
            if not console and a.match:
                expected=digest(repo/'tailorbird.iso') if a.tree else sha(git(repo,'show',report['input']['base']+':tailorbird.iso'))
                report['tracked_sha256']=expected
                ensure(digest(image)==expected,'built image differs from tracked ISO')
            emit(out/'report.json',report)
            if not a.build_only:
                boot(a,image,report,console)
        report['success']=True
    except Exception as exc:
        report['error']=str(exc)
        raise
    finally:
        report.pop('_output',None)
        report.update(finish_utc=utc(),elapsed_seconds=round(time.monotonic()-start,3))
        emit(out/'report.json',report)
        print('Evidence:',out,flush=True)

if __name__=='__main__':main()

