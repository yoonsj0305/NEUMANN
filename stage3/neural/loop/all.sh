#!/bin/bash
# one lane of the comparison: all.sh <arms> <lane> <CPU seconds a world> <folder>; every run is its own process
cd "$(dirname "$0")"; for a in $1; do for w in 1 2 3 4 5; do [ -f $4/${a}_w$w.json ] || ./run.sh "$4 $a w$w" timeout 400 python3 compare.py $a $w $3 $4 >> $4/log_$2.txt; done; done; echo done >> $4/log_$2.txt
