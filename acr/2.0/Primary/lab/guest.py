"""QEMU guest controller for Tailorbird. Transport is host loopback, guest has no NIC."""
import contextlib
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import secrets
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
        self.appearance = args.appearance and role == 'desktop'
        self.restart = args.restart and role == 'console'
        self.profiles = args.profiles and role == 'desktop'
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
        if self.restart:
            cmd.remove('-no-reboot')
        self.p=subprocess.Popen(cmd,cwd=folder,stdin=subprocess.DEVNULL,stdout=err,stderr=err,creationflags=subprocess.CREATE_NO_WINDOW)
        stack.callback(self.stop)
        self.serial=stack.enter_context(wire.accept()[0])
        self.mon=stack.enter_context(monitor.accept()[0])
        monitor.close();wire.close()
        self.serial.settimeout(.3); self.mon.settimeout(25)
        self.reader=stack.enter_context(self.mon.makefile('rb'))
        self.record['qemu']=json.loads(self.reader.readline())['QMP']['version']['qemu']
        self.control('qmp_capabilities')
        drive = next(row['inserted'] for row in self.control('query-block') if row.get('device') == 'd0')
        ensure(drive['drv'] == 'qcow2' and not drive['ro'], 'missing writable snapshot overlay')
        backing = drive['image']['backing-image']
        ensure(backing['format'] == 'raw' and Path(backing['filename']).resolve() == image.resolve(),
               'overlay backing image differs')
        self.record['checks'].append('QMP overlay verified')
        self.control('cont')
        self.wait('UEFI handoff',r'The gate is open\.',0)
        disk = self.wait('guest disk detected',r'^disk 0: ([^\n]+ MiB)\n',0).group(1)
        self.record['disk_identity'] = disk
        if args.disk == 'usb':
            ensure('USB' in disk, 'expected USB storage')
        if not self.profiles:
            self.wait('isolated network', r'(?i:no network card|no network device|no supported (?:PCI network card|network adapter))', 0)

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

    def picture(self,filename,minimum=4000):
        path=self.folder/filename
        self.control('screendump',filename=filename,format='png')
        with path.open('rb') as f: header=f.read(24)
        ensure(header.startswith(b'\x89PNG\r\n\x1a\n'),'screenshot is not PNG')
        width,height=struct.unpack('>II',header[16:24])
        ensure(width>=640 and height>=480 and path.stat().st_size>minimum,'unexpectedly small display output')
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
        return self.wait(label,r'^> '+re.escape(line)+r'\n[\s\S]*?'+pattern,at,timeout=20)

    def keys(self,*codes):
        self.control('send-key',keys=[{'type':'qcode','data':c} for c in codes], **{'hold-time':50})
        time.sleep(.13)

    def typed_line(self,value):
        ensure(re.fullmatch('[a-z0-9]+',value),'guest key input outside lab alphabet')
        for c in value:
            self.keys(c)
        self.keys('ret')
        time.sleep(.4)

    def sample(self, label):
        # QMP's plain RGB framebuffer lets the runner check blanking without a PNG library.
        target=self.folder/(label+'.ppm')
        self.control('screendump',filename=target.name,format='ppm')
        width=self.record['desktop.png']['width']
        height=self.record['desktop.png']['height']
        raw=target.read_bytes()
        header=f'P6\n{width} {height}\n255\n'.encode('ascii')
        ensure(raw.startswith(header) and len(raw)==len(header)+width*height*3,'unexpected PPM layout')
        pixels=raw[len(header):]
        # Sample the wallpaper away from the launcher, clock and centre panel.
        edge=b''.join(pixels[y*width*3:y*width*3+24*3] for y in range(height//3, height-50))
        target.unlink()
        return (pixels.count(0)==len(pixels),edge)

    def appearance_checks(self):
        self.keys('meta_l','b')
        time.sleep(2)
        self.picture('settings.png')
        blank, before=self.sample('settings')
        ensure(not blank,'expected visible desktop')
        self.keys('5')
        time.sleep(2)
        self.keys('s')
        time.sleep(1)
        self.picture('background.png')
        blank, after=self.sample('background')
        changed=sum(a!=b for a,b in zip(before,after))
        self.record['left_edge_channels_changed']=changed
        ensure(not blank and changed > len(after)//4,'wallpaper did not change')
        self.record['checks'].append('visible wallpaper changed on left edge')
        self.keys('p')
        time.sleep(1)
        self.picture('preview.png', minimum=1024)
        blank,_=self.sample('preview')
        ensure(blank,'screen saver preview did not clear every pixel')
        self.record['checks'].append('preview black framebuffer')
        # A key bound to a different background must wake without selecting it.
        self.keys('2')
        time.sleep(2)
        self.picture('wake.png')
        blank, awake=self.sample('wake')
        ensure(not blank and awake==after,'wake failed or first wake key changed wallpaper')
        self.record['checks'].append('wake key consumed and prior wallpaper restored')

    def desktop(self):
        if self.profiles:
            self.wait('first account setup ready', r'Account setup ready', 0)
            self.wait('new account prompt', r'Account prompt 0', 0)
            time.sleep(1)
            self.picture('signup.png')
            # Disposable local input exists only in this process and this snapshot.
            marker=secrets.token_hex(10)
            self.typed_line('labguest')
            self.typed_line(marker)
            self.typed_line(marker)
        self.wait('desktop ready',r'(?m)^ready after [0-9]+ ms',0,timeout=360 if self.profiles else 110)
        if self.profiles:
            self.wait('isolated network', r'(?i:no network card|no network device|no supported (?:PCI network card|network adapter))', 0)
        time.sleep(2)
        self.picture('desktop.png')
        self.keys('meta_l')
        time.sleep(1.5)
        self.picture('super.png')
        self.record['different_frames']=self.record['desktop.png']['sha256']!=self.record['super.png']['sha256']
        self.keys('esc')
        time.sleep(1)
        if self.appearance:
            self.appearance_checks()
        if self.profiles:
            at=len(self.data)
            self.keys('ctrl','alt','l')
            self.wait('desktop locked',r'Desktop locked',at)
            time.sleep(1)
            self.picture('locked.png')
            self.typed_line(marker)
            self.wait('desktop unlocked',r'Desktop unlocked',at,timeout=360)
            ensure(marker.encode() not in self.data,'unexpected unmasked guest input in serial log')
            time.sleep(1)
            self.picture('unlocked.png')
        self.control('quit')
        self.p.wait(timeout=25)
        ensure(self.p.returncode==0,'QEMU desktop did not close cleanly')

    def first_day(self):
        expectations = {
            'help': r'Local help\..+system check.+system privacy',
            'check': r'Tailorbird OS 2\.0\.0\. Persistent storage\..+free of.+Keep backups',
            'storage': r'Tailorbird OS 2\.0\.0\. Persistent storage\..+free of.+Keep backups',
            'install': r'Back up first\..+separate blank disk.+original',
            'accounts': r'Ctrl\+Alt\+L.+owner approval.+outside account encryption',
            'desktop': r'Super\+B.+backgrounds.+does not lock',
            'shop': r'Shop.+review access.+offline',
            'usb': r'Disks and USB.+Eject.+confirmation',
            'network': r'(?=.*Wi-Fi is unavailable)(?=.*Ethernet)(?=.*tethering).+',
            'wifi': r'(?=.*Wi-Fi is unavailable)(?=.*Ethernet)(?=.*tethering).+',
            'privacy': r'locally.+Never type passwords or keys.+protection',
        }
        for help_key, pattern in expectations.items():
            self.ask('system ' + help_key, pattern, 'Taylor local help ' + help_key)
        self.ask('network', r'^Not connected\. No supported network adapter was found\.',
                 'offline adapter status')

    def console(self,version):
        self.wait('console ready',r'console ready after [0-9]+ ms',0)
        self.ask('version',r'^Tailorbird OS '+re.escape(version)+r'\b','expected version')
        if version=='2.0.0':
            self.first_day()
        self.ask('read /notes/PrimaryProbe.txt',r'^! There is no such file\.','blank probe')
        self.ask('write /notes/PrimaryProbe.txt driftwood-41',r'^written\n','write')
        self.ask('read /notes/PrimaryProbe.txt',r'^driftwood-41\n','read after write')
        self.ask('move /notes/PrimaryProbe.txt /notes/PrimaryMoved.txt',r'^moved\n','rename')
        self.ask('read /notes/PrimaryProbe.txt',r'^! There is no such file\.','old path absent')
        self.ask('read /notes/PrimaryMoved.txt',r'^driftwood-41\n','preserved bytes')
        self.ask('remove /notes/PrimaryMoved.txt',r'^removed\n','remove')
        self.ask('read /notes/PrimaryMoved.txt',r'^! There is no such file\.','confirmed absent')
        self.ask('model',r'^No model: only the kits are used\.','offline kit selection')
        proposal=(r'^\? Put [^\n]*\n[\s\S]*?It goes to (/notes/[a-zA-Z0-9_. -]+)\n'
                  r'\s*Checksum ([0-9a-f]{64})\n[\s\S]*?yes, no, or all')
        letter='write a letter to the bank'
        path=self.ask(letter,proposal,'Taylor preview before refusal').group(1)
        self.ask('no',r'^! [^\n]+\n','Taylor decline acknowledged')
        self.ask('read '+path,r'^! There is no such file\.','no file after refusal')
        approved, checksum = self.ask(letter,proposal,'Taylor preview before approval').groups()
        ensure(approved == path, 'request changed destination')
        self.ask('yes',r'^\+ '+re.escape(approved)+r'\s','Taylor approval acknowledged')
        contents = r'([\s\S]*?(?i:bank)[\s\S]*?^With kind regards,\n\n\[your name\]\n)\n'
        result = self.ask('read '+approved,contents,'approved letter content').group(1)
        ensure(hashlib.sha256(result.encode()).hexdigest()==checksum, 'approved Taylor bytes differ from preview')
        self.record['checks'].append('Taylor preview checksum agrees')
        if self.restart:
            at = len(self.data)
            self.ask('restart', r'', 'restart requested')
            self.wait('second UEFI handoff', r'The gate is open\.', at)
            self.wait('second console ready', r'console ready after [0-9]+ ms', at)
            self.ask('read /notes/PrimaryMoved.txt',r'^! There is no such file\.','deletion survived restart')
            copy = self.ask('read '+approved,contents,'letter survived restart').group(1)
            ensure(copy == result, 'letter changed across restart')
            self.record['checks'].append('identical contents after restart')
        self.ask('off', r'', 'guest shutdown requested')
        self.p.wait(timeout=35)
        ensure(self.p.returncode==0,'QEMU guest shutdown failed')
        self.record['checks'].append('guest power off')

def boot(args,image,report,console):
    role='console' if console else 'desktop'
    rec=report[role]={}
    if args.profiles and not console:
        script=image.parent/'source/tests/profile_media.py'
        approved={'730a6c0afdfcff05d43f0102185c235469db8306c6c90f086f22eeb5d4369fdd',
                  'ff6c4ea0f59132e0db6e945773cf68c8ade43a44bc33e049b5d8800a4e059ebb',
                  '6b2e2782861cc29eb421e3823204974b6deb419d6595e8e744cf0b60b9659b68'}
        expected=digest(script)
        ensure(expected in approved, 're-review the profile fixture helper before use')
        spec=importlib.util.spec_from_file_location('profile_media',script)
        fixture=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(fixture)
        original=image
        image=fixture.prepare(original,Path(report['_output'])/'profile-fixture.img')
        ensure(digest(original)==report['made.iso']['sha256'],'scaffold changed the base image')
        rec['fixture']={'helper_sha256':expected,'prepared_sha256':digest(image),
                        'synthetic_install':True}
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

