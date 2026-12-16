#!/bin/bash
# AR30: cold (empty store) C28/C29R/C29/C30 on ar30a; warm (copied store) C29R/C30 on ar30a, C29 on ar30a, C30 on ar30b (bytecode)
cd /home/claude/neumann/stage3
A=/home/claude/neumann/deploy/neumann_worker_ar30a; B=/home/claude/neumann/deploy/neumann_worker_ar30b
S="X21 X22 R24 L26 probe eval1 attention memory E1 E2 R1 R2 TC S1 S2 S3"
rm -rf results/L3/ar30/store_cold results/L3/ar30/store_warm
run() { # dir arm deploy store
  mkdir -p $1; [ -f $1/${5}_${2}.json ] || AR3_DEV=$3 AR29_STORE=$4 python3 l3ar_harness.py $5 $2 $1 > $1/${5}_${2}.log 2>&1; }
C=results/L3/ar30/runs_cold; SC=results/L3/ar30/store_cold
for s in $S; do run $C C28 $A $SC $s & run $C C29R $A $SC $s & wait; run $C C29 $A $SC $s & run $C C30 $A $SC $s & wait; done
cp -r $SC results/L3/ar30/store_warm
W=results/L3/ar30/runs_warm; SW=results/L3/ar30/store_warm; WB=results/L3/ar30/runs_warm_pyc
for s in $S; do run $W C29R $A $SW $s & run $W C30 $A $SW $s & wait; run $W C29 $A $SW $s & run $WB C30 $B $SW $s & wait; done
echo done
