#!/usr/bin/env python3
"""Exercise the shipped Guide logic with Humboldt and a fixed-width test font.

From the OS tree, run python3 tests/guide/host.py ../humboldt/humboldt.
The guest test covers actual fonts, system files, focus and display input.
"""
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
H = sys.argv[1] if len(sys.argv) > 1 else os.getenv('HUMBOLDT', ROOT.parent / 'humboldt/humboldt')


def harness():
    def library(name, funcs):
        t = (ROOT / 'lib' / (name + '.txt')).read_text(encoding='utf8')
        parts = re.split(r'(?=^(?:fn|const) )', t, flags=re.M)
        return ''.join(p for p in parts if p.startswith('const ') or
                       p.startswith('fn ') and p[3:p.index('(')] in funcs.split())

    src = (ROOT / 'programs/guide.txt').read_text(encoding='utf8')
    src = re.sub(r'^fn main\(\) \{.*?^\}\n', '', src[src.index('const '):], flags=re.M | re.S)
    read = 'd = host(5, 12, nth(FROM, i), 0)'
    if src.count(read) != 1 or src.count('fn turn_to(s, i)') != 1:
        raise ValueError('Guide page loading changed')
    src = src.replace('fn turn_to(s, i)', 'fn load_input(s, i, d)').replace(
        read, 'if kind(d) == 0 { d = sample(nth(FROM, i)) }')
    return ('use words\nconst SCREEN = 2\n' + library('screen', '') +
            library('draw', 'box bx by bw bh xy within larger smaller common character mix fitting moved') +
            library('gui', 'key chord again wheel hot pressed clicked held scroll line_of line_set '
                    'line_text line_keys line_put utf8 before line_fits') +
            src + STUBS)


STUBS = r"""
# Renderer and files are simulated. The search field uses real key handling.
fn clear(g) { g[G_C][C_CLIP] = box(0, 0, g[G_WIDE], g[G_HIGH]) g[G_C][0] = 0 }
fn show(g) {}
fn face(g, f) {}
fn width(c, s) { return len(s) * 8 }
fn tint(g, i) { return i }
fn text(c, p, t, k) {}
fn left(c, b, t, k) {}
fn centred(c, b, t, k) {}
fn fill(c, b, k) { if k == T_CHOSEN and common(c[C_CLIP], b) != 0 { c[0] = c[0] + 1 } }
fn pill(c, b, k, r) {}
fn button(g, b, t) { return 0 }
fn ask(a, b, c, d) { return "" }
fn field(g, b, f, hint) { if g[G_FIELD] == f { return line_keys(g, f) } return 0 }
fn turn_to(s, i) { load_input(s, i, nil) }
fn sample(path) {
    if path == "pages/1.txt" { return "One\nTwo\nThree\nFour\nFive\nSix\nSeven\nEight\nNine\nTen\nPower | battery\nMore words\nBATTERY\n" }
    if path == "pages/2.txt" { return "" }
    if path == "lib/gui.txt" { return nil }
    return path
}
fn push_key(g, s, k, ch) {
    g[G_KEY] = k
    g[G_CHAR] = ch
    g[G_EVENT] = E_KEY
    picture(g, s)
}
fn type_in(g, s, t) { for i in 0 .. len(t) { push_key(g, s, 0, t[i]) } }
fn control(g, s, ch) {
    g[G_KEYS] = CTRL
    push_key(g, s, 0, ch)
    g[G_KEYS] = 0
}
fn check(name, ok) { if not ok { put(name, "\n") } }
fn exercise(g, s) {
    turn_to(s, 0)
    push_key(g, s, K_LEFT, 0)
    check("missing", s[S_PAGE] == 5 and starts(s[S_TEXT], "This page is unavailable"))
    for i in 0 .. 6 {
        push_key(g, s, K_RIGHT, 0)
        check("all-topics", s[S_PAGE] == i and s[S_AT] == 0)
        if i == 1 { check("empty", starts(s[S_TEXT], "This page is unavailable")) }
    }
    push_key(g, s, K_RIGHT, 0)
    push_key(g, s, K_PAGEDOWN, 0)
    check("pgdn", s[S_AT] > 0)
    push_key(g, s, K_PAGEUP, 0)
    check("pgup", s[S_AT] == 0)
    push_key(g, s, K_END, 0)
    check("end", s[S_AT] == s[S_LONG] - (g[G_HIGH] - 44))
    push_key(g, s, K_HOME, 0)
    push_key(g, s, K_DOWN, 0)
    check("down", s[S_AT] == 40)
    push_key(g, s, K_UP, 0)
    check("up", s[S_AT] == 0)
    control(g, s, 'f')
    check("find", s[S_OPEN] and s[S_AT] == 0)
    type_in(g, s, "no match")
    push_key(g, s, K_ENTER, 0)
    push_key(g, s, K_ENTER, 0)
    check("miss", s[S_HIT] == -2 and s[S_AT] == 0)
    control(g, s, 'a')
    type_in(g, s, "BaTtErY")
    push_key(g, s, K_LEFT, 0)
    check("caret", s[S_PAGE] == 0 and s[S_FIND][L_AT] == 6)
    push_key(g, s, K_ENTER, 0)
    first = s[S_HIT]
    check("hit", first > 0 and s[S_AT] > 0 and g[G_C][0] > 0)
    g[G_WIDE] = 810
    push_key(g, s, 0, 0)
    check("resize", s[S_HIT] == first and g[G_C][0] > 0)
    push_key(g, s, K_ENTER, 0)
    check("next", s[S_HIT] > first and g[G_C][0] > 0)
    push_key(g, s, K_ENTER, 0)
    check("wrap", s[S_HIT] == first)
    push_key(g, s, K_ESC, 0)
    check("escape", not s[S_OPEN] and g[G_C][0] == 0)
    push_key(g, s, K_RIGHT, 0)
    check("reset", s[S_PAGE] == 1 and s[S_HIT] == -1 and len(line_text(s[S_FIND])) == 0)
    control(g, s, 'f')
    type_in(g, s, "battery")
    push_key(g, s, K_ENTER, 0)
    check("old page", s[S_HIT] == -2)
    put("done\n")
}
fn main(t, p, w, times) {
    g = list(25)
    for i in 0 .. len(g) { g[i] = 0 }
    g[G_C] = list(12)
    g[G_C][C_SCALE] = 4
    g[G_HOTS] = bytes(2048)
    g[G_WIDE] = 240
    g[G_HIGH] = 128
    s = guide_state()
    if kind(p) == 0 { exercise(g, s) return 0 }
    load_input(s, number(p), t)
    for i in 0 .. number(times) { layout(g, s, 320 + i) }
    layout(g, s, number(w))
    header = bytes(8)
    set8(header, 0, s[S_LONG])
    put(header)
    put(s[S_ROWS][0 : s[S_COUNT] * 24])
    return 0
}
"""


def run(*args, data=b''):
    p = subprocess.run([H, *args], input=data, capture_output=True, timeout=25)
    if p.returncode:
        raise SystemExit((p.stderr + p.stdout).decode(errors='replace'))
    return p.stdout


def require(test, label):
    if not test:
        raise AssertionError(label)


def rows(program, data, topic, width, repeats=0):
    out = run('run', program, '-', f'={topic}', f'={width}', f'={repeats}', '--memory', '6000000', data=data)
    total, = struct.unpack('<Q', out[:8])
    last = 0
    boxes = []
    markers = b'\n' if topic >= 3 else b' #|\n'
    for start, end, x, _, available, style, y in struct.iter_unpack('<IIhhHHQ', out[8:]):
        fragment = data[start:end]
        fragment.decode('utf8')
        require(last <= start < end <= len(data), 'bad source offset')
        require(not data[last:start].strip(markers), 'omitted text')
        require(8 * len(fragment) <= available and 0 <= x < x + available <= width - 12, 'width')
        bottom = y + [23, 42, 34, 23, 19][style]
        require(bottom <= total, 'height')
        boxes.append((x, y, x + available, bottom, style))
        last = end
    require(not data[last:].strip(markers), 'last line lost')
    previous = []
    for x, y, right, bottom, _ in sorted(boxes, key=lambda b: b[1]):
        previous = [b for b in previous if b[2] > y]
        require(all(r <= x or left >= right for left, r, _ in previous), 'overlap')
        previous.append((x, right, bottom))
    return boxes


def main():
    with TemporaryDirectory() as directory:
        folder = Path(directory)
        shutil.copy(ROOT / 'lib/words.txt', folder)
        program = folder / 'host.txt'
        source = harness()
        program.write_text(source, encoding='utf8')
        actual = run('run', program)
        require(actual == b'done\n', actual)
        topics = [(ROOT / f'guide/{i}.txt').read_bytes() for i in (1, 2, 3)]
        topics += [run('table'), (ROOT / 'lib/os.txt').read_bytes(), (ROOT / 'lib/gui.txt').read_bytes()]
        for i, data in enumerate(topics):
            for width in [160, 320, 504, 624, 1024]:
                require(rows(program, data, i, width), f'empty topic {i} at {width}')
        # Each width must reuse memory. A new lifetime-long buffer per update
        # exhausts this allowance before the last resize of the GUI chapter.
        require(rows(program, topics[5], 5, 624, 32) == rows(program, topics[5], 5, 624), 'resize drift')
        require(len(rows(program, b'one\n' * 33000, 5, 320)) == 33000, 'row buffer growth')
        sample = ('shortcut | useful instructions\n# ' + 'a' * 81 + '\n    ' + 'ä' * 53 + '\nLast').encode()
        small = rows(program, sample, 0, 320)
        wide = rows(program, sample, 0, 504)
        require(small[0][1] < small[1][1] and wide[0][1] == wide[1][1], 'column placement')
        for old, new, expected in [
            ('if key(g, K_END)', 'if 0', b'end\ndone\n'),
            ('if key(g, K_DOWN)', 'if 0', b'down\ndone\n'),
            ('if key(g, K_PAGEUP)', 'if 0', b'pgup\ndone\n'),
            ('s[S_TEXT][0 : s[S_SIZE]], q', 's[S_TEXT], q', b'old page\ndone\n'),
            ('if hit < 0 and last >= 0', 'if 0', b'wrap\ndone\n'),
            ('if s[S_OPEN] and s[S_HIT] >= 0 { highlight', 'if 0 { highlight', b'hit\nresize\nnext\ndone\n'),
        ]:
            require(source.count(old) == 1, old)
            program.write_text(source.replace(old, new), encoding='utf8')
            require(run('run', program) == expected, old)
        print('PASS six topics at five widths, columns, UTF-8, final line, keyboard, find, '
              '32 resizes within 6 MB, 33000 rows and six omission controls')


if __name__ == '__main__':
    main()
