#!/bin/sh
# shop.sh HUMBOLDT: runs shop.txt, which makes the list of the shop. It needs two libraries of the system beside it
set -e
cd "$(dirname "$0")/.."
T="$(mktemp -d)"; cp lib/json.txt lib/words.txt "$T"; cp tools/shop.txt "$T/lister.txt"
"$1" run "$T/lister.txt" store/packages --read . --write . --steps 100000000000; rm -r "$T"
