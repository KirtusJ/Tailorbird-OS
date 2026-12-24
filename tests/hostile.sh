#!/bin/sh
# Programs try many ways out: from a stall, and as an ordinary program that asks for more than it has. usage: hostile.sh HUMBOLDT KERNEL.canary
cd "$(dirname "$0")/.." || exit 1
sed 's|^program start programs/start.txt|program start tests/programs/hostile.txt\nprogram start_ programs/start.txt\nprogram intruder tests/programs/intruder.txt|' system.txt > hostile.list
cmp -s "$2" kernel.canary || cp "$2" kernel.canary; trap 'rm -f hostile.list' EXIT
"$1" run build.txt hostile.list --read . --allow programs --allow log --memory 1800000000 --steps 1000000000000 --output /tmp/hostile.img > /tmp/hostile.build 2>&1 || { tail -3 /tmp/hostile.build; exit 1; }
# the whole log, and not only its end
D=/tmp/hostile.out.d; rm -rf $D; cd tests && OUT=$D WAIT=${WAIT:-400} python3 vm.py /tmp/hostile.img "r:HOSTILE DONE" > /dev/null
tr -d "\r" < $D/vm.log > /tmp/hostile.out; grep -a "^try\|stopped" /tmp/hostile.out | grep -v "intruder stopped: 39"; grep -a "stopped" /tmp/hostile.out | grep -vq "intruder" && { echo "a part of the system stopped"; exit 1; }
n=$(grep -ac "^try" /tmp/hostile.out); all=$(grep -ao "HOSTILE DONE: [0-9]*" /tmp/hostile.out | grep -o "[0-9]*")
bad=$(grep -ac "^try.*\(OUT\|BROKEN\|NOT STARTED\|does not end\)" /tmp/hostile.out); echo "$n of ${all:-?} tries seen, $bad of them wrong"
[ "$n" = "$all" ] && [ "$bad" = 0 ] && [ "$n" -gt 60 ]
