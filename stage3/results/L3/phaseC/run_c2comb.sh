#!/bin/bash
# combined C-2 runs, worker A (a job is skipped if its log already exists: started or done)
cd /home/claude/neumann/stage3
export PYTHONHASHSEED=0
O=results/L3/phaseC/runs
w() { [ -f $O/C2c_${1}_${2}_wu.log ] || python3 -m nsub.run $1 $2 wu C2c $O/C2c_${1}_${2}_wu.json > $O/C2c_${1}_${2}_wu.log 2>&1; }
c() { [ -f $O/C2c_${1}_${2}_cpu.log ] || python3 -m nsub.run $1 $2 cpu C2c $O/C2c_${1}_${2}_cpu.json > $O/C2c_${1}_${2}_cpu.log 2>&1; }
while pgrep -f "nsub.run REL STD wu C2c" > /dev/null; do sleep 20; done
w REL NOLAYER; w REV ML; w UNREL ML; c REL ML; c REL STD; c REL NOLAYER; c REV ML; c UNREL ML
echo done
