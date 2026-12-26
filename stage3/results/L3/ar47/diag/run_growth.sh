#!/bin/bash
# AR47 diagnosis (no new mechanism): the same frozen engines with no accumulated knowledge (empty library, no stores),
# on the AR46 independent sets. Compared with the AR46 runs of A46n and C29R (same sets, same deployments).
cd /home/claude/neumann/stage3
O=results/L3/ar47/diag; D43=/home/claude/neumann/deploy/neumann_worker_ar43a; D46=/home/claude/neumann/deploy/neumann_worker_ar46a
r() { [ -f $O/${1}_${2}.json ] || AR3_DEV=$3 AR29_STORE=$O/st_empty python3 l3ar_harness.py $1 $2 $O > $O/${1}_${2}.log 2>&1; }
mkdir -p $O/st_empty
(r S11 A46nMOFF $D46; r S12B A46nMOFF $D46) & (r S11 C29RMOFF $D43; r S12B C29RMOFF $D43) & wait
echo done
