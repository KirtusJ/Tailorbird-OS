#!/bin/sh
# look.sh HUMBOLDT KERNEL.canary FOLDER [LIGHT OR DARK] [WIDTHxHEIGHT] [WORDS]: visits the windows of the system with a stand-in for a model, and puts a picture of each into FOLDER.
# Whether they are good is for somebody to say who looks at them. What it can say itself: whether a part stopped
cd "$(dirname "$0")/.." || exit 1
O=$(realpath "$3"); mkdir -p "$O"; I="$O/look-${4:-light}.img"
{ cat system.txt; echo "file new/settings/models tests/console/models"; echo "file new/settings/partners tests/console/partners"; [ "$4" = dark ] && echo "file new/settings/desk tests/console/dark"; } > look.list
cmp -s "$2" kernel.canary || cp "$2" kernel.canary; trap 'rm -f look.list' EXIT
"$1" run build.txt look.list --read . --allow programs --allow log --memory 1800000000 --steps 1000000000000 --output "$I" > /tmp/look.build 2>&1 || { tail -3 /tmp/look.build; exit 1; }
OUT="$O" python3 tests/look.py "$I" "${5:-1280x800}" $6 $7 $8
