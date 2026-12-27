#!/bin/bash
cd /home/claude/neumann/stage3
export PYTHONHASHSEED=0
O=results/L3/phaseC/runs
w() { [ -f $O/C5_${1}_${2}_wu.log ] || python3 -m nsub.run $1 $2 wu C5 $O/C5_${1}_${2}_wu.json > $O/C5_${1}_${2}_wu.log 2>&1; }
c() { [ -f $O/C5_${1}_${2}_cpu.log ] || python3 -m nsub.run $1 $2 cpu C5 $O/C5_${1}_${2}_cpu.json > $O/C5_${1}_${2}_cpu.log 2>&1; }
(w REL ML; w REL NOLAYER; w UNREL ML; c REL ML; c REL NOLAYER) &
(w REL STD; w REV ML; c UNREL ML; c REV ML; c REL STD) &
wait; echo done
