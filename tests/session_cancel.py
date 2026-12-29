"""Cancel a pending desk exit after declining a dirty editor close. No VM or disk writes."""
import os,re,sys,subprocess,tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
H=Path(sys.argv[1] if len(sys.argv)>1 else os.environ['HUMBOLDT']).resolve()

def function(path,name):
    src=(ROOT/path).read_text(encoding='utf8')
    m=re.search(r'^fn '+name+r'\(.*?^}\n',src,re.S|re.M)
    if not m: raise ValueError(name)
    return m.group()

def main():
    desk='programs/desk.txt'
    draw=function('programs/drawing.txt','question')
    mac=function('macaw/macaw.txt','ma_card_asks')
    if 'KEEP_OPEN' not in draw or 'ma_keep_open(l)' not in mac or mac.count('ma_keep_open(l)')!=2:
        raise ValueError('A dirty editor does not signal cancelled close or save')
    src=''.join(function(desk,n) for n in ('app','piece_of','cancel_exit'))
    src+="""
const D_KIDS = 0
const D_APPS = 1
const D_LEAVES = 2
const D_UNTIL = 3
const D_NOTE = 4
fn note_off(s) { s[D_NOTE] = 0 }
fn main(rows) {
    s = list(5)
    s[D_KIDS] = bytes(16)
    s[D_APPS] = rows
    for i in 0 .. 5 {
        set8(s[D_KIDS], 8, i)
        for phase in 0 .. 9 {
            if phase == 4 { continue }
            s[D_LEAVES] = phase
            s[D_UNTIL] = 45
            s[D_NOTE] = 1
            cancel_exit(s, 0)
            if phase > 0 and i < 3 {
                if s[D_LEAVES] or s[D_UNTIL] or s[D_NOTE] { stop("declined exit remains pending") }
            } else {
                if s[D_LEAVES] != phase or s[D_UNTIL] != 45 or s[D_NOTE] != 1 { stop("unrelated state changed") }
            }
        }
    }
    put("ok")
}
"""
    dialogs=draw+mac+function('macaw/macaw.txt','ma_keep_open')+r"""
const G_C = 0
const G_WIDE = 1
const T_SHADE = 0
const T_LINE = 0
const T_INK = 0
const SANS = 0
const S_ASKS = 2
const DESK = 4
const KEEP_OPEN = 16
const K_ESC = 1
const K_ENTER = 28
const mc_C_THEN = 0
const mc_W_G = 0
const mc_Z_INK = 0
data MC_T = "MACAW"
fn ask(code, a, b, c) { if code != (4 | 16 << 8) { stop("wrong signal") } put("k") }
fn bx(b) { return 0 }
fn by(b) { return 0 }
fn bw(b) { return 0 }
fn bh(b) { return 0 }
fn box(x, y, w, h) { return x }
fn fill(c, b, t) {}
fn face(g, f) {}
fn left(c, b, txt, t) {}
fn tint(g, t) { return 0 }
fn button(g, b, t) { return g[2] == b }
fn main_button(g, b, t) { return g[2] == b }
fn key(g, k) { return g[3] == k }
fn save(s) { return s[1] }
fn again(g) {}
fn ma_card_gone(s) {}
fn ma_act(s, then) { put("a") }
fn ma_button(g, b, t, z) { return g[2] == b }
fn ma_save(s, k) { return s[1] }
fn main() {
    g = list(4)
    g[0] = 0 g[1] = 900 g[2] = 0 g[3] = 0
    s = list(3)
    s[0] = g s[1] = 0 s[2] = 1
    g[2] = 526 question(g, s, 0)
    g[2] = 0 g[3] = K_ESC s[2] = 1 question(g, s, 0)
    g[3] = 0 g[2] = 210 s[2] = 1 question(g, s, 0)
    s[1] = 1 s[2] = 1 question(g, s, 0)
    if s[2] != 2 { stop("save did not close") }
    g[2] = 348 s[2] = 1 question(g, s, 0)
    if s[2] != 2 { stop("discard did not close") }
    put("|")
    g[2] = 0 g[3] = K_ESC
    l = list(1)
    l[0] = "MACAW"
    ma_card_asks(s, l, 0)
    g[3] = K_ENTER s[1] = 0 ma_card_asks(s, l, 0)
    s[1] = 1 ma_card_asks(s, l, 0)
    g[3] = K_ESC l[0] = "open" ma_card_asks(s, l, 0)
}
"""
    # Preserve the close-action comparison while substituting a compact string table.
    dialogs=re.sub(r'MC_T\[([0-9]+) : ([0-9]+)\]', lambda m:'"MACAW"' if m.groups()==('7486','7491') else '"label"',dialogs)
    with tempfile.TemporaryDirectory() as t:
        d=Path(t)
        (d/'exit.txt').write_text(src)
        (d/'cases').write_bytes(b'text|Editor\ndrawing|Drawing\nmacaw|Macaw\nother|Other\n')
        result=subprocess.check_output([H,'run','exit.txt','cases'],cwd=t,timeout=30)
        if result!=b'ok':raise ValueError(result)
        (d/'dialogs.txt').write_text(dialogs)
        log=subprocess.check_output([H,'run','dialogs.txt'],cwd=t,timeout=30)
        if log!=b'kkk|kka':raise ValueError(log)
    print('40 desk exit state combinations passed. Drawing and Macaw dialog actions passed.')

if __name__=='__main__': main()
