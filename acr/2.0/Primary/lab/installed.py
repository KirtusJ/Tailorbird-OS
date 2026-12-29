"""End-to-end QEMU test for a real USB live boot and installed user profiles.

Only the name of a verified lab run is accepted. Virtual targets, snapshots,
UEFI variables, temporary files and observations are private to a fresh run.
No device path, credential or existing target can be supplied by the operator.
"""
import argparse
from contextlib import ExitStack,contextmanager
from datetime import datetime,timezone
import importlib.util
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import struct
import sys
import tempfile
import time

sys.path.insert(0,str(Path(__file__).resolve().parent))
from guest import Guest,listen,ensure,digest

SIZE=192<<20
LAB=Path('E:/Tailorbird2/Primary/lab')
DANGER=r'(?im)^.*(?:gate is shut| stopped: (?!0\b|4[34]\b)|does not answer|kernel fault|page fault|panic|Private storage unavailable|session stopped).*$'

def utc():
    return datetime.now(timezone.utc).isoformat()

def require_local(path):
    path=path.resolve()
    ensure(path.drive.upper()=='E:' and path.is_relative_to(LAB.resolve()/'runs'), 'non-lab path')
    ensure(',' not in str(path), 'comma in path')
    return path

def new_disk(path):
    require_local(path)
    with path.open('xb') as f:
        block=bytes(4<<20)
        for _ in range(SIZE//len(block)):
            ensure(f.write(block)==len(block),'short write to virtual disk file')
    return path

def media_fixture(folder):
    # A disposable FAT12 volume with an 8.3 file, never a physical device.
    p=require_local(folder/'portable.img')
    data=bytearray(2880*512)
    data[:11]=b'\xeb\x3c\x90'+b'TBPROBE '
    struct.pack_into('<HBHBHHBHHH',data,11,512,1,1,2,224,2880,240,9,18,2)
    data[38]=0x29
    data[43:62]=b'PORTABLE   FAT12   '
    data[510:512]=b'\x55\xaa'
    for sector in (1,10):
        data[sector*512:sector*512+5]=b'\xf0\xff\xff\xff\x0f'
    at=19*512
    data[at:at+12]=b'PORTABLE   \x08'
    at+=32
    data[at:at+12]=b'NOTE    TXT\x20'
    note=b'test file on removable media\n'
    struct.pack_into('<HI',data,at+26,2,len(note))
    data[33*512:33*512+len(note)]=note
    ensure(len(data)==2880*512,'FAT fixture length')
    with p.open('xb') as f:
        ensure(f.write(data)==len(data),'short removable media fixture')
    return p

def read_helper(src,valid):
    ensure(digest(src) in valid, 'review updated helper '+src.name+' before use')
    resource=importlib.util.spec_from_file_location('reader',src)
    mod=importlib.util.module_from_spec(resource)
    resource.loader.exec_module(mod)
    return mod

class Installed(Guest):
    def __init__(self,stack,args,folder,target,role,record,live=None):
        self.folder,self.role,self.record=folder,role,record
        self.data=bytearray()
        self.started=time.monotonic()
        monitor=listen(stack)
        wire=listen(stack)
        fw=args.firmware.resolve()
        bios=fw/'edk2-x86_64-code.fd'
        init=fw/'edk2-i386-vars.fd'
        n=folder/(role+'.vars.fd')
        shutil.copyfile(init,n)
        self.record.update(checks=[],snapshot=True,network_device=False,ram_mib=896,
                           uefi_code=digest(bios),uefi_vars=digest(init),
                           source_attached=live is not None,target_bytes=SIZE)
        self.raw=stack.enter_context((folder/(role+'.serial')).open('wb'))
        err=stack.enter_context((folder/(role+'.qemu.log')).open('wb'))
        bases={'target':require_local(target)}
        cmd=[args.qemu.resolve(),'-L',fw,'-machine','q35','-cpu','max','-accel','tcg','-m','896','-smp','2',
             '-display','none','-vga','std','-nic','none','-no-shutdown','-no-reboot','-monitor','none','-S',
             '-qmp','tcp:127.0.0.1:'+str(monitor.getsockname()[1]),'-serial','tcp:127.0.0.1:'+str(wire.getsockname()[1]),
             '-drive',f'if=pflash,format=raw,readonly=on,file={bios}',
             '-drive',f'if=pflash,format=raw,file={n}']
        if args.external and role=='owner':
            self.fixture=bases['portable']=media_fixture(folder)
            self.before=digest(self.fixture)
            cmd+=['-device','qemu-xhci,id=media','-drive',
                  f'file={self.fixture},format=raw,if=none,id=portable,snapshot=on']
        if live:
            bases['source']=require_local(live)
            cmd+=['-drive',f'file={live},format=raw,if=none,id=source,snapshot=on',
                  '-device','qemu-xhci,id=usb','-device','usb-storage,drive=source,bus=usb.0,bootindex=0']
        cmd+=['-drive',f'file={target},format=raw,if=none,id=target,snapshot=on',
              '-device','virtio-blk-pci,drive=target,bootindex='+('1' if live else '0')]
        self.p=subprocess.Popen(cmd,cwd=folder,stdin=subprocess.DEVNULL,stdout=err,stderr=err,creationflags=subprocess.CREATE_NO_WINDOW)
        stack.callback(self.stop)
        self.serial=stack.enter_context(wire.accept()[0])
        self.mon=stack.enter_context(monitor.accept()[0])
        wire.close()
        monitor.close()
        self.serial.settimeout(.3)
        self.mon.settimeout(25)
        self.reader=stack.enter_context(self.mon.makefile('rb'))
        self.record['qemu']=json.loads(self.reader.readline())['QMP']['version']['qemu']
        self.control('qmp_capabilities')
        blocks={x['device']:x['inserted'] for x in self.control('query-block') if x.get('device') in ('source','target','portable')}
        ensure(set(blocks)==set(bases),'unexpected attachment')
        for name,path in bases.items():
            b=blocks[name]
            ensure(b['drv']=='qcow2' and not b['ro'],'must be a writable overlay')
            parent=b['image']['backing-image']
            ensure(parent['format']=='raw' and Path(parent['filename']).resolve()==path.resolve(),'overlay backing differs')
        self.target_node=blocks['target']['node-name']
        if live:self.live_node=blocks['source']['node-name']
        self.record['checks'].append('QMP confirmed all virtual disks are snapshots')
        self.control('cont')
        self.wait('UEFI handoff',r'The gate is open\.',0)
        self.id=self.wait('virtual target detected',r'^disk ([0-9]+): virtio disk, 192 MiB',0).group(1)
        self.record['target_id']=self.id
        if live:
            self.wait('USB source visible',r'^disk [0-9]+: .*USB.*MiB',0)
            ensure(b'USB HARDDRIVE' in self.data.split(b'The gate is open.')[0], 'UEFI did not boot from USB')
            self.wait('live desktop',r'^ready after [0-9]+ ms',0)
            ensure(b'Account prompt' not in self.data,'unexpected profile prompt in live session')
        else:
            ensure(b'USB HARDDRIVE' not in self.data,'source still attached')
            self.record['checks'].append('cold boot with installation media absent')

    def keys(self,*codes):
        self.control('send-key',keys=[{'type':'qcode','data':c} for c in codes], **{'hold-time':47})
        time.sleep(.12)

    def line(self,value):
        mapping={' ':'spc','/':'slash','.':'dot','-':'minus'}
        ensure(re.fullmatch('[a-z0-9 ./-]+',value), 'lab text outside keyboard repertoire')
        for c in value:self.keys(mapping.get(c,c))
        self.keys('ret')
        time.sleep(.48)

    def launch(self,name):
        self.keys('meta_l')
        time.sleep(.7)
        self.line(name)
        time.sleep(1.5)

    def shot(self,name,minimum=4000):
        self.picture(self.role+'-'+name+'.png',minimum)

    def writes(self,label):
        transfers={row['device']:row['stats']['wr_operations'] for row in self.control('query-blockstats')
                   if row.get('device') in ('target','source')}
        ensure('target' in transfers,'target counters unavailable')
        self.record.setdefault('writes',{})[label]=transfers
        print(self.role,label,transfers,flush=True)
        return transfers['target']

    def export(self,name,live=None):
        # Copy guest-visible bytes out of an overlay after pausing. The fresh
        # raw destination is an unattached block node and cannot be booted here.
        if self.control('query-status')['running']:self.control('stop')
        out=require_local(self.folder/(name+'.img'))
        size=live.stat().st_size if live else SIZE
        with out.open('xb') as f:f.truncate(size)
        self.control('blockdev-add',driver='raw',file={'driver':'file','filename':str(out)},
                     **{'node-name':'exported'})
        self.control('blockdev-backup',device=(self.live_node if live else self.target_node),target='exported',sync='full',
                     **{'job-id':'copyjob','auto-dismiss':False})
        end=time.monotonic()+130
        while time.monotonic()<end:
            job=next((j for j in self.control('query-jobs') if j['id']=='copyjob'),None)
            ensure(job,'missing export job')
            if job['status']=='concluded':
                ensure(not job.get('error'),str(job.get('error')))
                break
            time.sleep(.13)
        else:raise RuntimeError('virtual disk export timed out')
        self.control('job-dismiss',id='copyjob')
        self.control('blockdev-del',**{'node-name':'exported'})
        self.record['live_export_sha256' if live else 'export_sha256']=digest(out)
        self.record['checks'].append('exported stopped snapshot to fresh local file')
        return out

    def removable(self):
        at=len(self.data)
        self.control('device_add',driver='usb-storage',drive='portable',bus='media.0',id='plugged')
        self.wait('USB controller saw the new device',r'^usb: .*USB HARDDRIVE',at,60)
        # Files requests VOLUMES, which drives DISKS and enumerates a hotplug.
        # The raw USB announcement alone does not prove a disk was accepted.
        self.keys('meta_l','e')
        time.sleep(2)
        self.keys('ctrl','d')
        self.wait('removable disk detected after sign-in',r'^disk [0-9]+: .*USB.*MiB',at,60)
        time.sleep(1.5)
        self.keys('pgdn')
        time.sleep(.7)
        self.shot('portable')
        self.keys('ctrl','e')
        time.sleep(2.5)
        self.shot('ejected')
        ensure(self.record[self.role+'-portable.png']['sha256']!=self.record[self.role+'-ejected.png']['sha256'],
               'no visible response to eject shortcut')
        self.record['checks'].append('captured USB volume and response to Ctrl+E for visual inspection')
        ensure(digest(self.fixture)==self.before,'portable backing image changed')
        self.keys('meta_l','t')
        time.sleep(1.7)

    def leave(self):
        self.control('quit')
        self.p.wait(timeout=20)
        ensure(self.p.returncode==0,'QEMU error on exit')

    def drain(self,duration=.8):
        end=time.monotonic()+duration
        while time.monotonic()<end:
            try:chunk=self.serial.recv(16384)
            except TimeoutError:continue
            if not chunk:break
            self.data.extend(chunk)
            self.raw.write(chunk)
            self.raw.flush()
            ensure(len(self.data)<8*1024*1024,'unexpected serial volume')

    def shutdown(self):
        self.line('off')
        end=time.monotonic()+65
        while time.monotonic()<end:
            status=self.control('query-status')['status']
            if status=='shutdown':break
            time.sleep(.4)
        else:raise RuntimeError('no guest power off')
        self.record['checks'].append('guest power off')

@contextmanager
def boot(args,out,report,role,target,live=None):
    hashes={p:digest(p) for p in (target,live) if p}
    rec=report[role]={}
    try:
        with ExitStack() as stack:
            vm=Installed(stack,args,out,target,role,rec,live)
            try:
                yield vm
                vm.drain()
                ensure(not re.search(DANGER,bytes(vm.data).decode('utf8','replace')),'unexpected guest failure')
                vm.leave()
            except Exception:
                if vm.p.poll() is None:
                    try:vm.shot('failure',500)
                    except Exception:pass
                raise
    finally:
        rec['base_images_unchanged']=all(digest(p)==h for p,h in hashes.items())
        ensure(rec['base_images_unchanged'],'base image changed')

def install(args,out,report,source):
    blank=new_disk(out/'empty.img')
    with boot(args,out,report,'install',blank,source) as vm:
        ensure(vm.writes('live')==0,'unrequested target writes at live boot')
        # A writable live USB initializes its own shelf in the background.
        # Record that activity before opening the installer rather than
        # attributing the first background writes to a later confirmation.
        previous=vm.record['writes']['live']['source']
        quiet=0
        for i in range(36):
            time.sleep(2)
            label='background-'+str(i+1)
            ensure(vm.writes(label)==0,'target changed before opening installer')
            current=vm.record['writes'][label]['source']
            quiet=quiet+1 if previous==current else 0
            previous=current
            if quiet>=6:break
        ensure(quiet>=6,'live USB did not finish background initialization')
        ensure(vm.writes('settled')==0,'target changed while idle')
        vm.launch('install tail')
        vm.wait('installer opened',r'Installer ready',0,45)
        ensure(vm.writes('opened')==0,'target changed on open')
        vm.shot('choices')
        for cancel in (True,False):
            at=len(vm.data)
            vm.keys('down')
            vm.keys('ret')
            vm.wait('correct target selected','Installer review disk '+vm.id,at,20)
            if cancel:
                vm.shot('review')
                vm.line('install '+str(1-int(vm.id)))
                vm.wait('wrong confirmation rejected','Installer confirmation mismatch',at,20)
                vm.keys('esc')
                vm.wait('cancellation observed','Installer cancelled',at,20)
            ensure(vm.writes('cancel' if cancel else 'review')==0,'premature target write')
        vm.line('install '+vm.id)
        vm.wait('installer readback complete',r'Installer (?:verified disk [0-9]+|stopped\..+)',at,280)
        ensure(('Installer verified disk '+vm.id).encode() in vm.data[at:],'installation failed')
        ensure(vm.writes('installed')>0,'no writes to confirmed target')
        # A writable live session has its own file store. Check the actual
        # source overlay, including both GPTs and all EFI and boot bytes.
        counts=vm.record['writes']
        vm.record['live_writes_during_review']=counts['review']['source']-counts['opened']['source']
        ensure(counts['review']['source']==counts['installed']['source'],
               'live USB writes changed during confirmed installation')
        time.sleep(1)
        vm.shot('done')
        disk=vm.export('installed')
        copy=vm.export('live-after',source)
        with source.open('rb') as a,copy.open('rb') as b:
            a.seek(512+72)
            pos=struct.unpack('<Q',a.read(8))[0]*512
            a.seek(pos+128)
            entry=a.read(128)
            lo,hi=struct.unpack_from('<QQ',entry,32)
            ensure(entry[56:].decode('utf-16-le').rstrip(chr(0))=='Tailorbird'
                   and (lo,hi)==(133120,198655),'unexpected 2.0.0 shelf extent')
            a.seek(0)
            changed=[]
            for start in range(0,source.stat().st_size,1<<20):
                before,after=a.read(1<<20),b.read(1<<20)
                if before==after:continue
                for off in range(0,len(before),512):
                    if before[off:off+512]!=after[off:off+512]:
                        sector=(start+off)//512
                        ensure(lo<=sector<=hi,'writable live media changed outside the shelf')
                        changed.append(sector)
            vm.record['live_changed_sectors']={'count':len(changed),'first':min(changed,default=None),
                                              'last':max(changed,default=None),'shelf':[lo,hi]}
            vm.record['checks'].append('entire writable live overlay outside its shelf matches input ISO')
    reader=read_helper(source.parent/'source/tests/installer/judge.py',
                       {'25014d2fea4a03de18099cf498f85a2278773965dda423b093df72e30a410bd1',
                        '893b0a7e94b5e752ab9f1f1f920d77f95ef9e16f8ecdd009f6537efc93b19258'})
    reader.check(disk,reader.source_efi(source))
    report['install']['checks'].append('independent ISO, installed GPT, FAT and EFI comparison')
    return disk

def profiles(a,out,report,disk,source):
    # A newly generated credential belongs only to this VM and stays in memory.
    owner=secrets.token_hex(10)
    other=secrets.token_hex(10)
    wrong=secrets.token_hex(10)
    sample='letter'+secrets.token_hex(8)
    name='journal'+secrets.token_hex(4)+'.txt'
    value='maple'+secrets.token_hex(8)
    second='willow'+secrets.token_hex(4)+'.txt'
    planted=(name.encode(),sample.encode(),b'/packages/tally/')
    neighbor=(second.encode(),value.encode())
    media=read_helper(source.parent/'source/tests/profile_media.py',
                      {'ff6c4ea0f59132e0db6e945773cf68c8ade43a44bc33e049b5d8800a4e059ebb',
                       '6b2e2782861cc29eb421e3823204974b6deb419d6595e8e744cf0b60b9659b68'})
    with boot(a,out,report,'owner',disk) as vm:
        vm.wait('account setup ready','Account setup ready',0)
        vm.wait('setup prompt','Account prompt 0',0)
        ensure(b'ready after' not in vm.data,'desktop before setup')
        time.sleep(.8)
        vm.shot('welcome')
        vm.line('robin')
        vm.line(owner)
        vm.line(owner)
        vm.wait('private files opened','Private files opened',0,270)
        vm.wait('desktop ready','ready after',0,100)
        time.sleep(1.6)
        vm.picture('desktop.png')
        at=len(vm.data)
        vm.keys('ctrl','alt','l')
        vm.wait('desktop locked','Desktop locked',at)
        time.sleep(.7)
        vm.shot('locked')
        vm.line(wrong)
        vm.drain(1.8)
        ensure(b'Desktop unlocked' not in vm.data[at:],'unexpected wake after incorrect input')
        vm.shot('refused')
        vm.record['checks'].append('no unlock after wrong input')
        vm.line(owner)
        vm.wait('correct input resumed desktop','Desktop unlocked',at,60)
        time.sleep(.8)
        vm.shot('resumed')
        vm.appearance_checks()
        vm.keys('meta_l','t')
        time.sleep(2)
        vm.line('write /notes/'+name+' '+sample)
        vm.line('cat /notes/'+name)
        vm.line('tailorbird system check')
        vm.shot('terminal')
        vm.line('shop install tally')
        time.sleep(4)
        vm.line('shop list')
        time.sleep(1)
        vm.shot('shop')
        if a.external:vm.removable()
        vm.shutdown()
        enrolled=vm.export('enrolled')
        ensure(all(k.encode() not in vm.data for k in (wrong,owner)),'unexpected credential in console')
    verification=media.check(enrolled,0,owner.encode(),planted,neighbor)
    report['owner']['private_readback']=verification
    report['owner']['checks'].append('private note, name and Tally package found in authenticated files, markers absent from raw image')
    print('owner verification',verification,flush=True)
    with boot(a,out,report,'reopen',enrolled) as vm:
        vm.wait('existing account prompt','Account prompt 1',0)
        ensure(b'ready after' not in vm.data,'desktop before authentication')
        time.sleep(.9)
        vm.shot('signin')
        vm.line(wrong)
        vm.wait('failed sign-in returned to prompt','Account prompt 2',0,230)
        ensure(b'Private files opened' not in vm.data,'profile opened after wrong input')
        vm.shot('retry')
        time.sleep(1.3)
        vm.line(owner)
        vm.wait('cold login opened private files','Private files opened',0,230)
        vm.wait('desktop ready','ready after',0)
        time.sleep(2)
        vm.keys('meta_l','t')
        time.sleep(1.6)
        vm.line('cat /notes/'+name)
        vm.line('shop list')
        time.sleep(1.5)
        vm.shot('readback')
        vm.line('shop open tally')
        time.sleep(3)
        vm.shot('tally')
        vm.keys('spc')
        time.sleep(1)
        vm.shot('count')
        vm.drain()
        ensure(all(k.encode() not in vm.data for k in (wrong,owner)),'unexpected credential in console')
    if not a.second_user:return
    with boot(a,out,report,'second',enrolled) as vm:
        vm.wait('existing account prompt','Account prompt 1',0)
        time.sleep(.8)
        vm.keys('f2')
        vm.wait('request owner approval','Account prompt 5',0,45)
        at=len(vm.data)
        vm.line(wrong)
        vm.wait('owner approval refused','Account prompt 5',at,200)
        ensure(b'Account prompt 4' not in vm.data,'unexpected owner bypass')
        time.sleep(1.2)
        vm.line(owner)
        vm.wait('new profile form','Account prompt 4',at,200)
        time.sleep(.7)
        vm.line('sparrow')
        vm.line(other)
        vm.line(other)
        vm.wait('second private profile opened','Private files opened',0,240)
        vm.wait('desktop ready','ready after',0)
        time.sleep(2)
        vm.keys('meta_l','t')
        time.sleep(1.8)
        vm.line('cat /notes/'+name)
        vm.line('shop list')
        vm.line('write /notes/'+second+' '+value)
        vm.line('cat /notes/'+second)
        time.sleep(.7)
        vm.shot('separate')
        vm.shutdown()
        two=vm.export('neighbors')
        ensure(all(k.encode() not in vm.data for k in (wrong,owner,other)),'unexpected credential in console')
    both=[media.check(two,0,owner.encode(),planted,neighbor),
          media.check(two,1,other.encode(),neighbor,planted)]
    report['second']['private_readback']=both
    report['second']['checks'].append('distinct notes, only owner has Tally installation')
    print('independent profiles',both,flush=True)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--boot-run',required=True)
    parser.add_argument('--name',required=True)
    parser.add_argument('--install-only',action='store_true')
    parser.add_argument('--qemu',type=Path,default=os.environ.get('TAILORBIRD_QEMU'))
    parser.add_argument('--firmware',type=Path,default=os.environ.get('TAILORBIRD_FIRMWARE'))
    parser.add_argument('--external',action='store_true',help='hotplug a virtual FAT12 volume after setup')
    parser.add_argument('--second-user',action='store_true')
    parser.add_argument('--resume-setup',help='use the verified fresh install from this earlier run')
    a=parser.parse_args()
    ensure(a.qemu and a.firmware,'set TAILORBIRD_QEMU and TAILORBIRD_FIRMWARE')
    ensure(all(re.fullmatch('[a-zA-Z0-9_-]{1,48}',n) for n in (a.name,a.boot_run)),'invalid name')
    source=require_local(LAB/'runs'/a.boot_run/'made.iso')
    earlier=json.loads((source.parent/'report.json').read_text())
    ensure(earlier['success'] and source.stat().st_size<=257<<20 and earlier['made.iso']['sha256']==digest(source),'invalid source image')
    out=require_local(LAB/'runs'/a.name)
    out.mkdir()
    tmp=out/'tmp'
    tmp.mkdir()
    os.environ.update(TMP=str(tmp),TEMP=str(tmp),TMPDIR=str(tmp),PYTHONDONTWRITEBYTECODE='1')
    tempfile.tempdir=str(tmp)
    report={'start_utc':utc(),'success':False,'input':earlier['input'],'boot_run':a.boot_run,
            'sha256':digest(source),'version':earlier['version'],'install_only':a.install_only}
    start=time.monotonic()
    try:
        if a.resume_setup:
            ensure(not a.install_only and re.fullmatch('[a-zA-Z0-9_-]{1,48}',a.resume_setup),'invalid install run')
            base=require_local(LAB/'runs'/a.resume_setup)
            prior=json.loads((base/'report.json').read_text())
            disk=require_local(base/'installed.img')
            ensure(prior['success'] and prior['boot_run']==a.boot_run and prior['sha256']==report['sha256']
                   and digest(disk)==prior['install']['export_sha256'],'unverified installation')
            report['resumed_from']=a.resume_setup
            report['install']=prior['install']
        else:
            disk=install(a,out,report,source)
        if not a.install_only:profiles(a,out,report,disk,source)
        report['success']=True
    except Exception as error:
        report['error']=str(error)
        raise
    finally:
        report['elapsed_seconds']=round(time.monotonic()-start,2)
        report['finish_utc']=utc()
        (out/'report.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n',encoding='utf8',newline='\n')
        print('Evidence',out,flush=True)

if __name__=='__main__':main()
