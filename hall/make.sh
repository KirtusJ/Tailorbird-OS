#!/bin/sh
# make.sh CANARY HUMBOLDT OUT: the functions that all programs share, as one module, checked, and a humboldt command that has them. The
# system takes them out of that command (build.txt), and their tests run in it without the system
set -eu
export LC_ALL=C
cd "$(dirname "$0")"
out=$3
trap 'rm -f "$out" "$out.canary"' EXIT
trap 'exit 1' HUP INT TERM
rm -f "$out" "$out.canary"
F=""; for f in *.txt ../engine/*.txt ../macaw/kernels/*.txt ../lamp/loops.txt ../lamp/rows.txt; do F="$F $f"; done
"$1" make $F -o "$out.canary"
sh ../kernel/check.sh "$1" "$out.canary" > /dev/null
"$1" humboldt "$out.canary" "$2" -o "$out" --needs avx2
chmod +x "$out"
"$out" functions
trap - EXIT
