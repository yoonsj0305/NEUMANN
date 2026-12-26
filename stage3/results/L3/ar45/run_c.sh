#!/bin/bash
# AR45c: N45c D45c DS45c AS45c (C1 fragment staged too) on every set, deployment ar45b.
cd /home/claude/neumann/stage3
D=/home/claude/neumann/deploy/neumann_worker_ar45c; O=results/L3/ar45/runs_c; mkdir -p $O
mk() { rm -rf $1; cp -r results/L3/ar30/store_warm $1; for f in $1/C29R_*.json; do cp $f ${f/C29R_/${2}_}; done; }
r() { [ -f $O/${1}_${2}.json ] || AR3_DEV=$D AR29_STORE=$3 python3 l3ar_harness.py $1 $2 $O > $O/${1}_${2}.log 2>&1; }
OLD="X21 X22 R24 L26 probe eval1 attention memory E1 E2 R1 R2 TC S1 S2 S3 S3N"
full() { a=$1; mk results/L3/ar45/stc_old_$a $a; for s in $OLD; do r $s $a results/L3/ar45/stc_old_$a; done
         for s in S4 S5 S6B S7 S8B S9 S10B; do mk results/L3/ar45/stc_${s}_$a $a; r $s $a results/L3/ar45/stc_${s}_$a; done; }
(full AS45c; full N45c) & (full DS45c; full D45c) & wait
echo done
