#!/bin/bash
# AR22: C21P | C22 paired on ar22a, 12 sets + X21 + X22 (skips existing results)
cd /home/claude/neumann/stage3
export AR3_DEV=/home/claude/neumann/deploy/neumann_worker_ar22a
O=results/L3/ar22/runs; mkdir -p $O
r() { [ -f $O/${1}_${2}.json ] || python3 l3ar_harness.py $1 $2 $O > $O/${1}_${2}.log 2>&1; }
for s in X21 X22 eval1 probe attention memory E1 E2 R1 R2 TC S1 S2 S3; do
  r $s C21P & r $s C22 & wait
done
echo done
