#!/bin/sh
# make.sh HUMBOLDT: puts the texts in src/ together into git.txt, the program of the package
set -e
cd "$(dirname "$0")/../.."
L=""; for f in base zip packs objects config refs rev history table index paths walk words dates diff show renames cmd_look work cmd_make merge sink wire cmd_net main system; do L="$L,store/git/src/$f.txt"; done
"$1" run tools/gather.txt "=${L#,}" =git --read . --steps 1000000000000 --output store/git/git.txt
# it has to compile with the libraries of the system beside it
T="$(mktemp -d)"; cp lib/*.txt store/git/git.txt "$T"; "$1" make "$T/git.txt" --output "$T/git.hb"; rm -r "$T"
