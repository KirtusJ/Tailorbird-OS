#!/bin/sh
# An image that starts without a desk, for tests that speak with it in lines. usage: console.sh HUMBOLDT KERNEL.canary OUT.img
cd "$(dirname "$0")/.." || exit 1
{ cat system.txt; echo "file new/settings/start tests/console/start"; echo "file new/settings/models tests/console/models"; } > console.list
cmp -s "$2" kernel.canary || cp "$2" kernel.canary; trap 'rm -f console.list' EXIT
"$1" run build.txt console.list --read . --allow programs --allow log --memory 1800000000 --steps 1000000000000 --output "$3" > /tmp/console.build 2>&1 || { tail -3 /tmp/console.build; exit 1; }
