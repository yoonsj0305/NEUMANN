#!/bin/bash
# AR13 P0-A: paired T13 (C10 options + trace) | X13 (exact fragments only + trace), same time window, ar13a
cd /home/claude/neumann/stage3
export AR3_DEV=/home/claude/neumann/deploy/neumann_worker_ar13a
O=results/L3/ar13/A/runs
run() { python3 l3ar_harness.py $1 $2 $O > $O/${1}_${2}.log 2>&1; }
for s in eval1 probe attention memory E1 E2 R1 R2 TC S1 S2; do
  run $s T13 & run $s X13 & wait
done
echo done
