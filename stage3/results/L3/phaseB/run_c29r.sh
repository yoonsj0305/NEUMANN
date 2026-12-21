#!/bin/bash
# Phase B: C29R (deploy ar43a) repeated on the same inputs; fresh store per repeat (regression) and per set (OEIS54/S19/S18)
cd /home/claude/neumann/stage3
export PYTHONHASHSEED=0
D43=/home/claude/neumann/deploy/neumann_worker_ar43a
mk() { rm -rf $1; mkdir -p $1; cp -r results/L3/ar30/store_warm/. $1/; }
for rep in 1 2 3; do
  O=results/L3/phaseB/c29r/rep$rep; mkdir -p $O; S=/tmp/pb_store_reg_$rep; mk $S
  for s in X21 X22 R24 L26 probe eval1 attention memory E1 E2 R1 R2 TC S1 S2 S3 S3N S4 S5 S6B S7 S8B S9 S10B S11 S12B; do
    [ -f $O/${s}_C29R.json ] || AR3_DEV=$D43 AR29_STORE=$S python3 l3ar_harness.py $s C29R $O > $O/${s}_C29R.log 2>&1; done
  for s in OEIS54 S19 S18; do S=/tmp/pb_store_${s}_$rep; mk $S
    [ -f $O/${s}_C29R.json ] || AR3_DEV=$D43 AR29_STORE=$S python3 l3ar_harness.py $s C29R $O > $O/${s}_C29R.log 2>&1; done
  echo "rep $rep done $(date)"
done
