#!/bin/bash
cd /home/claude/neumann/stage3
export PYTHONHASHSEED=0
O=results/L3/phaseC/runs
w() { [ -f $O/C2c_${1}_${2}_wu.json ] || python3 -m nsub.run $1 $2 wu C2c $O/C2c_${1}_${2}_wu.json > $O/C2c_${1}_${2}_wu.log 2>&1; }
c() { [ -f $O/C2c_${1}_${2}_cpu.json ] || python3 -m nsub.run $1 $2 cpu C2c $O/C2c_${1}_${2}_cpu.json > $O/C2c_${1}_${2}_cpu.log 2>&1; }
w REL STD; w REL NOLAYER; w REV ML; w UNREL ML; c REL ML; c REL STD; c REL NOLAYER; c REV ML; c UNREL ML
echo done
