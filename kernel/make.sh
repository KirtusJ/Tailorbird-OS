# make.sh CANARY OUT: the kernel as one module, and what its functions promise
cd "$(dirname "$0")"
F=""; for f in layout frames own memory process sheets message say sha journal stalls end lend begin random devices rooms power event boot doors; do [ -f $f.txt ] && F="$F $f.txt"; done
"$1" make $F -o "$2" && "$1" show "$2"
