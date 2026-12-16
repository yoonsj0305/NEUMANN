#!/bin/bash
# AR25: C25 and C25S paired on every set (deployment ar25a)
cd /home/claude/neumann/stage3
export AR3_DEV=/home/claude/neumann/deploy/neumann_worker_ar25a
O=results/L3/ar25/runs; mkdir -p $O
r() { [ -f $O/${1}_${2}.json ] || python3 l3ar_harness.py $1 $2 $O > $O/${1}_${2}.log 2>&1; }
for s in R24 X21 X22 eval1 probe attention memory E1 E2 R1 R2 TC S1 S2 S3; do r $s C25 & r $s C25S & wait; done
echo done
