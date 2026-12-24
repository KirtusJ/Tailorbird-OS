#!/bin/sh
# A program in a stall tries 68 ways out of it, in the whole system. usage: hostile.sh HUMBOLDT KERNEL.canary
cd "$(dirname "$0")/.." || exit 1
sed 's|^program start programs/start.txt|program start tests/programs/hostile.txt\nprogram start_ programs/start.txt\nprogram intruder tests/programs/intruder.txt|' system.txt > hostile.list
cp "$2" kernel.canary; trap 'rm -f hostile.list' EXIT
"$1" run build.txt hostile.list --read . --allow programs --allow log --memory 1800000000 --steps 1000000000000 --output /tmp/hostile.img || exit 1
cd tests && python3 vm.py /tmp/hostile.img "r:HOSTILE DONE" | tr -d "\r" > /tmp/hostile.out; grep "^try" /tmp/hostile.out
n=$(grep -c "^try" /tmp/hostile.out); echo "$n tries, $(grep -c "OUT\|BROKEN\|NOT STARTED\|does not end" /tmp/hostile.out) of them wrong"
grep -q "HOSTILE DONE" /tmp/hostile.out && ! grep -q "OUT\|BROKEN\|NOT STARTED\|does not end" /tmp/hostile.out
