"""Stock Tailorbird 2.0.0 terminal HTTPS GET to an isolated FAT overlay, never executed."""
from contextlib import ExitStack
from datetime import datetime,timezone
import argparse
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import time

ROOT=Path(__file__).resolve().parent
CHECKOUT=ROOT.parents[3]
sys.path.insert(0,str(CHECKOUT/'acr/2.0/Primary/lab'))
from guest import Guest,listen,ensure,digest

PIN='c93619dda8752b6dc73356e0621f72eb861a9380'
ISO='2d6bcd9a27c32465bdbe784df5d83e50ee66361aee47a7dd69b2b25cb67d81a8'
HOST='raw.githubusercontent.com'
PREFIX='/KirtusJ/Tailorbird-OS/'+PIN+'/store/'
FILES={'INDEX.TXT':'index.json','MANIFEST.TXT':'tally/package.json','MAIN.TXT':'tally/main.txt','APP.ICO':'tally/app.icon'}
UTC=lambda:datetime.now(timezone.utc).isoformat()
def identity(b):return dict(size=len(b),sha256=hashlib.sha256(b).hexdigest())

def fat(path):
    data=bytearray(2880*512)
    data[:11]=b'\xeb\x3c\x90'+b'TBTRIAL '
    struct.pack_into('<HBHBHHBHHH',data,11,512,1,1,2,224,2880,240,9,18,2)
    data[38]=0x29
    data[43:62]=b'REPLAY     FAT12   '
    data[510:512]=b'\x55\xaa'
    for sector in (1,10):data[sector*512:sector*512+3]=b'\xf0\xff\xff'
    for i,key in enumerate(FILES):
        name,ext=key.split('.')
        offset=19*512+i*32
        data[offset:offset+12]=name.ljust(8).encode()+ext.ljust(3).encode()+b'\x20'
    ensure(len(data)==1474560,'wrong FAT length')
    with path.open('xb') as fp:fp.write(data)

def readback(path):
    raw=path.read_bytes()
    ensure(len(raw)==1474560 and raw[510:512]==b'\x55\xaa','wrong geometry')
    first=raw[512:10*512]
    ensure(first==raw[10*512:19*512],'FAT mirrors differ')
    used=set()
    found={}
    for j in range(224):
        at=19*512+j*32
        if not raw[at]:break
        if raw[at]==229 or raw[at+11]&24:continue
        key=raw[at:at+8].decode().strip()+'.'+raw[at+8:at+11].decode().strip()
        ensure(key in FILES and key not in found,'unexpected directory entry')
        n,size=struct.unpack_from('<HI',raw,at+26)
        b=bytearray()
        while size>len(b):
            ensure(2<=n<2849 and n not in used,'broken FAT chain')
            used.add(n)
            pos=(33+n-2)*512
            b.extend(raw[pos:pos+512])
            v=struct.unpack_from('<H',first,n*3//2)[0]
            n=(v>>(4 if n&1 else 0))&4095
        ensure(n>=4088 or (not size and n==0),'incorrect FAT chain tail')
        found[key]=bytes(b[:size])
    return found

class Trial(Guest):
    def __init__(self,stack,out,report,iso,media,nat):
        self.folder,self.role,self.record=out,'guest',report
        self.started=time.monotonic()
        self.data=bytearray()
        monitor=listen(stack)
        wire=listen(stack)
        fw=Path(os.environ['TAILORBIRD_FIRMWARE']).resolve()
        bios=fw/'edk2-x86_64-code.fd'
        init=fw/'edk2-i386-vars.fd'
        vars=out/'factory-vars.fd'
        shutil.copyfile(init,vars)
        self.record.update(checks=[],ram_mib=768,firmware=digest(bios),nic='virtio-net-pci')
        self.raw=stack.enter_context((out/'guest.serial').open('wb'))
        err=stack.enter_context((out/'guest.qemu.log').open('wb'))
        cmd=[Path(os.environ['TAILORBIRD_QEMU']).resolve(),'-L',fw,'-machine','q35','-cpu','max','-accel','tcg','-m','768','-smp','2',
             '-display','none','-vga','std','-no-reboot','-monitor','none','-S',
             '-netdev',nat,'-device','virtio-net-pci,netdev=n,romfile=',
             '-qmp','tcp:127.0.0.1:'+str(monitor.getsockname()[1]),'-serial','tcp:127.0.0.1:'+str(wire.getsockname()[1]),
             '-drive',f'if=pflash,format=raw,readonly=on,file={bios}',
             '-drive',f'if=pflash,format=raw,file={vars}',
             '-drive',f'file={iso},format=raw,if=none,id=source,snapshot=on',
             '-device','virtio-blk-pci,drive=source,bootindex=0',
             '-drive',f'file={media},format=raw,if=none,id=media,snapshot=on',
             '-device','virtio-blk-pci,drive=media']
        self.p=subprocess.Popen(cmd,cwd=out,stdin=subprocess.DEVNULL,stdout=err,stderr=err,creationflags=subprocess.CREATE_NO_WINDOW)
        stack.callback(self.stop)
        self.serial=stack.enter_context(wire.accept()[0])
        self.mon=stack.enter_context(monitor.accept()[0])
        wire.close();monitor.close()
        self.serial.settimeout(.3)
        self.mon.settimeout(25)
        self.reader=stack.enter_context(self.mon.makefile('rb'))
        self.record['qemu']=json.loads(self.reader.readline())['QMP']['version']['qemu']
        self.control('qmp_capabilities')
        drives={x['device']:x['inserted'] for x in self.control('query-block') if x.get('device') in ('source','media')}
        for d,path in [('source',iso),('media',media)]:
            b=drives[d]
            ensure(b['drv']=='qcow2' and not b['ro'],'expected writable snapshot')
            src=b['image']['backing-image']
            ensure(src['format']=='raw' and Path(src['filename']).resolve()==path.resolve(),'wrong layer')
        self.node=drives['media']['node-name']
        self.record['checks'].append('both guest disks are QMP-confirmed snapshots')
        self.control('cont')
        self.wait('UEFI boot',r'The gate is open\.',0)
        self.wait('root disk',r'^disk 0: virtio disk, 97 MiB',0)
        self.wait('result disk',r'^disk 1: virtio disk, 1 MiB',0)
        self.wait('desktop ready',r'^ready after [0-9]+ ms',0)
        time.sleep(2)
        self.keys('meta_l','t')
        time.sleep(2)

    def line(self,s):
        normal={' ':'spc','/':'slash','.':'dot','-':'minus'}
        for c in s:
            shift=c.isupper() or c==':'
            k='semicolon' if c==':' else normal.get(c,c.lower())
            inputs=(['shift'] if shift else [])+[k]
            self.control('send-key',keys=[dict(type='qcode',data=i) for i in inputs],**{'hold-time':32})
            time.sleep(.078)
        self.keys('ret')
        time.sleep(.7)

    def writes(self):
        return next(x['stats']['wr_operations'] for x in self.control('query-blockstats') if x.get('device')=='media')

    def export(self,label):
        self.control('stop')
        path=self.folder/(label+'.img')
        with path.open('xb') as f:f.write(bytes(1474560))
        self.control('blockdev-add',driver='raw',file=dict(driver='file',filename=str(path)),**{'node-name':'result'})
        self.control('blockdev-backup',device=self.node,target='result',sync='full',**{'job-id':'backup','auto-dismiss':False})
        end=time.monotonic()+45
        while time.monotonic()<end:
            job=next((j for j in self.control('query-jobs') if j['id']=='backup'),None)
            ensure(job,'missing QMP backup task')
            if job['status']=='concluded':
                ensure(not job.get('error'),'QMP backup error')
                break
            time.sleep(.1)
        else:raise RuntimeError('QMP backup timeout')
        self.control('job-dismiss',id='backup')
        self.control('blockdev-del',**{'node-name':'result'})
        self.control('cont')
        return readback(path)

    def drain(self):
        self.serial.settimeout(.2)
        while True:
            try:data=self.serial.recv(16384)
            except TimeoutError:break
            if not data:break
            self.data.extend(data)
            self.raw.write(data)
            self.raw.flush()
            ensure(len(self.data)<2<<20,'excess serial volume')

    def terminal_get(self,i,key,url,expected):
        print('terminal get',key,flush=True)
        mark=self.writes()
        self.line('get '+url+' /disks/REPLAY/'+key)
        start=time.monotonic()
        end=start+66
        captured=False
        while time.monotonic()<end:
            if self.writes()>mark:break
            if time.monotonic()-start>6 and not captured:
                self.picture('pending-'+str(i)+'.png')
                captured=True
            time.sleep(.35)
        time.sleep(1.3)
        self.drain()
        self.picture('result-'+str(i)+'.png')
        result=self.export('export-'+str(i))
        got=result.get(key,b'')
        row=dict(path=FILES[key],expected=identity(expected),received=identity(got),
                 equal=got==expected,writes=self.writes()-mark,seconds=round(time.monotonic()-start,1))
        self.record.setdefault('downloads',[]).append(row)
        print(key,row['received'],row['equal'],flush=True)
        return got==expected

def public(path,expect):
    addresses=socket.getaddrinfo(HOST,443,socket.AF_INET,socket.SOCK_STREAM)
    ensure(addresses,'host DNS unavailable')
    c=http.client.HTTPSConnection(HOST,timeout=15)
    try:
        c.request('GET',PREFIX+path,headers={'User-Agent':'Tailorbird-QA-readback/1.0','Accept-Encoding':'identity'})
        suite=c.sock.cipher()[0]
        protocol=c.sock.version()
        r=c.getresponse(); b=r.read(65537)
        ensure(r.status==200 and b==expect,'public endpoint differs from pinned Git input')
        return dict(path=path,addresses=len(addresses),status=r.status,tls=protocol,suite=suite,**identity(b))
    finally:c.close()

def expected_inputs():
    blobs={k:subprocess.check_output(['git','-c','core.commitGraph=false','-C',CHECKOUT,'show',PIN+':store/'+p]) for k,p in FILES.items()}
    j=json.loads(blobs['INDEX.TXT'])
    manifest=next(e for e in j['packages'] if e['name']=='tally')
    ensure(manifest['package']==identity(blobs['MANIFEST.TXT']),'catalogue supplied wrong manifest identity')
    for f in json.loads(blobs['MANIFEST.TXT'])['files']:
        key=next(k for k,v in FILES.items() if v=='tally/'+f['path'])
        ensure(identity(blobs[key])==dict(size=f['size'],sha256=f['sha256']),'package mismatch')
    return blobs

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('name')
    a=parser.parse_args()
    scratch=Path(os.environ['TAILORBIRD_TRIALS']).resolve(strict=True)
    ensure(scratch.is_dir() and scratch.drive.upper()=='E:','set TAILORBIRD_TRIALS to an E: scratch folder')
    ensure(re.fullmatch('[a-z0-9_-]{1,32}',a.name),'invalid run')
    out=scratch/a.name
    out.mkdir()
    os.environ.update(TMP=str(out),TEMP=str(out),TMPDIR=str(out),PYTHONDONTWRITEBYTECODE='1')
    tempfile.tempdir=str(out)
    image=CHECKOUT/'tailorbird.iso'
    ensure(image.is_file() and digest(image)==ISO and image.resolve()==image,'unreviewed source')
    media=out/'blank.img'
    fat(media)
    original=digest(media)
    result={'utc':UTC(),'pin':PIN,'iso_sha256':ISO,'success':False,'host':[]}
    try:
        blobs=expected_inputs()
        base='https://'+HOST+PREFIX
        result['base']=base
        result['host'].append(public('index.json',blobs['INDEX.TXT']))
        with ExitStack() as stack:
            vm=Trial(stack,out,result,image,media,'user,id=n,ipv6=off')
            vm.line('net')
            vm.line('ls /disks')
            vm.picture('before.png')
            passed=True
            for i,(key,path) in enumerate(FILES.items()):
                if i:result['host'].append(public(path,blobs[key]))
                if not vm.terminal_get(i,key,base+path,blobs[key]):
                    passed=False
                    if i==0:break
            vm.drain()
            vm.control('quit')
            vm.p.wait(timeout=25)
            ensure(vm.p.returncode==0,'unexpected VM exit')
            result['success']=passed
    except Exception as exc:
        result['error']=str(exc)[:512]
        raise
    finally:
        result['iso_and_media_backing_unchanged']=digest(image)==ISO and digest(media)==original
        result['finished_utc']=UTC()
        (out/'report.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8',newline='\n')
        ensure(result['iso_and_media_backing_unchanged'],'backing image changed')
    if not result['success']:sys.exit('failed guest bytes verification')
if __name__=='__main__':main()
