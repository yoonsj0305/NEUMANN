#!/bin/bash
# AR23 B: C22 | C23 paired on ar23a, 12 sets + X21 + X22
cd /home/claude/neumann/stage3
export AR3_DEV=/home/claude/neumann/deploy/neumann_worker_ar23a
O=results/L3/ar23/runs; mkdir -p $O
r() { [ -f $O/${1}_${2}.json ] || python3 l3ar_harness.py $1 $2 $O > $O/${1}_${2}.log 2>&1; }
for s in X21 X22 eval1 probe attention memory E1 E2 R1 R2 TC S1 S2 S3; do r $s C22 & r $s C23 & wait; done
echo done
