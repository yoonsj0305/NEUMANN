#!/bin/bash
cd /home/claude/neumann/stage3
export PYTHONHASHSEED=0
O=results/L3/phaseC/runs
w() { [ -f $O/C3_${1}_${2}_wu$3.log ] || python3 -m nsub.run $1 $2 wu C2c $O/C3_${1}_${2}_wu$3.json > $O/C3_${1}_${2}_wu$3.log 2>&1; }
(w REL ML ""; w REL NOLAYER ""; w UNREL ML "") &
(w REL STD ""; w REV ML ""; w REL ML "_rep2") &
wait
python3 l3pc_iso.py order > $O/../c3_order.log 2>&1
python3 l3pc_iso.py imports > $O/../c3_imports.log 2>&1
python3 l3pc_iso.py files > $O/../c3_files.log 2>&1
python3 l3pc_iso.py state > $O/../c3_state.log 2>&1
python3 l3pc_iso.py frozen > $O/../c3_frozen.log 2>&1
echo done
