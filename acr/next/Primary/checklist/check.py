"""Run beside the three package files. Arguments are Tailorbird checkout and trusted Humboldt."""
from pathlib import Path
import sys,os,json,shutil,re,subprocess,tempfile,hashlib
root=Path(sys.argv[1]).resolve()
h=Path(sys.argv[2]).resolve()
d=Path(__file__).resolve().parent
mock=r'''
fn ask(to, a, b, c) {
    if to == FILES | LIST << 8 { return "" }
    if to == FILES | CREATE_ONLY << 8 { if kind(read(a)) == 2 { return nil } return write(a,b) }
    if to == FILES | SPACE << 8 { b = bytes(17) b[16] = 1 return b }
    return nil
}'''
driver=r'''
fn ui_face(g,a){return 0}
fn ui_clear(g){return 0}
fn ui_show(g){if g[G_EVENT]==E_UP {g[G_ACTIVE]=0}}
fn ui_centred(c,b,t,k){return 0}
fn ui_left(c,b,t,k){return 0}
fn ui_pill(c,b,k,r){return 0}
fn ui_plate(c,b,k,r){return 0}
fn ui_fill(c,b,k){return 0}
fn ui_stroke(c,a,b,k){return 0}
fn ui_tint(g,k){return 0}
fn ui_hot(g,b){return 0}
fn ui_width(c,t){return len(t)}
fn ui_fitting(c,t,n){return t}
fn ui_flowing(g,b,t,k){return 0}
fn ui_link(g,b,t){return clicked(g,b)}
fn ui_button(g,b,t){return clicked(g,b)}
fn ui_main_button(g,b,t){return clicked(g,b)}
fn ui_field(g,b,f,t){if pressed(g,b) {g[G_FIELD]=f} if g[G_FIELD]==f {line_keys(g,f)} }
fn ui_scroll(g,b,i,n){return larger(0,smaller(i,(n & 0xffffffff)-(n >> 32)))}
fn hit(g,s,k,c){take(g,E_KEY | k << 8 | c << 16) checklist_frame(g,s)}
fn click_(g,s,x,y){
    p=x << 8 | y << 24 | 1 << 40
    take(g,E_DOWN | p) checklist_frame(g,s)
    take(g,E_UP | p) checklist_frame(g,s)
}
fn main(mode) {
    g=list(25) g[G_C]=list(12) g[G_C][C_SCALE]=4 g[G_WIDE]=464 g[G_HIGH]=452
    g[G_EVENT]=0 g[G_ACTIVE]=0 g[G_X]=0 g[G_Y]=0 g[G_FOCUS]=1
    if mode=="small" {g[G_WIDE]=316 g[G_HIGH]=260}
    s=start_list(g)
    if mode=="read" {return join(decimal(s[BLOCKED]), " ", decimal(s[N]), "\n")}
    if mode=="draft" {
        line_set(s[DRAFT],"Unsent")
        choose_row(g,s,0) begin_edit(g,s) line_set(s[EDITING],"Update")
        hit(g,s,K_ESC,0)
        put(line_text(s[DRAFT])," ",decimal(unsent(s))," ",label_of(s,0),"\n")
        return 0
    }
    if mode=="limit" {
        put(decimal(s[N])," ")
        line_set(s[DRAFT],"One more") hit(g,s,K_ENTER,13)
        put(decimal(s[N])," ",line_text(s[DRAFT]),"\n")
        return 0
    }
    if mode=="bad" {
        return join(decimal(kind(decode_list("bad")))," ",decimal(kind(decode_list("# Checklist\n- [ ] broken")))," ",decimal(good_text("\xff")),"\n")
    }
    if mode=="conflict" { write(PATH_, "# Checklist\n- [ ] Other\n") }
    line_set(s[DRAFT],"Milk")
    hit(g,s,K_ENTER,13)
    if mode=="conflict" or mode=="denied" {return join(decimal(s[N])," ",line_text(s[DRAFT])," ",decimal(s[BLOCKED]),"\n")}
    put(decimal(s[N])," ")
    hit(g,s,K_TAB,9) hit(g,s,57,32)
    put(decimal(s[ROWS][0][3])," ")
    hit(g,s,K_ENTER,13)
    line_set(s[EDITING],"Bread")
    hit(g,s,K_ENTER,13)
    put(label_of(s,0)," ")
    line_set(s[DRAFT],"Tea")
    click_(g,s,g[G_WIDE]-44,80)
    put(decimal(s[N])," ")
    click_(g,s,28,164)
    put(decimal(s[ROWS][1][3])," ")
    click_(g,s,g[G_WIDE]-44,166)
    put(decimal(s[ASKING])," ")
    hit(g,s,K_ESC,0) hit(g,s,K_DELETE,0) hit(g,s,K_ENTER,13)
    put(decimal(s[N])," ")
    click_(g,s,g[G_WIDE]-54,21)
    put(decimal(s[N]),"\n")
}'''
for f in json.loads((d/'package.json').read_bytes())['files']:
 data=(d/f['path']).read_bytes()
 assert f['size']==len(data) and hashlib.sha256(data).hexdigest()==f['sha256']
with tempfile.TemporaryDirectory(dir=d) as tmp:
 w=Path(tmp)
 for p in (root/'lib').glob('*.txt'):shutil.copyfile(p,w/p.name)
 code=(d/'main.txt').read_text('utf8')
 (w/'checklist.txt').write_text(code,encoding='utf8')
 def run(*args):
  return subprocess.run([h,*args],cwd=w,capture_output=True,check=True,timeout=30).stdout
 run('make','checklist.txt','app.hb')
 run('code','app.hb','app.eh')
 print('PASS package digests and compilation', (w/'app.hb').stat().st_size,(w/'app.eh').stat().st_size)
 lib=w/'os.txt'
 lib.write_text(re.sub(r'^fn ask\(.*$',lambda m:mock,lib.read_text('utf8'),flags=re.M),encoding='utf8')
 code=code.replace('fn main()', 'fn real_window()')
 for f in re.findall(r'^fn ui_(\w+)\(',driver,re.M):
  code=re.sub(r'\b'+f+r'\(', 'ui_'+f+'(',code)
 (w/'test.txt').write_bytes((code+driver).encode())
 own=w/'private'
 own.mkdir()
 path=own/'checklist.txt'
 denied=w/'denied'
 (denied/'checklist.txt').mkdir(parents=True)
 def test(mode,expected):
  p=subprocess.run([h,'run','test.txt','='+mode,'--allow','functions','--allow','time','--read',own,'--write',denied if mode=='denied' else own],cwd=w,capture_output=True,timeout=20)
  actual=p.stdout.decode().strip()
  if p.returncode or actual!=expected:raise ValueError((mode,actual,p.stderr[:600]))
  print('PASS',mode,actual)
 test('bad','0 0 0')
 test('normal','1 120 Bread 2 120 1 1 2')
 assert path.read_bytes()==b'# Checklist\n- [x] Bread\n- [x] Tea\n'
 test('read','0 2')
 test('draft','Unsent 1 Bread')
 path.unlink()
 test('small','1 120 Bread 2 120 1 1 2')
 assert path.read_bytes()==b'# Checklist\n- [x] Bread\n- [x] Tea\n'
 test('denied','2 Milk 0')
 test('conflict','2 Milk 1')
 assert path.read_bytes()==b'# Checklist\n- [ ] Other\n'
 data=b'# Checklist\n'+b'- [ ] Long task\n'*40
 path.write_bytes(data)
 test('limit','40 40 One more')
 assert path.read_bytes()==data
 for data in (b'',b'broken',b'# Checklist\n- [ ] \xff\n'):
  path.write_bytes(data)
  test('read','1 0')
  assert path.read_bytes()==data
