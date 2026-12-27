#!/bin/bash
# lane.sh "<arm@world[@start file]> ..." <cpu> <folder> <log>.  Arms D.. and T run the frozen loop of deep/ (base/), the others this one
cd "$(dirname "$0")"; mkdir -p $3; for z in $1; do IFS=@ read a w st <<< "$z"; p=cell.py; case "$a" in D*|T) p=base/cell.py;; esac; ./run.sh "$3 $a w$w" timeout 700 python3 $p "$a" $w $2 $3 $st >> $3/log_$4.txt; done; echo "done $4" >> $3/log_$4.txt
