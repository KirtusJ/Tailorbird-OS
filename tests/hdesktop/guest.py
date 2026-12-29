"""Two monitor sizes and two input paths on a disposable QEMU snapshot.

Run python3 tests/hdesktop/guest.py made.iso [nvme|usb|sata].
The runner requires an unmodified live image, QEMU, OVMF and Pillow.
"""
import argparse
import os
from pathlib import Path
import sys
import time

sys.path.append(str(Path(__file__).resolve().parents[1]))
import vm

PROFILES = {
    "nvme": ("q35", "nvme", 1920, 1080, ""),
    "usb": ("q35,i8042=off", "virtio", 1280, 800,
            " -device qemu-xhci,id=x -device usb-kbd,bus=x.0 -device usb-mouse,bus=x.0"),
    "sata": ("pc", "ahci", 1280, 800, ""),
}


def run(image, name):
    machine, disk, w, h, inputs = PROFILES[name]
    display = f"-device VGA,xres={w},yres={h},vgamem_mb=16 -nic none"
    v = vm.VM(vm.disk(image, disk), more=display + inputs, machine=machine,
              memory=512, vga="none", name="window-" + name)
    v.x, v.y = w // 2, h // 2

    def observe(label, matches=None):
        end = time.monotonic() + 10
        while True:
            time.sleep(.5)
            im = v.picture()
            if im is None or im.size != (w, h):
                raise AssertionError(f"expected {w}x{h}, got {getattr(im, 'size', None)}")
            if matches is None or matches(im):
                print(name, label, "PASS", flush=True)
                if os.environ.get("KEEP_SHOTS"):
                    im.save(v.name + "-" + label + ".png")
                return im
            if time.monotonic() >= end:
                im.save(v.name + "-failed-" + label + ".png")
                raise AssertionError(f"{label} failed. See {v.name}-failed-{label}.png")

    # Compare both sides of the client area away from text and title controls.
    def sides(im):
        return tuple(im.getpixel((x, h // 3)) for x in (48, w - 48))

    try:
        if not v.until("ready after", 120):
            raise RuntimeError(v.log()[-500:])
        if name == "usb" and not all(device in v.log() for device in
                                     ("QEMU USB Keyboard", "QEMU USB Mouse")):
            raise AssertionError("USB input devices missing from the startup log")
        time.sleep(3)
        v.open("calculator")
        # On a new live desktop at 100% scale these sample the right edge
        # of each app button, away from the name and the clock.
        chips = (270, 440, 610)
        first = observe("calculator", lambda im: im.getpixel((270, 10)) != im.getpixel((440, 10)))
        active = first.getpixel((270, 10))
        empty = first.getpixel((440, 10))
        first.close()

        def front(im):
            return [x for x in chips if im.getpixel((x, 10)) == active]

        v.open("terminal")
        term = observe("terminal", lambda im: len(front(im)) == 1 and
                       all(im.getpixel((x, 10)) != empty for x in chips[:2]))
        x, = front(term)
        term.close()
        v.open("mockingbird")
        editor = observe("editor", lambda im: front(im) == [610])
        editor_front = front(editor)
        editor.close()
        v.key("alt-tab")
        normal = observe("previous", lambda im: front(im) == [x])
        v.key("meta_l-left")
        left = observe("left", lambda im: sides(im)[0] != sides(normal)[0]
                       and sides(im)[1] == sides(normal)[1])
        paper = sides(left)[0]
        for label in ("maximize", "stay-maximized"):
            v.key("meta_l-up")
            observe(label, lambda im: sides(im) == (paper, paper))
        v.key("meta_l-down")
        observe("restore", lambda im: sides(im) == sides(normal) and front(im) == [x])
        v.key("meta_l-down")
        observe("minimize", lambda im: front(im) == editor_front)
        v.click(x, 14)
        v.move(w // 2, 170)
        observe("bar-click", lambda im: front(im) == [x])
        v.key("meta_l-left")
        observe("left-again", lambda im: sides(im) == sides(left))
        v.drag(205, 48, w - 1, h // 3)
        v.move(w // 2, 170)
        observe("drag-right", lambda im: sides(im) == (sides(normal)[0], paper))
        v.key("alt-tab")
        observe("return-editor", lambda im: front(im) == editor_front)
        v.key("meta_l-left")
        # Both windows have the same page color. Only Mockingbird has the
        # shaded toolbar above it, so a single maximized page cannot pass.

        def split(im):
            return (sides(im) == (paper, paper) and front(im) == editor_front
                    and im.getpixel((360, 85)) != paper and im.getpixel((w - 200, 85)) == paper)

        observe("side-by-side", split)
        v.key("meta_l-d")
        observe("desktop", lambda im: sides(im) == sides(normal) and not front(im))
        v.key("meta_l-d")
        observe("restore-both", split)
        if not v.on() or "stopped unexpectedly" in v.log():
            raise AssertionError(v.log()[-500:])
    except (BrokenPipeError, EOFError) as error:
        raise RuntimeError(f"QEMU exited ({v.p.poll()}). {v.log()[-400:]}") from error
    finally:
        v.end()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image")
    parser.add_argument("profile", nargs="?", default="nvme", choices=PROFILES)
    args = parser.parse_args()
    run(args.image, args.profile)
