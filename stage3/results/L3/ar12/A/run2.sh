#!/bin/bash
# AR12 P0-A amendment 1: paired C11 | X12 (exact fragments only), same time window, ar11a
cd /home/claude/neumann/stage3
export AR3_DEV=/home/claude/neumann/deploy/neumann_worker_ar11a
O=results/L3/ar12/A/runs2
run() { python3 l3ar_harness.py $1 $2 $O > $O/${1}_${2}.log 2>&1; }
for s in eval1 probe attention memory E1 E2 R1 R2 TC S1 S2; do
  run $s C11 & run $s X12 & wait
done
echo done
