#!/bin/bash
# AR45 main runs. AR45 arms (N45 D45 DS45 AS45) on deployment ar45a; C29R and C43QL on the new sets on ar43a.
cd /home/claude/neumann/stage3
D43=/home/claude/neumann/deploy/neumann_worker_ar43a; D45=/home/claude/neumann/deploy/neumann_worker_ar45a
O=results/L3/ar45/runs; mkdir -p $O
mk() { rm -rf $1; cp -r results/L3/ar30/store_warm $1; for f in $1/C29R_*.json; do [ $2 = C29R ] || cp $f ${f/C29R_/${2}_}; done; }
r() { [ -f $O/${1}_${2}.json ] || AR3_DEV=$4 AR29_STORE=$3 python3 l3ar_harness.py $1 $2 $O > $O/${1}_${2}.log 2>&1; }
OLD="X21 X22 R24 L26 probe eval1 attention memory E1 E2 R1 R2 TC S1 S2 S3 S3N"
full() { a=$1; mk results/L3/ar45/st_old_$a $a; for s in $OLD; do r $s $a results/L3/ar45/st_old_$a $D45; done
         for s in S4 S5 S6B S7 S8B S9 S10B; do mk results/L3/ar45/st_${s}_$a $a; r $s $a results/L3/ar45/st_${s}_$a $D45; done; }
newonly() { a=$1; for s in S9 S10B; do mk results/L3/ar45/st_${s}_$a $a; r $s $a results/L3/ar45/st_${s}_$a $D43; done; }
(full AS45; full DS45; newonly C29R) & (full N45; full D45; newonly C43QL) & wait
echo done
