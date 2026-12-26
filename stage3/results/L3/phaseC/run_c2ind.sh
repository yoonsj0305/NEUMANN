#!/bin/bash
cd /home/claude/neumann/stage3
export PYTHONHASHSEED=0
O=results/L3/phaseC/runs
n() { [ -f $O/${3}_${1}_${2}_wu.json ] || python3 -m nsub.run $1 $2 wu $3 $O/${3}_${1}_${2}_wu.json > $O/${3}_${1}_${2}_wu.log 2>&1; }
(n REL ML C2a; n REL ML C2b) &
(n REL ML C2c) &
wait; echo done
