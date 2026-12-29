"""Capture the stock 1280x800 launcher with QEMU after the wallpaper settles."""
import argparse
import contextlib
import hashlib
import json
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
SIZE = (1280, 800)
# Reviewed decoded RGB regions of the stock Tailorbird 2.0.0 README frame.
WALLPAPER = '95815574a0e35451f6b9bb3ded36f38cc6642b1dcad0549e2f5d7100dd329d57'
MENU = '2cd047437f80533c492578783ed038be87663efb6d35a38b4f1ac12acb4c42e2'


def sample_rgb(rgb):
    width, height = SIZE
    if len(rgb) != width * height * 3:
        raise ValueError('expected 1280x800 RGB')
    # Keep the original capture receipt's bird-and-leaves sampling pattern.
    edges = 0
    stamp = hashlib.sha256()
    for y in range(320, 665, 2):
        line = rgb[3*(y*width+815):3*(y*width+1260)]
        stamp.update(line)
        green = line[1::3]
        edges += sum(abs(a-b) >= 18 for a, b in zip(green, green[1:]))
    # Include search, the application grid and footer. Skip the blinking caret,
    # clock and pointer, any of which can change even if the menu stays closed.
    menu = hashlib.sha256()
    for y in range(50, 628):
        menu.update(rgb[3*(y*width+40):3*(y*width+621)])
    return dict(edges=edges, wallpaper=stamp.hexdigest(), menu=menu.hexdigest())


def texture(vm, label):
    target = vm.folder / (label + '.ppm')
    vm.control('screendump', filename=target.name, format='ppm')
    raw = target.read_bytes()
    target.unlink()
    header = b'P6\n1280 800\n255\n'
    if not raw.startswith(header):
        raise ValueError('expected a 1280x800 QEMU PPM')
    return sample_rgb(raw[len(header):])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('out', type=Path, help='new directory for frames and receipt')
    p.add_argument('--root', type=Path, default=ROOT, help='checkout containing acr/2.0/Primary/lab')
    p.add_argument('--qemu', type=Path, default=os.environ.get('TAILORBIRD_QEMU'))
    p.add_argument('--firmware', type=Path, default=os.environ.get('TAILORBIRD_FIRMWARE'))
    p.add_argument('--image', type=Path, help='built image, defaults to <root>/tailorbird.iso')
    a = p.parse_args()
    root = a.root.resolve()
    lab = root / 'acr/2.0/Primary/lab'
    media = (a.image or root / 'tailorbird.iso').resolve()
    if not (lab / 'guest.py').is_file():
        p.error('missing acr/2.0/Primary/lab/guest.py under --root')
    if not media.is_file():
        p.error('provide a regular image file with --image')
    if not a.qemu or not a.qemu.is_file() or not a.firmware or not a.firmware.is_dir():
        p.error('supply --qemu and --firmware or TAILORBIRD_QEMU and TAILORBIRD_FIRMWARE')
    sys.path.insert(0, str(lab))
    from guest import Guest, digest, ensure

    a.disk, a.ram = 'virtio', 1024
    a.appearance = a.profiles = a.restart = False
    dest = a.out.resolve()
    dest.mkdir(parents=True, exist_ok=False)
    os.environ.update(TEMP=str(dest), TMP=str(dest), TMPDIR=str(dest))
    rec = {'image_sha256': digest(media), 'samples': []}
    try:
        with contextlib.ExitStack() as stack:
            vm = Guest(stack, a, dest, media, 'desktop', rec)
            vm.wait('desktop ready', r'(?m)^ready after [0-9]+ ms', 0)
            start = time.monotonic()
            stable, previous = 0, None
            for i in range(40):
                time.sleep(1)
                sample = texture(vm, 'sample')
                sample['after_ready_seconds'] = round(time.monotonic()-start, 2)
                rec['samples'].append(sample)
                print(sample['after_ready_seconds'], sample['edges'], sample['wallpaper'][:12], flush=True)
                if i == 1:
                    vm.picture('startup.png')
                stable = stable+1 if sample['wallpaper'] == previous else 0
                previous = sample['wallpaper']
                if stable >= 2 and sample['edges'] > 350 and time.monotonic()-start > 10:
                    break
            else:
                vm.picture('last.png')
                raise RuntimeError('Wallpaper not sharp and stable')
            vm.picture('desktop.png')
            ensure(sample['menu'] != MENU, 'launcher already open on desktop')
            vm.keys('meta_l')
            time.sleep(1.5)
            vm.picture('launcher.png')
            scene = texture(vm, 'launcher')
            rec['launcher_sample'] = scene
            ensure(scene['wallpaper'] == previous == WALLPAPER, 'stock wallpaper missing or changed')
            ensure(scene['menu'] == MENU, 'stock launcher missing or changed')
            vm.control('quit')
            vm.p.wait(timeout=20)
            ensure(vm.p.returncode == 0, 'failed to exit QEMU')
    finally:
        rec['base_image_unchanged'] = digest(media) == rec['image_sha256']
        (dest / 'capture.json').write_text(json.dumps(rec, indent=2)+'\n', encoding='utf8', newline='\n')
    ensure(rec['base_image_unchanged'], 'changed image')


if __name__ == '__main__':
    main()
