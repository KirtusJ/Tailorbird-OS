"""Run python3 tests/brand/taylor.py IMAGE with Pillow, QEMU and OVMF.
Append --short to drag the window down to a 510 by 400 client area and check settings.
The snapshot is offline. OUT receives screenshots for visual review and a serial log.
"""
import re
import sys
import time
from pathlib import Path

from PIL import ImageChops

sys.path.append(str(Path(__file__).resolve().parents[1]))
import vm


def changed(a, b, box):
    delta = ImageChops.difference(a.crop(box), b.crop(box))
    return sum(delta.convert('L').histogram()[16:])


def has_submit(frame):
    # The gold action stays visible below the field in the narrow layout.
    button = frame.crop((348, 700, 493, 748))
    colors = button.getcolors(button.width * button.height)
    return sum(n for n, (r, g, b) in colors if r > 220 and 165 < g < 220 and b < 80) > 3000


def main(image):
    v = vm.VM(vm.disk(image), name='taylor-brand', memory=448, vga='none',
              more='-device VGA,xres=1024,yres=768,vgamem_mb=64 -nic none')
    v.x, v.y = 512, 384

    def shot(tag):
        time.sleep(.9)
        frame = v.picture().convert('RGB')
        frame.save(v.name + '-' + tag + '.png')
        assert frame.size == (1024, 768), frame.size
        return frame

    try:
        assert v.until('ready after', 90), v.log()
        time.sleep(2)
        desktop = shot('desktop')
        v.open('tailorbird')
        # Opening can take another frame under TCG.
        time.sleep(1.8)
        full = shot('app')
        if '--short' in sys.argv:
            v.drag(1002, 725, 512, 465)
            shot('resized')
            v.click(372, 96)
            models = shot('models')
            v.click(508, 447)
            bottom = shot('models-bottom')
            # Keep it is the teal button at the foot of the form.
            def keep(frame):
                area = frame.crop((18, 399, 177, 451))
                return sum(n for n, (r, g, b) in area.getcolors(area.width * area.height)
                           if r < 100 and 160 < g < 210 and b > 190)
            assert keep(models) < 100 and keep(bottom) > 3000, 'model settings inaccessible'
            v.click(250, 94)
            presence = shot('presence')
            v.click(508, 447)
            motion = shot('motion')
            assert changed(presence, motion, (20, 150, 490, 440)) > 15000, 'presence page stuck'
            v.click(190, 94)
            v.key('meta_l-left')
            assert has_submit(shot('back')), 'did not return to Taylor'
            assert v.on() and 'does not answer' not in v.log(), v.log()
            print('Taylor short settings and return passed', v.name)
            return
        v.key('meta_l-left')
        half = shot('half')
        v.click(106, 206)  # Check storage
        card = shot('card')
        # Compare the rendered draft to the same text typed in this guest.
        v.key('ctrl-a')
        v.type('system check')
        typed = shot('typed')
        v.key('ctrl-a')
        v.type('system help')
        edited = shot('edited')
        v.key('ret')
        reply = shot('help')
        v.key('alt-f4')
        closed = shot('closed')
        v.key('meta_l')
        menu = shot('menu')

        right = (550, 100, 980, 680)
        prompt = (30, 662, 470, 694)
        talk = (24, 456, 485, 640)
        assert changed(desktop, full, right) > 100000, 'Taylor did not open'
        assert changed(desktop, half, right) < 1000, 'window did not snap left'
        assert has_submit(half) and has_submit(reply), 'missing Tell Taylor button'
        assert changed(half, card, prompt) > 150, 'card did not fill the field'
        assert changed(card, typed, prompt) < 60, 'expected system check'
        assert changed(card, edited, prompt) > 60, 'prompt did not change'
        for frame in (card, typed, edited):
            assert changed(half, frame, talk) < 50, 'submitted before Enter'
        assert changed(edited, reply, talk) > 1000, 'no visible answer'
        assert changed(half, reply, prompt) < 60, 'submitted prompt did not clear'
        assert changed(desktop, closed, talk) < 1000, 'window did not close'
        assert changed(closed, menu, (0, 40, 512, 750)) > 10000, 'desktop unresponsive'
        assert v.on() and not re.search(r' stopped: (?!0\b|43\b|44\b)|does not answer|gate is shut', v.log()), v.log()
        print('Taylor launch, snap, draft, edit, submit and close passed', v.name)
    finally:
        v.end()


if __name__ == '__main__':
    main(sys.argv[1])
