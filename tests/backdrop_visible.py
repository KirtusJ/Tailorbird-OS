#!/usr/bin/env python3
"""Check the desktop background at startup and after theme changes.

Run python3 tests/backdrop_visible.py IMAGE [WIDExHIGH ...] with QEMU,
Pillow and NumPy. This supplements the original backdrop.py checks.
Compare both outer eighths with the source pictures. A screen update can
contain parts of the old and new pictures. A flat fill or unrelated image
must fail. Output includes sample counts because these are sampled frames.
"""
from pathlib import Path
import re
import sys
import time

import numpy as np
from PIL import Image, ImageFilter
import vm

ART = Path(vm.__file__).resolve().parents[1] / 'assets/wallpaper'
SIZES = [(1280, 800), (1024, 768), (1920, 1080), (2560, 1440)]
# The two bar colors are independent evidence of the guest's current theme.
BAR = {(20, 38, 44): 'day', (14, 21, 24): 'night'}


def strips(image):
    w, h = image.size
    edge = w // 8
    return np.concatenate([np.asarray(image.crop((x, 0, x + edge, h)), dtype=np.int16)
                           for x in (0, w - edge)], axis=1)


def references(w, h):
    suffix = '-1280' if w <= 1280 and h <= 800 else '-1920' if w <= 1920 and h <= 1200 else ''
    refs = {}
    for name in ('day', 'night'):
        with Image.open(ART / (name + suffix + '.jpg')) as image:
            q = min(image.width / w, image.height / h)
            x, y = (image.width - w * q) / 2, (image.height - h * q) / 2
            method = Image.Resampling.BOX if q > 1 else Image.Resampling.BILINEAR
            full = image.convert('RGB').resize((w, h), method, (x, y, x + w*q, y + h*q))
        refs[name] = strips(full)
        refs[name + '-soft'] = strips(full.filter(ImageFilter.GaussianBlur(w / 180)))
    return refs


def visible(image):
    """Use the full strips below the bar, apart from an observed notification.

    desk.notify draws a rounded 44-point box 14 points from the right. Look
    for its top and bottom padding and the gap beyond its edge. Do not mask a
    broad dark band, a blank frame or an area where a message might appear.
    """
    w, h = image.size
    edge = w // 8
    px = image.load()
    bar = BAR.get(px[0, 0])
    height = 0
    while bar and height < 96 and px[0, height] == px[0, 0]:
        height += 1
    start = max(60, height)
    valid = np.ones((h - start, 2 * edge), dtype=bool)
    scale = height / 32 if height >= 24 else 1
    x = w - round(26 * scale)
    y = round(52 * scale)
    color = px[x, y]
    if (color in BAR and px[x, round(80 * scale)] == color
            and px[w - round(6 * scale), y] != color):
        while x > w - edge and px[x - 1, y] == color:
            x -= 1
        shadow = min(round(24 * scale), 33)
        left = max(edge, x - shadow - w + 2 * edge)
        top = max(0, round(56 * scale) - shadow - start)
        bottom = max(0, round(90 * scale) + shadow - start)
        valid[top:bottom, left:] = False
    return start, valid, bar


def flat_band(actual, valid):
    # A dark bar across a bright sky may accidentally resemble pixels from
    # the night picture. Test solid bands independently on both edges.
    height = max(16, len(actual) // 32)
    for side, mask in zip(np.split(actual, 2, axis=1), np.split(valid, 2, axis=1)):
        flat = (side == side[:, :1]).all(axis=(1, 2)) & mask.all(axis=1)
        flat[1:] &= (side[1:, 0] == side[:-1, 0]).all(axis=1)
        breaks = np.flatnonzero(~np.r_[False, flat, False])
        if np.diff(breaks).max() >= height:
            return True
    return False


def classify(image, refs, soft):
    start, valid, theme = visible(image)
    actual = strips(image)[start:]
    differences = {key: np.abs(actual - refs[key][start:]) for key in ('day', 'night')}
    errors = {key: values.mean(where=valid[:, :, None]) for key, values in differences.items()}
    best = min(errors, key=errors.get)
    if flat_band(actual, valid):
        state = 'foreign'
    elif errors[best] < 2.5:
        state = best
    elif any(np.abs(actual - refs[key + '-soft'][start:]).mean(where=valid[:, :, None]) < 6
             for key in soft):
        state = best + '-soft'
    else:
        # A screenshot can straddle a repaint. Each pixel still has to be
        # close to one of the two pictures, even when neither fills the frame.
        nearest = np.minimum(*(delta.max(axis=2) for delta in differences.values()))
        state = 'repaint' if nearest.mean(where=valid) <= 5 else 'foreign'
    return state, theme, not valid.all(), round(float(errors[best]), 2)


def watch(v, size, refs, label, target, count=0):
    # A host sendkey acknowledgement is not a guest acknowledgement. A burst
    # may show intermediate themes until its queued shortcuts are processed.
    for _ in range(count):
        v.key('meta_l-l')
        time.sleep(.12)
    first = label == 'startup'
    early = label == 'early'
    soft = ('day',) if first else ('day', 'night') if early else ()
    hold = 0 if first else 3 if count > 1 else 1.5
    begin = time.monotonic()
    since = None
    samples = notices = 0
    reached_night = False
    history = []
    failure = 'expected theme and picture did not settle'
    while time.monotonic() - begin < 40:
        image = v.picture().convert('RGB')
        if image.size != size:
            raise AssertionError(f'{label} requested {size}, saw {image.size}')
        state, theme, covered, error = classify(image, refs, soft)
        elapsed = time.monotonic() - begin
        samples += 1
        notices += int(covered)
        if not history or history[-1][1:3] != (state, theme):
            history.append((round(elapsed, 2), state, theme, error))
        if state == 'foreign' or first and state == 'repaint':
            failure = 'pixels outside both backgrounds'
            break
        if early and state.startswith('night'):
            reached_night = True
        if reached_night and state.startswith('day'):
            failure = 'early night selection went back to day'
            break
        if state == target and theme == target:
            if since is None:
                since = elapsed
            # Recheck every previously obscured pixel before accepting a
            # settled change. A startup notice need not delay the first key.
            if elapsed - since >= hold and (first or not covered) and (not early or elapsed >= 25):
                print('PASS', size, label, target, samples, 'samples,', notices,
                      'with a notice, transitions', history, flush=True)
                return
        elif since is not None:
            if count <= 1 or elapsed - since >= 1.5:
                failure = 'previous picture or theme returned after settling'
                break
            since = None
        time.sleep(.05)
    image.save(Path(vm.OUT) / f'backdrop-{size[0]}-{label}-failure.png')
    raise AssertionError(f'{size} {label} expected {target}, {failure}. Samples {history}')


def run(image, size, early=False):
    w, h = size
    refs = references(w, h)
    more = vm.USER + f' -device VGA,edid=on,xres={w},yres={h},vgamem_mb=64'
    v = vm.VM(vm.disk(image), vga='none', more=more, name=f'backdrop-{w}-{"early" if early else "main"}')
    try:
        if not v.until('ready after', 90):
            raise AssertionError('No desktop\n' + v.log()[-500:])
        if early:
            watch(v, size, refs, 'early', 'night', 1)
        else:
            watch(v, size, refs, 'startup', 'day')
            watch(v, size, refs, 'first', 'night', 1)
            time.sleep(6)
            watch(v, size, refs, 'back', 'day', 1)
            time.sleep(4)
            watch(v, size, refs, 'again', 'night', 1)
            watch(v, size, refs, 'seven', 'day', 7)
            watch(v, size, refs, 'six', 'day', 6)
    finally:
        v.end()
    stopped = [(app, code) for app, code in re.findall(r'(\w+) stopped: (\d+)', v.log())
               if code != '0' and (app, code) != ('backdrop', '43')]
    if stopped:
        raise AssertionError(stopped)


if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit(f'usage: {Path(sys.argv[0]).name} IMAGE [WIDExHIGH ...]')
    sizes = [tuple(map(int, arg.split('x'))) for arg in sys.argv[2:]] or SIZES
    for size in sizes:
        run(sys.argv[1], size)
    if (1280, 800) in sizes:
        run(sys.argv[1], (1280, 800), early=True)
