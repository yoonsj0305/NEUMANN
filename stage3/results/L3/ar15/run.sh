#!/bin/bash
# AR15: B pair Z15 | W15, then fix pair F15 | F15OFF (+ S3), then Q15; same deployment ar15a, same time window per pair
cd /home/claude/neumann/stage3
export AR3_DEV=/home/claude/neumann/deploy/neumann_worker_ar15a
B=results/L3/ar15/B/runs; F=results/L3/ar15/F/runs
rb() { python3 l3ar_harness.py $1 $2 $B > $B/${1}_${2}.log 2>&1; }
rf() { python3 l3ar_harness.py $1 $2 $F > $F/${1}_${2}.log 2>&1; }
for s in eval1 probe attention memory E1 E2 R1 R2 TC S1 S2; do rb $s Z15 & rb $s W15 & wait; done
echo B done
for s in eval1 probe attention memory E1 E2 R1 R2 TC S1 S2 S3; do rf $s F15 & rf $s F15OFF & wait; done
echo F done
for s in S1 S2 S3; do rf $s Q15; done
echo Q done
