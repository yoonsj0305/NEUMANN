#!/bin/bash
cd /home/claude/neumann/stage3
export PYTHONHASHSEED=0
O=results/L3/phaseC/runs; mkdir -p $O
o() { [ -f $O/old_${1}_${2}_wu${3}.json ] || python3 l3pc_old.py $1 $2 wu $O/old_${1}_${2}_wu${3}.json > $O/old_${1}_${2}_wu${3}.log 2>&1; }
n() { [ -f $O/${4}_${1}_${2}_wu.json ] || python3 -m nsub.run $1 $2 wu $4 $O/${4}_${1}_${2}_wu.json > $O/${4}_${1}_${2}_wu.log 2>&1; }
(o REL ML 1; o REL STD 1; o REV ML 1; n REL ML x C1; n REL NOLAYER x C1; n UNREL ML x C1) &
(o REL NOLAYER 1; o UNREL ML 1; o REL ML 2; n REL STD x C1; n REV ML x C1) &
wait; echo done
