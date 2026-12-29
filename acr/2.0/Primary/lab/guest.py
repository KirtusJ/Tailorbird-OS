"""QEMU guest controller for Tailorbird. Transport is host loopback, guest has no NIC."""
import contextlib
import hashlib
import json
from pathlib import Path
import re
import shutil
import socket
import struct
import subprocess
import time

def ensure(ok,why):
    if not ok:raise RuntimeError(why)

def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def listen(stack):
    listener=stack.enter_context(socket.socket())
    listener.bind(('127.0.0.1',0))
    listener.listen(1)
    listener.settimeout(30)
    return listener

class Guest:
    def __init__(self,stack,args,folder,image,role,record):
        self.folder,self.role,self.record=folder,role,record
        self.record.update({'snapshot':True,'network_device':False,'cpu':'max','cores':2,
                            'ram_mib':args.ram,'disk':args.disk,'accel':'tcg','checks':[]})
        self.data=bytearray()
        self.started=time.monotonic()
        monitor=listen(stack);wire=listen(stack)
        n=folder/(role+'.vars.fd')
        fw=args.firmware.resolve()
        bios=fw/'edk2-x86_64-code.fd'; init=fw/'edk2-i386-vars.fd'
        self.record.update({'uefi_code':digest(bios),'uefi_vars':digest(init)})
        ensure(all(',' not in str(path) for path in (image,n,bios)), 'avoid commas in QEMU disk paths')
        shutil.copyfile(init,n)
        self.raw=stack.enter_context((folder/(role+'.serial')).open('wb'))
        err=stack.enter_context((folder/(role+'.qemu.log')).open('wb'))
        devices={'virtio':['-device','virtio-blk-pci,drive=d0,bootindex=0'],
                 'usb':['-device','qemu-xhci,id=x','-device','usb-storage,bus=x.0,drive=d0,bootindex=0'],
                 'nvme':['-device','nvme,serial=1,drive=d0,bootindex=0'],
                 'ahci':['-device','ahci,id=a0','-device','ide-hd,bus=a0.0,drive=d0,bootindex=0']}
        cmd=[args.qemu.resolve(),'-L',fw,'-machine','q35','-cpu','max','-accel','tcg','-m',str(args.ram),'-smp','2',
             '-display','none','-vga','std','-nic','none','-no-reboot','-monitor','none','-S',
             '-qmp','tcp:127.0.0.1:'+str(monitor.getsockname()[1]),'-serial','tcp:127.0.0.1:'+str(wire.getsockname()[1]),
             '-drive',f'if=pflash,format=raw,readonly=on,file={bios}',
             '-drive',f'if=pflash,format=raw,file={n}',
             '-drive',f'file={image},format=raw,if=none,id=d0,snapshot=on',*devices[args.disk]]
        self.p=subprocess.Popen(cmd,cwd=folder,stdin=subprocess.DEVNULL,stdout=err,stderr=err,creationflags=subprocess.CREATE_NO_WINDOW)
        stack.callback(self.stop)
        self.serial=stack.enter_context(wire.accept()[0])
        self.mon=stack.enter_context(monitor.accept()[0])
        monitor.close();wire.close()
        self.serial.settimeout(.3); self.mon.settimeout(25)
        self.reader=stack.enter_context(self.mon.makefile('rb'))
        self.record['qemu']=json.loads(self.reader.readline())['QMP']['version']['qemu']
        self.control('qmp_capabilities')
        self.control('cont')
        self.wait('UEFI handoff',r'The gate is open\.',0)

    def stop(self):
        if self.p.poll() is None:
            self.p.terminate()
            try:self.p.wait(timeout=7)
            except subprocess.TimeoutExpired:self.p.kill();self.p.wait(timeout=7)
        self.record['seconds']=round(time.monotonic()-self.started,3)
        self.record['qemu_exit']=self.p.returncode

    def control(self,verb,**arguments):
        payload=json.dumps({'execute':verb,'arguments':arguments}).encode('ascii')+b'\r\n'
        self.mon.sendall(payload)
        while True:
            raw=self.reader.readline()
            ensure(raw,'missing QMP response for '+verb)
            answer=json.loads(raw)
            if 'event' in answer:continue
            ensure('return' in answer,'QMP '+verb+' failed '+str(answer))
            return answer['return']

    def picture(self,filename):
        path=self.folder/filename
        self.control('screendump',filename=filename,format='png')
        with path.open('rb') as f: header=f.read(24)
        ensure(header.startswith(b'\x89PNG\r\n\x1a\n'),'screenshot is not PNG')
        width,height=struct.unpack('>II',header[16:24])
        ensure(width>=640 and height>=480 and path.stat().st_size>4000,'unexpectedly small display output')
        self.record[filename]={'width':width,'height':height,'sha256':digest(path),'bytes':path.stat().st_size}

    def wait(self,label,pattern,at,timeout=110):
        end=time.monotonic()+timeout
        while time.monotonic()<end:
            text=self.data[at:].decode('utf8','replace').replace('\r','')
            seen=re.search(pattern,text,re.M)
            if seen:
                self.record['checks'].append(label)
                print(self.role,label,flush=True)
                return seen
            try:chunk=self.serial.recv(16384)
            except socket.timeout:
                if self.p.poll() is not None:break
                continue
            if not chunk:break
            self.raw.write(chunk);self.raw.flush()
            self.data.extend(chunk)
            ensure(len(self.data)<8*1024*1024,'unexpected serial volume')
        raise RuntimeError('missing '+label+'\n'+self.data[-840:].decode(errors='replace'))

    def send(self,line):
        self.serial.sendall(line.encode('ascii')+b'\r')

    def ask(self,line,pattern,label):
        at=len(self.data);self.send(line)
        return self.wait(label,r'^> '+re.escape(line)+r'\n[\s\S]*?'+pattern,at)

    def desktop(self):
        self.wait('desktop ready',r'(?m)^ready after [0-9]+ ms',0)
        time.sleep(2)
        self.picture('desktop.png')
        self.control('send-key',keys=[{'type':'qcode','data':'meta_l'}])
        time.sleep(1.5)
        self.picture('super.png')
        self.record['different_frames']=self.record['desktop.png']['sha256']!=self.record['super.png']['sha256']
        self.control('send-key',keys=[{'type':'qcode','data':'esc'}])
        time.sleep(1)
        self.control('quit')
        self.p.wait(timeout=25)
        ensure(self.p.returncode==0,'QEMU desktop did not close cleanly')

    def console(self,version):
        self.wait('console ready',r'console ready after [0-9]+ ms',0)
        self.ask('version',r'^Tailorbird OS '+re.escape(version)+r'\b','expected version')
        if version=='2.0.0':
            self.ask('system check',r'Tailorbird OS 2\.0\.0\b','Taylor system check')
        self.ask('read /notes/PrimaryProbe.txt',r'^! There is no such file\.','blank probe')
        self.ask('write /notes/PrimaryProbe.txt driftwood-41',r'^written\n','write')
        self.ask('read /notes/PrimaryProbe.txt',r'^driftwood-41\n','read after write')
        self.ask('move /notes/PrimaryProbe.txt /notes/PrimaryMoved.txt',r'^moved\n','rename')
        self.ask('read /notes/PrimaryProbe.txt',r'^! There is no such file\.','old path absent')
        self.ask('read /notes/PrimaryMoved.txt',r'^driftwood-41\n','preserved bytes')
        self.ask('remove /notes/PrimaryMoved.txt',r'^removed\n','remove')
        self.ask('read /notes/PrimaryMoved.txt',r'^! There is no such file\.','confirmed absent')
        self.ask('model',r'^No model: only the kits are used\.','offline kit selection')
        proposal=r'^\? Put [^\n]*\n[\s\S]*?It goes to (/notes/[a-zA-Z0-9_. -]+)\n[\s\S]*?yes, no, or all'
        letter='write a letter to the bank'
        path=self.ask(letter,proposal,'Taylor preview before refusal').group(1)
        self.ask('no',r'^! [^\n]+\n','Taylor decline acknowledged')
        self.ask('read '+path,r'^! There is no such file\.','no file after refusal')
        approved=self.ask(letter,proposal,'Taylor preview before approval').group(1)
        self.ask('yes',r'^\+ '+re.escape(approved)+r'\s','Taylor approval acknowledged')
        self.ask('read '+approved,r'(?i:bank)[\s\S]*?^With kind regards,\n\n\[your name\]\n','approved letter content')
        self.ask('off', r'', 'guest shutdown requested')
        self.p.wait(timeout=35)
        ensure(self.p.returncode==0,'QEMU guest shutdown failed')
        self.record['checks'].append('guest power off')

def boot(args,image,report,console):
    role='console' if console else 'desktop'
    rec=report[role]={}
    before=digest(image)
    try:
        with contextlib.ExitStack() as stack:
            vm=Guest(stack,args,Path(report['_output']),image,role,rec)
            if console:vm.console(report['version'])
            else:vm.desktop()
            text=bytes(vm.data).decode('utf8','replace').replace('\r','')
            errors=re.findall(r'(?im)^.*(?: stopped: (?!4[34]\b)|does not answer|kernel fault|page fault|panic).*$' ,text)
            ensure(not errors,'guest faults: '+str(errors[:6]))
    finally:
        rec['base_image_unchanged']=digest(image)==before
        ensure(rec['base_image_unchanged'],'snapshot changed the base image')

