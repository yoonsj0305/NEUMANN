#!/bin/bash
cd /home/claude/neumann/stage3
export AR3_DEV=/home/claude/neumann/deploy/neumann_worker_ar40a AR29_STORE=results/L3/ar40/store
rm -rf $AR29_STORE; cp -r results/L3/ar30/store_warm $AR29_STORE
for a in C39 C40; do for f in $AR29_STORE/C29R_*.json; do cp $f ${f/C29R_/${a}_}; done; done
O=results/L3/ar40/runs; mkdir -p $O
r() { [ -f $O/${1}_${2}.json ] || python3 l3ar_harness.py $1 $2 $O > $O/${1}_${2}.log 2>&1; }
S="X21 X22 R24 L26 probe eval1 attention memory E1 E2 R1 R2 TC S1 S2 S3 S3N"
for s in $S; do r $s C29R & r $s C40 & wait; done
for s in $S; do r $s C39; done
echo done
