#!/bin/bash
# AR21: C16 | C21FB | C21FIRST on ar21a, 12 sets + X21 (skips set/arm results that already exist)
cd /home/claude/neumann/stage3
export AR3_DEV=/home/claude/neumann/deploy/neumann_worker_ar21a
O=results/L3/ar21/runs; mkdir -p $O
r() { [ -f $O/${1}_${2}.json ] || python3 l3ar_harness.py $1 $2 $O > $O/${1}_${2}.log 2>&1; }
for s in X21 eval1 probe attention memory E1 E2 R1 R2 TC S1 S2 S3; do
  r $s C16 & r $s C21FB & wait
  r $s C21FIRST
done
echo done
