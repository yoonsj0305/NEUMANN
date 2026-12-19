#!/bin/bash
# AR8 A: BASE8 (I5 options) and A8 in parallel, same deployment ar8a
cd /home/claude/neumann/stage3
export AR3_DEV=/home/claude/neumann/deploy/neumann_worker_ar8a
O=results/L3/ar8/runsA
for arm in BASE8 A8; do
  ( for s in eval1 probe attention memory E1 E2 R1 R2; do python3 l3ar_harness.py $s $arm $O > $O/${s}_${arm}.log 2>&1; done ) &
done
wait
echo done
