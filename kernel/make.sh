#!/bin/sh
# make.sh CANARY OUT: the kernel as one module, and what its functions promise
set -eu
export LC_ALL=C
cd "$(dirname "$0")"
out=$2
trap 'rm -f "$out"' EXIT
trap 'exit 1' HUP INT TERM
rm -f "$out"
F=""; for f in layout frames own memory process sheets message say sha journal stalls end lend begin random devices rooms power event boot doors; do F="$F $f.txt"; done
# One function that may never end would stop the whole machine.
"$1" make $F -o "$out"
sh ./check.sh "$1" "$out"
trap - EXIT
