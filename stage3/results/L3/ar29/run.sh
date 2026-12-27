#!/bin/bash
# AR29 (deployment ar29a): C28 and C29 paired; then C29R (reuse only)
cd /home/claude/neumann/stage3
export AR3_DEV=/home/claude/neumann/deploy/neumann_worker_ar29a
O=results/L3/ar29/runs; mkdir -p $O
r() { [ -f $O/${1}_${2}.json ] || python3 l3ar_harness.py $1 $2 $O > $O/${1}_${2}.log 2>&1; }
S="X21 X22 R24 L26 probe eval1 attention memory E1 E2 R1 R2 TC S1 S2 S3"
for s in $S; do r $s C28 & r $s C29 & wait; done
for s in $S; do r $s C29R; done
echo done
