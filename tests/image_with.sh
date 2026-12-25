#!/bin/sh
# An image whose first program is a test, which then starts the system. usage: image_with.sh HUMBOLDT KERNEL.canary tests/programs/X.txt OUT.img
cd "$(dirname "$0")/.." || exit 1
sed "s|^program start programs/start.txt|program start $3\nprogram start_ programs/start.txt|" system.txt > with.list
cp "$2" kernel.canary; trap 'rm -f with.list' EXIT
"$1" run build.txt with.list --read . --allow programs --allow log --memory 1800000000 --steps 1000000000000 --output "$4" > /tmp/with.build 2>&1 || { tail -3 /tmp/with.build; exit 1; }
