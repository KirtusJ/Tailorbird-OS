# drawing.sh HALL.humboldt [SEED...]: the functions in Canary that draw, against the loops they replaced
H=$(realpath "$1"); shift; W=$(mktemp -d); D=$(cd "$(dirname "$0")" && pwd)
cp "$D"/../../lib/*.txt "$D"/drawing.txt "$W"; cd "$W"
for x in ${@:-1 2 3}; do "$H" run drawing.txt =$x --allow functions --read . --steps 1000000000000 || exit 1; done
