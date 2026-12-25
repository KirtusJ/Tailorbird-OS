# make.sh CANARY HUMBOLDT OUT: the functions that all programs share, as one module, checked, and a humboldt command that has them. The
# system takes them out of that command (build.txt), and their tests run in it without the system
cd "$(dirname "$0")"
# an old one must not stay if this fails
rm -f "$3"
F=""; for f in *.txt ../engine/*.txt ../macaw/kernels/*.txt ../lamp/loops.txt ../lamp/rows.txt; do F="$F $f"; done
"$1" make $F -o "$3.canary" || exit 1
if "$1" show "$3.canary" | grep -B2 "may never end" >&2; then echo "refused: these functions may never end" >&2; rm -f "$3.canary"; exit 1; fi
"$1" humboldt "$3.canary" "$2" -o "$3" --needs avx2 && chmod +x "$3" && "$3" functions
