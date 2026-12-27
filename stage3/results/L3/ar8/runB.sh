#!/bin/bash
# AR8 C/D: lane 1 A8 then C8M, lane 2 BASE8 then D8G, deployment ar8b
cd /home/claude/neumann/stage3
export AR3_DEV=/home/claude/neumann/deploy/neumann_worker_ar8b
O=results/L3/ar8/runsB
for lane in "A8 C8M" "BASE8 D8G"; do
  ( for arm in $lane; do for s in eval1 probe attention memory E1 E2 R1 R2; do python3 l3ar_harness.py $s $arm $O > $O/${s}_${arm}.log 2>&1; done; done ) &
done
wait
echo done
