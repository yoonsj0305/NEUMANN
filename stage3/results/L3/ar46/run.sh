#!/bin/bash
# AR46 main runs: A46n, A46, N46 on every set (deployment ar46a); C29R on the independent sets (ar43a).
cd /home/claude/neumann/stage3
D43=/home/claude/neumann/deploy/neumann_worker_ar43a; D46=/home/claude/neumann/deploy/neumann_worker_ar46a
O=results/L3/ar46/runs; mkdir -p $O
mk() { rm -rf $1; cp -r results/L3/ar30/store_warm $1; for f in $1/C29R_*.json; do [ $2 = C29R ] || cp $f ${f/C29R_/${2}_}; done; }
r() { [ -f $O/${1}_${2}.json ] || AR3_DEV=$4 AR29_STORE=$3 python3 l3ar_harness.py $1 $2 $O > $O/${1}_${2}.log 2>&1; }
OLD="X21 X22 R24 L26 probe eval1 attention memory E1 E2 R1 R2 TC S1 S2 S3 S3N"
full() { a=$1; mk results/L3/ar46/st_old_$a $a; for s in $OLD; do r $s $a results/L3/ar46/st_old_$a $D46; done
         for s in S4 S5 S6B S7 S8B S9 S10B S11 S12B; do mk results/L3/ar46/st_${s}_$a $a; r $s $a results/L3/ar46/st_${s}_$a $D46; done; }
newc() { for s in S11 S12B; do mk results/L3/ar46/st_${s}_C29R C29R; r $s C29R results/L3/ar46/st_${s}_C29R $D43; done; }
(newc; full A46n; full N46) & (full A46) & wait
echo done
