#!/bin/bash
# AR31 (deployment ar31a with bytecode): warm store copied from AR30; (C29R, C31E) paired, then C29
cd /home/claude/neumann/stage3
export AR3_DEV=/home/claude/neumann/deploy/neumann_worker_ar31a AR29_STORE=results/L3/ar31/store
rm -rf $AR29_STORE; cp -r results/L3/ar30/store_warm $AR29_STORE
O=results/L3/ar31/runs; mkdir -p $O
r() { [ -f $O/${1}_${2}.json ] || python3 l3ar_harness.py $1 $2 $O > $O/${1}_${2}.log 2>&1; }
for s in X21 X22 R24 L26 probe eval1 attention memory E1 E2 R1 R2 TC S1 S2 S3; do r $s C29R & r $s C31E & wait; done
for s in X21 X22 R24 L26 probe eval1 attention memory E1 E2 R1 R2 TC S1 S2 S3; do r $s C29; done
echo done
