#!/bin/bash
# AR27 (deployment ar27a): C26F and C27A paired (same time) on every set
cd /home/claude/neumann/stage3
export AR3_DEV=/home/claude/neumann/deploy/neumann_worker_ar27a
O=results/L3/ar27/runs; mkdir -p $O
r() { [ -f $O/${1}_${2}.json ] || python3 l3ar_harness.py $1 $2 $O > $O/${1}_${2}.log 2>&1; }
for s in X21 X22 R24 L26 probe eval1 attention memory E1 E2 R1 R2 TC S1 S2 S3; do r $s C26F & r $s C27A & wait; done
echo done
