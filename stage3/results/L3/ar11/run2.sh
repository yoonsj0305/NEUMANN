#!/bin/bash
# AR11 amendment 1: repeated paired tower runs (C11 | B11 in parallel), then dev196 pair
cd /home/claude/neumann/stage3
export AR3_DEV=/home/claude/neumann/deploy/neumann_worker_ar11a
O=results/L3/ar11/runs2
run() { python3 l3ar_harness.py $1 $2 $O > $O/${1}_${2}.log 2>&1; }
( run S2 C11; run S1 B11 ) &
( run S2 B11; run S1 C11 ) &
wait
results/L3/ar11/dev196/runpair.sh
echo done
