#!/bin/bash
# lane.sh "<arm:world:hidden> ..." <cpu> <folder> <log>: one after another, each its own process
cd "$(dirname "$0")"; mkdir -p $3; for z in $1; do IFS=: read a w h <<< "$z"; [ -f $3/${a}_w${w}_$h.json ] || ./run.sh "$3 $a w$w $h" timeout 600 python3 cell.py $a $w $h $2 $3 >> $3/log_$4.txt; done; echo "done $4" >> $3/log_$4.txt
