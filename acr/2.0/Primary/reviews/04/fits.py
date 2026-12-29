import sys,re,tempfile,subprocess
from pathlib import Path
root=Path(sys.argv[1])
h=Path(sys.argv[2])
shop=(root/'lib/shop.txt').read_text()
worker=(root/'programs/shopper.txt').read_text()
head=''.join(x for x in shop.splitlines(True) if x.startswith(('fn shop_allocated(', 'data SHOP_DESCRIPTION ', 'data SHOP_PROGRAM ', 'data SHOP_ICON ')))
body=worker[worker.index('fn needed('):worker.index('fn add(')]
with tempfile.TemporaryDirectory() as tmp:
 d=Path(tmp)
 fixture="""const FILES = 1
const SPACE = 8
fn shop_same(path, d) { return 0 }
fn ask(to, a, b, c) { return read("status") }
fn main() {
   b = list(3)
   b[0] = bytes(500)
   b[1] = bytes(3700)
   b[2] = bytes(709)
   put(decimal(fits("/trial", b, bytes(100))))
}
"""
 (d/'fits.txt').write_text(head + body + fixture)
 subprocess.run([h,'make','fits.txt','fits.hb'],cwd=d,check=True)
 for free,k,ok in [(12288,1,False),(16383,1,False),(16384,1,True),(16384,2,False),(16384,3,False),(16384,0,True),(16384,4,True)]:
  (d/'status').write_bytes(bytes(8)+free.to_bytes(8,'little')+bytes([k]))
  a=subprocess.check_output([h,'run','fits.hb','--read','.'],cwd=d)
  assert a.strip()==(b'1' if ok else b'0'),(free,k,ok,a)
 print('PASS 7 Shop preflight cases, including 12288, 16383 and 16384 free bytes.')
