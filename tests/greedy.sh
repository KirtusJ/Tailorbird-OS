#!/bin/sh
# Greedy programs in a stall, sixteen kinds. What does everybody else notice? Longest waits in milliseconds. usage: greedy.sh HUMBOLDT KERNEL.canary [MOST]
cd "$(dirname "$0")/.." || exit 1
sed 's|^program start programs/start.txt|program start tests/programs/greedy.txt\nprogram start_ programs/start.txt\nprogram hog tests/programs/hog.txt|' system.txt > greedy.list
cmp -s "$2" kernel.canary || cp "$2" kernel.canary; trap 'rm -f greedy.list' EXIT
"$1" run build.txt greedy.list --read . --allow programs --allow log --memory 1800000000 --steps 1000000000000 --output /tmp/greedy.img > /tmp/greedy.build 2>&1 || { tail -3 /tmp/greedy.build; exit 1; }
D=/tmp/greedy.out.d; rm -rf $D; cd tests && OUT=$D WAIT=${WAIT:-500} python3 vm.py /tmp/greedy.img "r:GREEDY DONE" > /dev/null
tr -d "\r" < $D/vm.log | sed 's/\(greedy \)\{3,\}/\n/g' > /tmp/greedy.out; grep -a "^greedy .*files\|hog got\|stopped\|started again\|GREEDY DONE" /tmp/greedy.out
python3 - "${3:-1000}" <<'P'
import re,sys
def near(r):
    m=re.search(r'font (\d+) of (\d+)$',r); return m and abs(int(m[1])-int(m[2]))<=3      # the nearest size, when there are too many
t=open('/tmp/greedy.out',errors='replace').read(); l=re.findall(r'^greedy (.*?): (files.*)$',t,re.M); bad=0
for n,r in l:
    if 'REFUSED' in r or not near(r) or any(int(x)>int(sys.argv[1]) for x in re.findall(r'(?:files|window|desk|disk|memory) (\d+)',r)): bad+=1; print('NOT GOOD',n,r)
print(len(l),'of 33 rounds,',bad,'not good'); sys.exit(bad>0 or len(l)!=33 or 'GREEDY DONE' not in t)
P
