#!/bin/sh
# again.sh HUMBOLDT KERNEL.canary: 1,200 programs, four at a time, ask the network and end. Each has to get its answer, whoever had its number before
cd "$(dirname "$0")/.." || exit 1
sh tests/image_with.sh "$1" "$2" tests/programs/again.txt /tmp/again.img || exit 1
python3 -c "
import socket
s=socket.create_server(('0.0.0.0',8084),backlog=500); l=[]
while 1: l.append(s.accept()[0]); l[:-300]=[]" & P=$!; trap 'kill $P' EXIT
D=/tmp/again.out.d; rm -rf $D; (cd tests && OUT=$D WAIT=${WAIT:-200} python3 vm.py /tmp/again.img "r:AGAIN: .*answer" > /dev/null); tr -d "\r" < $D/vm.log | grep -a "AGAIN\|stopped" | tail -3; grep -aq "AGAIN: 1200 asked, 0 got no answer" $D/vm.log
