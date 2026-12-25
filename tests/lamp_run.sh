#!/bin/sh
# lamp_run.sh HALL.humboldt MODEL.gguf TEXT COUNT: the engine without the system: the pieces of TEXT, and the COUNT next ones it chooses
H=$(realpath "$1"); M=$(realpath "$2"); cd "$(dirname "$0")/.."; D=$(mktemp -d); cp lib/*.txt tests/lamp_run.txt "$D/"
mkdir "$D/m"; split -b 134217728 "$M" "$D/m/"
"$H" run "$D/lamp_run.txt" "=m" "=$3" "=$4" "=$(ls "$D/m" | wc -l)" --read "$D" --allow log --allow functions --memory 2147483647 --steps 10000000000000; r=$?; rm -r "$D"; exit $r
