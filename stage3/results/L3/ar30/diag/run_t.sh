#!/bin/bash
# AR30 pre-contract diagnostic 2: C29R warm, unprofiled, with timers
cd /home/claude/neumann/stage3
export AR3_DEV=/home/claude/neumann/deploy/neumann_worker_ar30t AR29_STORE=results/L3/ar30/diag/store_warm2
rm -rf $AR29_STORE; cp -r results/L3/ar29/structure_store $AR29_STORE
O=results/L3/ar30/diag/runs_t; mkdir -p $O
p() { python3 l3ar_harness.py $1 C29R $O > $O/${1}.log 2>&1; }
for s in X21 X22 R24 L26 probe eval1 attention memory; do p $s; done &
for s in E1 E2 R1 R2 TC S1 S2 S3; do p $s; done &
wait; echo done
