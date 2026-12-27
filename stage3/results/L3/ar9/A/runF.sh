#!/bin/bash
# AR9 A: final same-run comparison on ar9a (contract amendment 1)
cd /home/claude/neumann/stage3
export AR3_DEV=/home/claude/neumann/deploy/neumann_worker_ar9a
O=results/L3/ar9/A/runsF
run() { python3 l3ar_harness.py $1 $2 $O > $O/${1}_${2}.log 2>&1; }
S="eval1 probe attention memory E1 E2 R1 R2"
( for s in $S; do run $s BASE8; done; for s in $S; do run $s BASE9; done; for s in E1 E2 R1 R2; do run $s A9NOREV; done ) &
( for s in $S; do run $s A9; done; for s in $S; do run $s STDINCG; done; for s in R1 R2; do run $s A9MEMOFF; done ) &
wait
echo done
