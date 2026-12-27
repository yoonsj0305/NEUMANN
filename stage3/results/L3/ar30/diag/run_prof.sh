#!/bin/bash
# AR30 pre-contract diagnostic: C29R warm (store from AR29) with session profiles
cd /home/claude/neumann/stage3
export AR3_DEV=/home/claude/neumann/deploy/neumann_worker_ar30d AR29_STORE=results/L3/ar30/diag/store_warm
O=results/L3/ar30/diag/runs; mkdir -p $O
p() { AR30_PROF=results/L3/ar30/diag/prof/$1 python3 l3ar_harness.py $1 C29R $O > $O/${1}.log 2>&1; }
for s in X21 X22 R24 L26 probe eval1 attention memory; do p $s; done &
for s in E1 E2 R1 R2 TC S1 S2 S3; do p $s; done &
wait; echo done
