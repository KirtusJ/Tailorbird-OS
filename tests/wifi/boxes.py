"""Real access points for a guest that is tried: hostapd, which many routers run, on the simulated radios of Linux (mac80211_hwsim), in a small machine of
its own in QEMU. Nothing of either is changed. Kernel, hostapd and the rest come as packages from Ubuntu and are kept in $BOXES (/tmp/wifi/boxes).

    b = Boxes(); b.run('a', 'interface=wlan0 ...'); b.freq(...)  see hostapd.py, which uses it"""
import atexit, glob, gzip, os, re, shutil, socket, struct, subprocess, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); DIR = os.environ.get('BOXES', '/tmp/wifi/boxes'); ACCEL = os.environ.get('ACCEL', 'tcg,thread=multi')
WANTS = 'hostapd wpasupplicant busybox-static iw wireless-regdb libnl-3-200 libnl-genl-3-200 libnl-route-3-200 libssl3t64 libc6 libdbus-1-3 libpcsclite1 libreadline8t64 libtinfo6 libsystemd0 libcap2 liblz4-1 libzstd1 liblzma5 libgcrypt20 libgpg-error0'.split()
INIT = r'''#!/bin/busybox sh
/bin/busybox --install -s /bin; export PATH=/bin:/usr/bin:/usr/sbin:/sbin
mount -t proc p /proc; mount -t sysfs s /sys; mount -t devtmpfs d /dev; mkdir -p /tmp /run /var/run
for m in libarc4 ccm cmac cfg80211 mac80211; do insmod /m/$m.ko; done
insmod /m/mac80211_hwsim.ko radios=3
ip link set lo up; iw reg set US; sleep 0.2
echo BOXES READY
exec setsid cttyhack sh
'''
def packages(where, names):
    'the files of these packages, without installing them'
    os.makedirs(where + '/deb', exist_ok=True)
    for n in names:
        if glob.glob(f'{where}/deb/{n}_*.deb'): continue
        r = subprocess.run(['apt-get', 'download', n], cwd=where + '/deb', capture_output=True, text=True)
        if r.returncode: sys.exit(f'package {n}: {r.stderr}')
    for f in glob.glob(where + '/deb/*.deb'): subprocess.run(['dpkg-deb', '-x', f, where + '/root'], check=True)
def kernel(where):
    if glob.glob(where + '/deb/linux-image*'): return
    d = subprocess.run(['apt-cache', 'depends', 'linux-image-generic'], capture_output=True, text=True).stdout; v = re.search(r'linux-image-(\d\S*generic)', d)[1]
    packages(where, [f'linux-image-unsigned-{v}', f'linux-modules-{v}', f'linux-modules-extra-{v}'])
def build():
    root = DIR + '/fs'; kernel(DIR); packages(DIR, WANTS); shutil.rmtree(root, ignore_errors=True)
    for d in ('bin', 'm', 'dev', 'proc', 'sys', 'lib/firmware', 'usr/sbin', 'usr/bin', 'lib64', 'etc', 'usr/share/udhcpc'): os.makedirs(f'{root}/{d}')
    r = DIR + '/root'
    def take(a, b): shutil.copy(sorted(glob.glob(f'{r}/{a}'))[0], f'{root}/{b}')
    take('bin/busybox', 'bin/busybox') if glob.glob(r + '/bin/busybox') else take('usr/bin/busybox', 'bin/busybox')
    need = set()
    for a in ('usr/sbin/hostapd', 'usr/sbin/hostapd_cli', 'sbin/wpa_supplicant', 'sbin/wpa_cli', 'sbin/iw'):
        a = a if glob.glob(f'{r}/{a}') else 'usr/' + a; take(a, 'usr/sbin/' + os.path.basename(a)); need.add(f'{r}/{a}')
    done = set()
    while need:
        f = need.pop(); done.add(f)
        for l in re.findall(r'NEEDED\)\s+Shared library: \[(.*?)\]', subprocess.run(['readelf', '-d', f], capture_output=True, text=True).stdout):
            g = [x for p in ('lib', 'usr/lib') for x in glob.glob(f'{r}/{p}/x86_64-linux-gnu/{l}')]
            if not g: sys.exit('a library is missing: ' + l)
            if g[0] not in done: need.add(g[0]); os.makedirs(root + '/lib/x86_64-linux-gnu', exist_ok=True); shutil.copy(g[0], f'{root}/lib/x86_64-linux-gnu/{l}')
    shutil.copy(sorted(glob.glob(r + '/usr/lib/x86_64-linux-gnu/ld-linux-x86-64.so.2') or glob.glob(r + '/lib/x86_64-linux-gnu/ld-linux-x86-64.so.2'))[0], root + '/lib64/ld-linux-x86-64.so.2')
    for f in glob.glob(r + '/lib/firmware/regulatory.db*') + glob.glob(r + '/usr/lib/firmware/regulatory.db*'): shutil.copy(f, root + '/lib/firmware/')
    for m in ('libarc4', 'ccm', 'cmac', 'cfg80211', 'mac80211', 'mac80211_hwsim'):
        g = glob.glob(f'{r}/lib/modules/*/kernel/**/{m}.ko*', recursive=True)
        if not g: continue
        if g[0].endswith('.zst'): subprocess.run(['zstd', '-dqf', g[0], '-o', f'{root}/m/{m}.ko'], check=True)
        else: shutil.copy(g[0], f'{root}/m/{m}.ko')
    subprocess.run(['gcc', '-O2', '-static', '-o', root + '/bin/relay', HERE + '/relay.c'], check=True)
    open(root + '/init', 'w').write(INIT); os.chmod(root + '/init', 0o755)
    p = subprocess.run('find . | cpio -o -H newc --quiet | gzip -1', shell=True, cwd=root, stdout=open(DIR + '/fs.gz', 'wb'), check=True)
    shutil.copy(sorted(glob.glob(r + '/boot/vmlinuz*'))[-1], DIR + '/vmlinuz')
def channel_of(f): return 14 if f == 2484 else (f - 2407) // 5 if f < 2500 else (f - 5000) // 5
def freq_of(c): return 2407 + 5 * c if c < 14 else 5000 + 5 * c
class Boxes:
    def __init__(s, name='boxes'):
        if not os.path.exists(DIR + '/fs.gz') or os.path.getmtime(DIR + '/fs.gz') < max(os.path.getmtime(HERE + '/' + f) for f in ('relay.c', 'boxes.py')): build()
        s.n = DIR + '/' + name; s.frames = []; s.lock = threading.Condition(); s.text = bytearray()
        for f in ('.port', '.con'):
            if os.path.exists(s.n + f): os.remove(s.n + f)
        s.p = subprocess.Popen(f'qemu-system-x86_64 -machine q35 -accel {ACCEL} -cpu max -m 320 -smp 1 -display none -no-reboot -kernel {DIR}/vmlinuz -initrd {DIR}/fs.gz -device virtio-serial-pci -chardev socket,id=p,path={s.n}.port,server=on,wait=off -device virtserialport,chardev=p,name=air -chardev socket,id=c,path={s.n}.con,server=on,wait=off -serial chardev:c -nic none'.split() + ['-append', 'console=ttyS0 quiet panic=-1 mitigations=off'], stderr=subprocess.PIPE)
        atexit.register(s.p.kill); s.port = s.dial('.port'); s.con = s.dial('.con')
        threading.Thread(target=s.listen, daemon=True).start(); threading.Thread(target=s.read, daemon=True).start()
        if not s.until('BOXES READY', 120): sys.exit('the machine with the boxes did not start:\n' + s.text.decode(errors='replace')[-2000:])
        s.sh('stty -echo; PS1='); s.sh('relay >/tmp/relay.log 2>&1 &'); time.sleep(.3)
    def dial(s, f):
        for _ in range(400):
            try: c = socket.socket(socket.AF_UNIX); c.connect(s.n + f); return c
            except OSError: time.sleep(.05)
            if s.p.poll() is not None: sys.exit(s.p.stderr.read().decode())
        sys.exit('QEMU does not answer')
    def listen(s):
        for b in iter(lambda: s.con.recv(65536), b''): s.text += b
    def read(s):
        b = b''
        while True:
            d = s.port.recv(1 << 16)
            if not d: return
            b += d
            while len(b) >= 4 and len(b) >= 4 + (n := struct.unpack('<I', b[:4])[0]):
                m = b[4:4 + n]; b = b[4 + n:]
                if m[0] == 1:
                    with s.lock: s.frames.append((channel_of(m[7] | m[8] << 8), m[13:], time.time())); s.lock.notify()
    def until(s, w, t=20, at=0):
        e = time.time() + t
        while time.time() < e:
            if s.p.poll() is not None: return False
            i = s.text.find(w.encode(), at)
            if i >= 0: return True
            time.sleep(.02)
        return False
    def sh(s, c, t=20):
        'a line for the shell in there. What it says'
        at = len(s.text); s.k = getattr(s, 'k', 0) + 1; s.con.sendall(f'{c}\necho "=="{s.k}"=="\n'.encode())
        if not s.until(f'=={s.k}==', t, at): raise Exception(f'no answer to: {c}\n' + s.text[at:].decode(errors='replace'))
        return s.text[at:].decode(errors='replace').split(f'=={s.k}==')[0].replace('\r', '')
    def write(s, name, text):
        for i, l in enumerate(text.strip().split('\n')): s.sh(f"echo '{l.strip()}' {'>>' if i else '>'} {name}")
    def box(s, i, conf, ip=None):
        'hostapd on radio i, with this configuration'
        s.sh(f'kill $(cat /tmp/h{i}.pid 2>/dev/null) 2>/dev/null; sleep 0.3'); s.write(f'/tmp/h{i}.conf', f'interface=wlan{i}\ndriver=nl80211\nctrl_interface=/run/h{i}\n' + conf)
        r = s.sh(f'hostapd -B -P /tmp/h{i}.pid -t -d -f /tmp/h{i}.log /tmp/h{i}.conf; ip addr flush dev wlan{i}; ip addr add {ip or f"10.9.{8 + i}.1"}/24 dev wlan{i}', 30); e = time.time() + 15
        while time.time() < e:
            if 'AP-ENABLED' in s.sh(f'grep AP-ENABLED /tmp/h{i}.log'): return
            time.sleep(.2)
        raise Exception('hostapd does not start: ' + r + s.sh(f'tail -20 /tmp/h{i}.log'))
    def stop(s, i, how='TERM'): s.sh(f'kill -{how} $(cat /tmp/h{i}.pid); sleep 0.3; ip link set wlan{i} down')
    def cli(s, i, c): return s.sh(f'hostapd_cli -p /run/h{i} -i wlan{i} {c}')
    def log(s, i): return s.sh(f'cat /tmp/h{i}.log')
    def say(s, m): s.port.sendall(struct.pack('<I', len(m)) + m)
    def put(s, channel, frame, signal=-40): s.say(b'\1' + struct.pack('<Hb', freq_of(channel), signal) + frame)
    def there(s, *who): s.say(b'\2' + b''.join(m + struct.pack('<H', freq_of(c)) for m, c in who))
    def take(s, wait=.02):
        with s.lock:
            if not s.frames: s.lock.wait(wait)
            f, s.frames = s.frames, []; return f
    def end(s): s.p.kill()
