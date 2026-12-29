"""Check a stock README launcher PNG without starting QEMU."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import sys

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from capture_launcher import MENU, SIZE, WALLPAPER, sample_rgb


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('png', nargs='?', default=ROOT / 'docs/launcher.png',
                        help='PNG file or - for stdin (default: docs/launcher.png)')
    parser.add_argument('--receipt', type=Path, help='also require byte identity with capture.json')
    args = parser.parse_args()
    try:
        data = sys.stdin.buffer.read() if args.png == '-' else Path(args.png).read_bytes()
        if args.receipt:
            receipt = json.loads(args.receipt.read_text(encoding='utf8'))
            if hashlib.sha256(data).hexdigest() != receipt['launcher.png']['sha256']:
                raise ValueError('PNG differs from the raw QEMU capture in the receipt')
        with Image.open(io.BytesIO(data)) as im:
            if im.format != 'PNG' or im.size != SIZE or im.n_frames != 1:
                raise ValueError('expected one 1280x800 PNG frame')
            if im.convert('RGBA').getchannel('A').getextrema() != (255, 255):
                raise ValueError('expected an opaque screenshot')
            sample = sample_rgb(im.convert('RGB').tobytes())
    except (OSError, ValueError, TypeError, KeyError, Image.DecompressionBombError) as err:
        sys.exit(f'FAIL: {err}')
    wallpaper = sample['wallpaper'] == WALLPAPER
    menu = sample['menu'] == MENU
    print(f"edges={sample['edges']} full_stock_wallpaper={wallpaper} open_stock_launcher={menu}")
    if not wallpaper or not menu:
        sys.exit('FAIL: expected the fully decoded wallpaper and open Tailorbird 2.0.0 launcher')


if __name__ == '__main__':
    main()
