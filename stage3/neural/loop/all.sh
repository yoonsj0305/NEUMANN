#!/bin/bash
# one lane of the comparison: all.sh <arms> ; every run is its own process, 120 CPU seconds a world
cd "$(dirname "$0")"; for a in $1; do for w in 1 2 3 4 5; do [ -f run/${a}_w$w.json ] || ./run.sh "$a w$w" timeout 400 python3 compare.py $a $w 120 run >> run/log_$2.txt; done; done; echo done >> run/log_$2.txt
