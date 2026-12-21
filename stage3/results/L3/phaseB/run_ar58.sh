#!/bin/bash
cd /home/claude/neumann/stage3
export PYTHONHASHSEED=0
O=results/L3/phaseB/ar58
for x in "cpu 1" "cpu 2" "cpu 3" "wu 1" "wu 2"; do set -- $x
  [ -f $O/ML_$1_$2.json ] || python3 l3pb_ar58.py run ML $1 $2 > $O/ML_$1_$2.log 2>&1; done
echo done
