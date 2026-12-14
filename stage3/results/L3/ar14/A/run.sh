#!/bin/bash
# AR14 P0-A: paired Z14 (C10 + trace) | A14 (+ absence_cert), same time window, ar14a
cd /home/claude/neumann/stage3
export AR3_DEV=/home/claude/neumann/deploy/neumann_worker_ar14a
O=results/L3/ar14/A/runs
run() { python3 l3ar_harness.py $1 $2 $O > $O/${1}_${2}.log 2>&1; }
for s in eval1 probe attention memory E1 E2 R1 R2 TC S1 S2; do
  run $s Z14 & run $s A14 & wait
done
echo done
