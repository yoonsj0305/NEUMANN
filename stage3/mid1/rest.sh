#!/bin/bash
# finish an arm that was cut off, one missing task at a time, same frozen program. ./rest.sh <dir> <arm> <seconds> <part> <of>
have=$(cat $1/$2.*.jsonl | python3 -c "import sys,json; print(' '.join(json.loads(l)['id'] for l in sys.stdin))"); k=0
for i in $(grep -o '^c[0-9]*' d0.txt); do [[ " $have " == *" $i "* ]] && continue; [ $((k++ % $5)) -eq $4 ] && ./mid1 d0.txt $2 $3 0 1 $i; done
