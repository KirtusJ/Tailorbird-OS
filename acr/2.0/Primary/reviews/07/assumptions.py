"""Static compatibility checks for the model-free release input."""
from pathlib import Path
import sys,struct,hashlib,re
run=Path(sys.argv[1])
os=run/'source'
image=run/'made.iso'
print('Image',hashlib.sha256(image.read_bytes()).hexdigest())
with image.open('rb') as f:
    f.seek(1024);array=f.read(384)
p=[struct.unpack_from('<QQ',array,i*128+32) for i in range(3)]
a,b=p[0]
assert a==2048 and (b-a+1)%2048==0
n=2 if p[2][0] else 1
assert p[n][0]==b+1
assert 0<(p[n][1]+1)*512<=image.stat().st_size
print('Release disk test dd start and length in MiB',a//2048,(b-a+1)//2048,'data LBA',p[n][0])
desk=(os/'programs/desk.txt').read_text()
top=int(re.search(r'const HIGH = (\d+)',desk)[1])+8
assert 'box(8, HIGH + 8,' in desk
for name,x in [('Restart',404),('Shut down',508)]:
    left,y,w,h=map(int,re.search(r'box\((\d+), (\d+), (\d+), (\d+)\), "'+name+'"',desk).groups())
    click=(8+x+48,38+538+17)
    assert 8+left<=click[0]<8+left+w and top+y<=click[1]<top+y+h
    print(name,'legacy mouse test inside button at 100%',click)
apps=[l.split('|') for l in (os/'assets/apps.txt').read_text().splitlines() if l and not l.startswith('#')]
def grade(row,s):
    title=row[1].lower();description=row[2].lower()
    if title.startswith(s):return 0
    if ' '+s in title:return 1
    if ' '+s in ' '+description:return 2
    if s in title or s in description:return 3
    return 4
for word,needle in [('term','terminal'),('terminal','terminal'),('clock','clock'),('drawing','drawing'),('text','text')]:
    chosen=min(apps,key=lambda row:grade(row,word))
    assert chosen[0]==needle,(word,chosen[0])
    print('Launcher',word,'resolves',needle)
assert (os/'programs/usb.txt').read_text().count('if w[W_HOW] == 1 { return w }')==1
print('One USB selection hook')
