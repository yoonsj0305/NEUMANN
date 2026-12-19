#!/bin/bash
# AR22 rerun after the export-timing fix (ar22b): C21P | C22 paired on X21, X22
cd /home/claude/neumann/stage3
export AR3_DEV=/home/claude/neumann/deploy/neumann_worker_ar22b
O=results/L3/ar22/runs_b; mkdir -p $O
r() { [ -f $O/${1}_${2}.json ] || python3 l3ar_harness.py $1 $2 $O > $O/${1}_${2}.log 2>&1; }
for s in X21 X22; do r $s C21P & r $s C22 & wait; done
echo done
