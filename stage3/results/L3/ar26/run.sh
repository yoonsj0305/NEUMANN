#!/bin/bash
# AR26 (deployment ar26a): L26 and probe with C26L/C26F/C26F0/C26A; the other sets with C26L/C26F/C26A
cd /home/claude/neumann/stage3
export AR3_DEV=/home/claude/neumann/deploy/neumann_worker_ar26a
O=results/L3/ar26/runs; mkdir -p $O
r() { [ -f $O/${1}_${2}.json ] || python3 l3ar_harness.py $1 $2 $O > $O/${1}_${2}.log 2>&1; }
for s in L26 probe; do r $s C26L & r $s C26F & wait; r $s C26F0 & r $s C26A & wait; done
for s in R24 X21 X22 eval1 attention memory E1 E2 R1 R2 TC S1 S2 S3; do r $s C26F & r $s C26A & wait; r $s C26L; done
echo done
