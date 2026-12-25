#!/bin/sh
# make.sh HUMBOLDT-FOLDER CANARY-FOLDER: everything from its sources: the canary command, the kernel, the shared functions, and tailorbird.iso.
# Humboldt builds itself (README there). Needs nothing but these two repositories and a shell.
set -e
cd "$(dirname "$0")/.."; H=$(realpath "$1"); C=$(realpath "$2")
sh "$C/tools/dev/build.sh" "$H/humboldt" "$H" "$PWD/canary.made" > /dev/null
sh kernel/make.sh "$PWD/canary.made" "$PWD/kernel.canary" > /dev/null
sh hall/make.sh "$PWD/canary.made" "$H/humboldt" "$PWD/hall.humboldt" > /dev/null
"$H/humboldt" run build.txt system.txt --read . --allow programs --allow log --memory 1800000000 --steps 1000000000000 --output "$PWD/made.iso" > made.log 2>&1 || { tail -3 made.log; exit 1; }
sha256sum made.iso kernel.canary
