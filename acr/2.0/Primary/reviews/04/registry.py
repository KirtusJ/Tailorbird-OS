import json, tempfile, shutil, subprocess, sys, re
from pathlib import Path
root=Path(sys.argv[1])
h=Path(sys.argv[2])
with tempfile.TemporaryDirectory() as w:
 d=Path(w)
 for i in ("os","words","files","json","sha","shop"):
  shutil.copyfile(root / "lib" / (i+'.txt'),d/(i+'.txt'))
 ix=(root/'store/index.json').read_bytes()
 (d/'catalog').write_bytes(ix)
 body="""use shop
fn main(index, l) {
    if kind(shop_published(index, l)) != 2 { put("refused") return 0 }
    put("accepted")
}
"""
 (d/'probe.txt').write_text(body)
 subprocess.run([h,'make','probe.txt','probe.hb'],cwd=d,check=True)
 packs=json.loads(ix)['packages']
 good=[f"{p['name']}|{p['version']}|{p['title']}|app|{p['about']}|own|{p['memory']}||app.icon\n".encode() for p in packs]
 cases=[(b'',True),(good[0],True),(b''.join(good),True),(b''.join(reversed(good)),True),(good[1][:-1],False),(good[0]*2,False),(good[2].replace(b'Tally',b'Counter'),False),(good[1]+b'other\n',False),(b'\n',False)]
 for l,valid in cases:
  (d/'list').write_bytes(l)
  answer=subprocess.check_output([h,'run','probe.hb','catalog','list'],cwd=d)
  assert answer==(b'accepted' if valid else b'refused'),(valid,l,answer)
 print('PASS 4 valid lists, 5 damaged lists, real shared Shop registry function.')
