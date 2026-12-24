#!/bin/sh
# The functions in Canary that all programs share, in the whole system: results, speed, and wrong calls. usage: hall.sh HUMBOLDT KERNEL.canary
cd "$(dirname "$0")/.." || exit 1
sed 's|^program start programs/start.txt|program start tests/programs/hall.txt\nprogram start_ programs/start.txt\nprogram hall_try tests/programs/hall_try.txt|' system.txt > hall.list
cmp -s "$2" kernel.canary || cp "$2" kernel.canary; trap 'rm -f hall.list' EXIT
"$1" run build.txt hall.list --read . --allow programs --allow log --memory 1800000000 --steps 1000000000000 --output /tmp/hall.img > /tmp/hall.build 2>&1 || { tail -3 /tmp/hall.build; exit 1; }
D=/tmp/hall.out.d; rm -rf $D; cd tests && OUT=$D WAIT=${WAIT:-200} python3 vm.py /tmp/hall.img "r:HALL DONE" > /dev/null
tr -d "\r" < $D/vm.log | grep -a "^hall\|HALL DONE\|stopped" > /tmp/hall.out; cat /tmp/hall.out
python3 - <<'P'
import re,sys
t=open('/tmp/hall.out',errors='replace').read(); got={int(a):int(b) for a,b in re.findall(r'hall try (\d+): reason (\d+)',t)}
want={0:0,1:39,2:39,3:33,4:33,5:33,6:33,7:32,8:32,9:32,10:32,11:41,12:41,13:33,14:33,15:32,16:33,17:0,18:0,20:39,21:32}
bad=[(k,got.get(k),v) for k,v in want.items() if got.get(k)!=v]; bad+=[] if got.get(19) in (0,38) else [(19,got.get(19),'0 or 38')]
ok='1400 results, 0 wrong' in t and '2000 calls 0 wrong' in t and 'HALL DONE' in t and not bad; print('as it should be' if ok else f'WRONG {bad}'); sys.exit(not ok)
P
