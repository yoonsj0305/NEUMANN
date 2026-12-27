#!/bin/bash
# lane.sh "<arm:world[:start file]> ..." <cpu> <folder> <log>: one after another, each its own process
cd "$(dirname "$0")"; mkdir -p $3; for z in $1; do IFS=@ read a w st <<< "$z"; ./run.sh "$3 $a w$w" timeout 700 python3 cell.py "$a" $w $2 $3 $st >> $3/log_$4.txt; done; echo "done $4" >> $3/log_$4.txt
