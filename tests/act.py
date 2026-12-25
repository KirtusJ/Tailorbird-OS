"act.py IMAGE WxH NAME ACTIONS: open:PROGRAM key:K type:T click:X,Y wait:N shot:NAME wheel:N"
import sys,time,os
sys.path.insert(0,'/home/claude/tailorbird-os/tests'); os.environ.setdefault('OUT','/tmp/look')
from vm import *
img,size,name=sys.argv[1:4]; w,h=map(int,size.split('x'))
v=VM(disk(img),name=name,memory=int(os.environ.get('MEM','3000')),vga='none',more=(f' -device VGA,xres={w},yres={h},vgamem_mb=64' if w%8==0 else f' -device virtio-vga,xres={w},yres={h}')+os.environ.get('MORE',USER)); v.x,v.y=w//2,h//2
print('ready',v.until('ready after',120)); time.sleep(3)
for a in sys.argv[4:]:
    k,_,x=a.partition(':')
    if k=='open': v.open(x); time.sleep(1)
    if k=='key': v.key(x)
    if k=='type': v.type(x)
    if k=='click': v.click(*map(int,x.split(',')))
    if k=='rclick': v.click(*map(int,x.split(',')),b=2)
    if k=='move': v.move(*map(int,x.split(',')))
    if k=='drag': v.drag(*map(int,x.split(',')))
    if k=='wait': time.sleep(float(x))
    if k=='wheel': [v.do('mouse_move 0 0 '+('1' if int(x)<0 else '-1')) for _ in range(abs(int(x)))]
    if k=='shot': time.sleep(.6); v.picture().save(f'/tmp/look/{name}-{x}.png')
    if k=='log': print(v.log()[-int(x):])
print([l for l in v.log().splitlines() if 'stopped' in l])
