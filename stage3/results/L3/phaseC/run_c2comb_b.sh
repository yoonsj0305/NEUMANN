#!/bin/bash
# second worker for the combined C-2 runs (reverse order; a job is skipped if its log already exists)
cd /home/claude/neumann/stage3
export PYTHONHASHSEED=0
O=results/L3/phaseC/runs
c() { [ -f $O/C2c_${1}_${2}_cpu.log ] || python3 -m nsub.run $1 $2 cpu C2c $O/C2c_${1}_${2}_cpu.json > $O/C2c_${1}_${2}_cpu.log 2>&1; }
c UNREL ML; c REV ML; c REL NOLAYER; c REL STD
echo done
