#!/usr/bin/env python3
"""The desktop background for small screens, from the masters habitat-day.png and habitat-night.png:
 - assets/wallpaper/*-1280.jpg, 1280 x 800, each point the mean of 3 x 3. Mixed with the pattern of habitat.py, so that no bands show in the sky
 - assets/wallpaper/*.soft, 120 x 75 points of red, green and blue, one byte each, the mean of 32 x 32. The desk shows it, stretched, until the picture is read
usage: smaller.py [FOLDER]        needs numpy and pillow. The same bytes each time"""
import os, sys
import numpy as np
from PIL import Image
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); O = sys.argv[1] if len(sys.argv) > 1 else R + '/assets/wallpaper'
def pattern(n_=64):
    'as in habitat.py'
    v = np.random.RandomState(1).rand(n_, n_)
    for _ in range(24): f = np.fft.fft2(v); q = np.hypot(*np.meshgrid(np.fft.fftfreq(n_), np.fft.fftfreq(n_))); v = np.real(np.fft.ifft2(f * (1 - np.exp(-(q / .28) ** 2)))); v = (np.argsort(np.argsort(v.ravel())).reshape(n_, n_) + .5) / n_ / n_
    return v
for k in ('day', 'night'):
    a = np.asarray(Image.open(f'{R}/brand/tailorbird/habitat-{k}.png').convert('RGB')).astype(np.float64); mean = lambda n: a.reshape(2400 // n, n, 3840 // n, n, 3).mean((1, 3))
    r, g, b = np.moveaxis(mean(3), 2, 0); y = .299 * r + .587 * g + .114 * b; P = np.tile(pattern(), (13, 20))[:800, :1280]
    ycc = np.stack([np.floor(v + np.roll(P, s, (0, 1))).clip(0, 255) for v, s in ((y, (0, 0)), ((b - y) / 1.772 + 128, (21, 43)), ((r - y) / 1.402 + 128, (43, 21)))], 2).astype(np.uint8)
    Image.fromarray(ycc, 'YCbCr').save(f'{O}/{k}-1280.jpg', quality=98, subsampling=0, optimize=True, progressive=False)
    open(f'{O}/{k}.soft', 'wb').write(np.round(mean(32)).astype(np.uint8).tobytes())
