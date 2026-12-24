#!/usr/bin/env python3
"""Draws the Tailorbird emblem, icon and wordmarks, and the flat emblem as SVG, all from one set of contours.
The paints of line, ice and grounds, the light, the size of the lettering and the layout are those of design/render.py in the
Humboldt repository, which follows design/relief in the Emperor repository, so that the four marks sit together.

usage: pip install cairocffi numpy pillow fonttools, then render.py LibreBodoni-Regular.ttf"""
import hashlib, re, sys
import cairocffi as cairo, numpy as np
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont
from PIL import Image

# Pixels while drawing, samples across one of them, and how many of them make one pixel of the picture.
N, S, Q = 1024, 2, 2
# Each paint gives the cool and warm corners of one enamel field.
INK = {
    'line': ((0x14, 0x37, 0x54), (0x08, 0x15, 0x28)), 'ice': ((0xd6, 0xf4, 0xf5), (0x93, 0xca, 0xcc)),
    'white': ((0xff, 0xfe, 0xfa), (0xf5, 0xf9, 0xf5)), 'pupil': ((0x06, 0x17, 0x26), (0x03, 0x0a, 0x20)),
    'rust': ((0xf0, 0x8a, 0x4a), (0xc4, 0x52, 0x22)), 'leaf': ((0x9c, 0xb8, 0x4a), (0x5e, 0x84, 0x2c)),
    'moss': ((0x6c, 0x92, 0x3c), (0x3a, 0x62, 0x28)), 'deep': ((0x3c, 0x66, 0x36), (0x20, 0x44, 0x2a)),
    'cream': ((0xff, 0xf8, 0xe4), (0xf0, 0xe2, 0xbc)), 'buff': ((0xf4, 0xdc, 0xa8), (0xd8, 0xb0, 0x70)),
    'bill': ((0x6e, 0x7c, 0x86), (0x38, 0x48, 0x56)), 'horn': ((0xf2, 0xc0, 0x98), (0xd0, 0x8c, 0x64)),
    'thread': ((0xff, 0xfd, 0xf2), (0xf4, 0xea, 0xd0)),
}
# Contours in a square of 1000 units: M, L and C as in SVG. Later plates cover earlier ones.
BODY = 'M 103 162 C 97 136 124 115 154 111 C 186 107 211 123 216 151 C 245 266 301 382 377 455 C 422 438 462 408 485 366 C 500 261 558 194 638 194 C 698 194 742 225 761 283 C 808 291 849 314 882 355 C 842 351 800 351 759 355 C 776 412 787 474 778 544 C 757 695 653 812 511 850 C 403 877 309 845 262 767 C 224 703 229 644 235 601 C 167 465 122 317 103 162 Z'
# The two edges are strokes around the body, half of which it covers. Everything else is cut off at its outline.
EDGE = [('ice', 50), ('line', 29)]
PLATES = [
    ('cream', BODY),
    ('buff', 'M 759 349 C 778 417 789 484 778 555 C 753 695 653 812 511 850 C 403 877 309 845 271 786 C 394 822 526 797 621 720 C 715 635 755 502 730 355 Z'),
    ('moss', 'M 54 87 L 280 87 L 394 474 L 280 635 L 214 597 Z'),
    ('leaf', 'M 163 87 L 280 87 L 394 474 L 318 559 C 245 427 192 266 163 87 Z'),
    ('line', 'M 152 87 L 171 87 C 199 266 252 427 328 559 L 313 565 C 233 427 180 266 152 87 Z'),
    ('line', 'M 488 342 C 560 361 602 408 594 474 C 575 588 488 682 375 710 L 233 729 L 214 588 L 375 446 Z'),
    ('leaf', 'M 441 342 L 488 355 C 553 372 585 412 575 465 C 526 474 422 521 309 597 L 235 635 L 220 593 L 375 446 Z'),
    ('line', 'M 564 416 C 624 457 632 540 585 612 C 526 697 413 752 280 760 C 245 758 224 729 245 701 C 299 635 356 559 403 484 C 451 417 517 393 564 416 Z'),
    ('moss', 'M 551 434 C 602 470 607 537 568 597 C 515 676 409 727 284 737 C 265 735 258 724 269 709 C 318 646 373 572 418 501 C 460 438 513 416 551 434 Z'),
    ('deep', 'M 568 521 C 568 555 560 580 545 603 C 488 682 394 727 284 737 C 265 735 258 724 269 709 L 296 674 C 413 673 526 625 568 521 Z'),
    ('line', 'M 791 314 L 759 262 C 715 238 670 240 628 266 C 583 296 551 351 485 382 L 413 427 L 526 143 L 791 143 Z'),
    ('rust', 'M 781 278 L 753 251 C 708 223 658 225 617 251 C 570 283 538 334 488 357 L 413 408 L 526 143 L 781 143 Z'),
    ('line', 'M 738 249 L 914 285 L 914 389 L 753 389 C 727 351 723 295 738 249 Z'),
    ('bill', 'M 753 257 L 904 276 L 904 380 C 857 344 810 331 745 331 C 742 306 744 281 753 257 Z'),
    ('horn', 'M 746 343 C 796 343 832 349 876 366 L 876 389 L 753 389 Z'),
    ('line', 'M 639 531 C 621 552 564 554 544 536 C 562 515 619 512 639 531 Z'),
    ('line', 'M 608 611 C 585 626 530 613 516 589 C 539 574 594 588 608 611 Z'),
    ('line', 'M 556 679 C 531 688 481 660 473 634 C 500 626 550 653 556 679 Z'),
    ('line', 'M 488 733 C 461 736 419 697 418 671 C 446 668 487 706 488 733 Z'),
    ('line', 'M 408 772 C 381 769 347 723 352 696 C 379 699 413 745 408 772 Z'),
    ('thread', 'M 629 532 C 615 543 570 546 554 536 C 569 523 614 521 629 532 Z'),
    ('thread', 'M 599 609 C 582 617 538 606 525 591 C 543 584 587 595 599 609 Z'),
    ('thread', 'M 548 675 C 530 677 490 656 482 639 C 501 636 540 657 548 675 Z'),
    ('thread', 'M 482 727 C 463 726 429 695 425 676 C 444 678 478 709 482 727 Z'),
    ('thread', 'M 402 764 C 384 759 357 723 357 704 C 376 709 402 745 402 764 Z'),
]
DOTS = [('white', 674, 296, 34), ('pupil', 677, 296, 26), ('white', 686, 287, 8)]


def trace(c, path):
    t = re.findall(r'[MLCZ]|-?\d+', path); i = 0
    while i < len(t):
        k = t[i]; i += 1
        n = {'M': 2, 'L': 2, 'C': 6, 'Z': 0}[k]
        while True:
            p = [int(v) for v in t[i:i + n]]; i += n
            {'M': c.move_to, 'L': c.line_to, 'C': c.curve_to, 'Z': c.close_path}[k](*p)
            if i >= len(t) or t[i].isalpha(): break


def plates():
    """The number of the plate seen by every sample. Not antialiased: samples are averaged later."""
    s = cairo.ImageSurface(cairo.FORMAT_A8, N * S, N * S); c = cairo.Context(s); c.set_antialias(cairo.ANTIALIAS_NONE)
    c.scale(N * S / 1000); c.set_operator(cairo.OPERATOR_SOURCE); c.set_miter_limit(4.5); names = [None]
    def ink(k): names.append(k); c.set_source_rgba(0, 0, 0, (len(names) - 1) / 255)
    for k, w in EDGE: ink(k); trace(c, BODY); c.fill_preserve(); c.set_line_width(2 * w); c.stroke()
    c.save(); trace(c, BODY); c.clip()
    for k, p in PLATES: ink(k); trace(c, p); c.fill()
    c.restore()
    for k, x, y, r in DOTS: ink(k); c.arc(x, y, r, 0, 7); c.fill()
    s.flush(); return np.frombuffer(s.get_data(), np.uint8).reshape(N * S, s.get_stride())[:, :N * S].copy(), names


def emblem():
    ids, names = plates()
    # The dark line around the bird and the ground of the wing are one field.
    one = np.array([names.index('line') if k == 'line' else i for i, k in enumerate(names)], np.uint8)
    mid = one[ids[S // 2::S, S // 2::S]]
    # Distance to the edge of each plate, in thirds of a pixel, up to 16 pixels of the picture.
    same = np.ones((N, N), bool)
    for a, d in ((0, 1), (0, -1), (1, 1), (1, -1)): same &= np.roll(mid, d, a) == mid
    dist = np.where(same & (mid > 0), 10 ** 6, 0)
    for _ in range(26 * Q):
        for dy, dx, w in ((0, 1, 3), (0, -1, 3), (1, 0, 3), (-1, 0, 3), (1, 1, 4), (1, -1, 4), (-1, 1, 4), (-1, -1, 4)):
            dist = np.minimum(dist, np.roll(dist, (dy, dx), (0, 1)) + w)
    d = np.minimum(dist / Q, 48.); h = np.where(mid > 0, d * (96 - d) / 2304 * 3.4 * Q, 0)
    # Light from above left, compared with a flat plate, then smoothed inside each plate.
    gy, gx = np.gradient(h); light = (.72 + gx * .42 + gy * .55) / np.sqrt(gx * gx + gy * gy + 1) / .72
    k = np.array([1, 6, 15, 20, 15, 6, 1]); k = np.convolve(np.convolve(k, k), [1, 2, 1]); r = len(k) // 2
    num = np.zeros((N, N)); den = np.zeros((N, N))
    for v in range(-r, r + 1):
        for u in range(-r, r + 1):
            m = (np.roll(mid, (v, u), (0, 1)) == mid) * (k[v + r] * k[u + r]); num += m * np.roll(light, (v, u), (0, 1)); den += m
    light = num / den
    y, x = np.mgrid[0:N, 0:N]; ramp = np.minimum((2 * y + x) / 6 / 256 / Q, 1)[..., None]
    colour = np.zeros((len(names), N, N, 3))
    for i, name in enumerate(names):
        if name:
            a, b = (np.array(c, float) for c in INK[name]); base = a * (1 - ramp) + b * ramp
            q = 1 + (light - 1)[..., None] * (.30 if name in ('line', 'pupil') else .58)
            colour[i] = np.clip(base * q + np.maximum(q - 1.012, 0) * (255 - base) * .62, 0, 255)
    out = np.zeros((N, N, 4)); block = ids.reshape(N, S, N, S).transpose(0, 2, 1, 3).reshape(N, N, S * S)
    for j in range(S * S):
        i = block[..., j]; on = i > 0
        out[..., :3] += np.where(on[..., None], colour[i, y, x], 0); out[..., 3] += on
    out = out.reshape(N // Q, Q, N // Q, Q, 4).sum((1, 3)); n = np.maximum(out[..., 3:], 1)
    return np.concatenate([out[..., :3] / n, out[..., 3:] / (S * Q) ** 2 * 255], 2).round().astype(np.uint8)


def wordmark(logo, font, dark, name='Tailorbird'):
    W, H, em, side, gap, s4 = 1440, 360, 211, 304, 48, 4
    f = TTFont(font); g = f.getGlyphSet(); cmap = f.getBestCmap(); u = f['head'].unitsPerEm
    glyphs = [g[cmap[ord(c)]] for c in name]; width = sum(q.width - 6 * u / 1000 for q in glyphs) * em / u
    y, x = np.mgrid[0:H, 0:W]; r = ((3 * x + 2 * y) / (3 * W + 2 * H))[..., None]
    (a, b), ink = (((0x14, 0x2f, 0x45), (0x08, 0x17, 0x26)), (0xf8, 0xf6, 0xef)) if dark else (((0xf2, 0xf5, 0xf4), (0xff, 0xfc, 0xf5)), (0x10, 0x24, 0x37))
    im = np.array(a) * (1 - r) + np.array(b) * r
    s = cairo.ImageSurface(cairo.FORMAT_A8, W * s4, H * s4); c = cairo.Context(s); c.scale(s4); left = (W - side - gap - width) / 2; at = left + side + gap
    for q in glyphs:
        pen = DecomposingRecordingPen(g); q.draw(pen); c.save(); c.translate(at, 239); c.scale(em / u, -em / u); now = (0, 0)
        for op, p in pen.value:
            if op == 'moveTo': c.move_to(*p[0]); now = p[0]
            elif op == 'lineTo': c.line_to(*p[0]); now = p[0]
            elif op == 'curveTo': c.curve_to(*p[0], *p[1], *p[2]); now = p[2]
            elif op == 'qCurveTo':
                p = list(p)
                for i in range(len(p) - 1):
                    e = p[-1] if i == len(p) - 2 else ((p[i][0] + p[i + 1][0]) / 2, (p[i][1] + p[i + 1][1]) / 2); m = p[i]
                    c.curve_to(now[0] + 2 / 3 * (m[0] - now[0]), now[1] + 2 / 3 * (m[1] - now[1]), e[0] + 2 / 3 * (m[0] - e[0]), e[1] + 2 / 3 * (m[1] - e[1]), *e); now = e
            else: c.close_path()
        c.restore(); c.fill(); at += (q.width - 6 * u / 1000) * em / u
    s.flush(); m = np.frombuffer(s.get_data(), np.uint8).reshape(H * s4, -1)[:, :W * s4].reshape(H, s4, W, s4).mean((1, 3))[..., None] / 255
    im = im * (1 - m) + np.array(ink) * m
    p = np.array(Image.fromarray(logo, 'RGBA').convert('RGBa').resize((side, side), Image.LANCZOS)).astype(float); l = round(left)
    part = im[28:28 + side, l:l + side]; part[:] = part * (1 - p[..., 3:] / 255) + p[..., :3]
    return Image.fromarray(im.clip(0, 255).round().astype(np.uint8), 'RGB')


def flat():
    """The same contours without the light, for places that scale. No font, no filter, nothing loaded."""
    paint = lambda k: '#%02x%02x%02x' % k
    used = dict.fromkeys(k for k, *_ in EDGE + PLATES + DOTS)
    ramps = ''.join(f'<linearGradient id="{k}" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="600" y2="1200"><stop stop-color="{paint(INK[k][0])}"/><stop offset="1" stop-color="{paint(INK[k][1])}"/></linearGradient>\n' for k in used)
    tight = lambda p: re.sub(r' ?([MLCZ]) ?', r'\1', p)
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 1000" role="img" aria-label="Tailorbird">\n<defs>\n' + ramps
            + f'<clipPath id="body"><path d="{tight(BODY)}"/></clipPath>\n</defs>\n'
            + ''.join(f'<path d="{tight(BODY)}" fill="url(#{k})" stroke="url(#{k})" stroke-width="{2 * w}" stroke-miterlimit="4.5"/>\n' for k, w in EDGE)
            + '<g clip-path="url(#body)">\n' + ''.join(f'<path d="{tight(p)}" fill="url(#{k})"/>\n' for k, p in PLATES) + '</g>\n'
            + ''.join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="url(#{k})"/>\n' for k, x, y, r in DOTS) + '</svg>\n')


if __name__ == '__main__':
    if len(sys.argv) != 2: sys.exit(__doc__)
    logo = emblem(); Image.fromarray(logo, 'RGBA').save('mascot.png')
    Image.fromarray(logo, 'RGBA').convert('RGBa').resize((64, 64), Image.LANCZOS).convert('RGBA').save('icon.png')
    for dark in (False, True): wordmark(logo, sys.argv[1], dark).save('dark.png' if dark else 'light.png')
    with open('mark.svg', 'w', newline='\n') as f: f.write(flat())
    with open('SHA256SUMS', 'w', newline='\n') as f:
        for n in ('mascot.png', 'icon.png', 'light.png', 'dark.png', 'mark.svg'): f.write(f'{hashlib.sha256(open(n, "rb").read()).hexdigest()}  {n}\n')
