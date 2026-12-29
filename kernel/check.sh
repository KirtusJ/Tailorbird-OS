#!/bin/sh
# Shared by kernel and hall. Require a successful check and a complete report.
set -eu
export LC_ALL=C
module=$2
trap 'rm -f "$module.says"' EXIT
"$1" check "$module"
"$1" show "$module" > "$module.says"
# CN02 little-endian function count. A shortened or empty report must also fail.
set -- $(od -An -j12 -N4 -tu1 "$module")
[ "$#" -eq 4 ] || exit 1
count=$(($1 + 256 * ($2 + 256 * ($3 + 256 * $4))))
awk -v count="$count" '
    /may never end/ { print name "\n" $0 > "/dev/stderr"; bad = 1 }
    /^fn / { if (pending) bad = 1; name = $0; pending = 1; n++ }
    /^  # [0-9]+ bytes, always ends([,\r]|$)/ {
        if (!pending) bad = 1
        pending = 0
    }
    END { if (bad || pending || !count || n != count) exit 1 }
' "$module.says" || { echo "refused: incomplete report or functions that may never end" >&2; exit 1; }
cat "$module.says"
