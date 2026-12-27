#!/bin/bash
# AR8 F: final same-run comparison on ar8d (contract amendment 4)
cd /home/claude/neumann/stage3
export AR3_DEV=/home/claude/neumann/deploy/neumann_worker_ar8d
O=results/L3/ar8/runsF
run() { python3 l3ar_harness.py $1 $2 $O > $O/${1}_${2}.log 2>&1; }
( for s in eval1 probe attention memory E1 E2 R1 R2; do run $s BASE8; done
  for s in eval1 probe attention memory E1 E2 R1 R2; do run $s V8B; done
  for s in E1 E2 R1 R2; do run $s I8NOREV; done ) &
( for s in eval1 probe attention memory E1 E2 R1 R2; do run $s I8; done
  for s in eval1 probe attention memory E1 E2 R1 R2; do run $s STDINCG; done
  for s in R1 R2; do run $s I8MEMOFF; done ) &
wait
echo done
