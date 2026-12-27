#!/bin/bash
# AR24: R24 C22|C24B paired; then C24B on X21, X22 and the 12 sets (C22/C16 baselines reused from ar23/ar21)
cd /home/claude/neumann/stage3
export AR3_DEV=/home/claude/neumann/deploy/neumann_worker_ar24b
O=results/L3/ar24/runs_b; mkdir -p $O
r() { [ -f $O/${1}_${2}.json ] || python3 l3ar_harness.py $1 $2 $O > $O/${1}_${2}.log 2>&1; }
r R24 C24B & r X21 C24B & wait
r X22 C24B
for p in "eval1 probe" "attention memory" "E1 E2" "R1 R2" "TC S1" "S2 S3"; do set -- $p; r $1 C24B & r $2 C24B & wait; done
echo done
