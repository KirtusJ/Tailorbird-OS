#!/bin/sh
# A server that answers the same message twice, while who asked stands in its line again. Nobody may be lost by that. usage: twice.sh HUMBOLDT KERNEL.canary
cd "$(dirname "$0")/.." || exit 1
cmp -s "$2" kernel.canary || cp "$2" kernel.canary
sed 's|^program start programs/start.txt|program start tests/programs/twice.txt\nprogram start_ programs/start.txt|' system.txt > twice.list; trap 'rm -f twice.list' EXIT
"$1" run build.txt twice.list --read . --allow programs --allow log --memory 1800000000 --steps 1000000000000 --output /tmp/twice.img > /tmp/twice.build 2>&1 || { tail -3 /tmp/twice.build; exit 1; }
D=/tmp/twice.out.d; rm -rf $D; (cd tests && OUT=$D WAIT=${WAIT:-90} python3 vm.py /tmp/twice.img "r:TWICE: end" > /dev/null)
tr -d "\r" < $D/vm.log | grep -a "TWICE\|^client\|^bystander\|stopped" > /tmp/twice.out; cat /tmp/twice.out
a=$(grep -ac "^client . is done, wrong answers: 0" /tmp/twice.out); b=$(grep -ac "^bystander .* is done" /tmp/twice.out)
echo "$a of 3 clients and $b of 2 bystanders came to their end"; [ "$a" = 3 ] && [ "$b" = 2 ]
