#!/bin/sh
# with_model.sh HUMBOLDT KERNEL.canary MODEL.gguf OUT.iso [console]: a release that brings a model. With console it starts without a desk, for tests
cd "$(dirname "$0")/.." || exit 1
cmp -s "$2" kernel.canary || cp "$2" kernel.canary; L=model.list; trap 'rm -f model.list' EXIT
{ cat system.txt; echo "file new/settings/models assets/models_with.txt"; [ "$5" = console ] && echo "file new/settings/start tests/console/start"; } > $L
N=$(stat -Lc %s "$3"); B="$1"; b() { "$B" run build.txt $L "=$1" "=$N" --read . --allow programs --allow log --memory 1800000000 --steps 1000000000000 --output "$2" > /tmp/model.build 2>&1 || { tail -3 /tmp/model.build; exit 1; }; }
b head "$4.head" && b tail "$4.tail" && cat "$4.head" "$3" "$4.tail" > "$4" && rm "$4.head" "$4.tail"
