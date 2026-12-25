# make.sh CANARY OUT: the kernel as one module, and what its functions promise
cd "$(dirname "$0")"
F=""; for f in layout frames own memory process sheets message say sha journal stalls end lend begin random devices rooms power event boot doors; do [ -f $f.txt ] && F="$F $f.txt"; done
# an old one must not stay, and nothing goes in that may never end: one such function would stop the whole machine
rm -f "$2"; "$1" make $F -o "$2" || exit 1
"$1" show "$2" > "$2.says" || { rm -f "$2" "$2.says"; exit 1; }
cat "$2.says"; if grep -B2 "may never end" "$2.says" >&2; then echo "refused: these functions may never end" >&2; rm -f "$2" "$2.says"; exit 1; fi; rm -f "$2.says"
