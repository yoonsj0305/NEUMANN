#!/bin/bash
# AR43: C43 / C43Q (P0) and C43L (P1) on every set, deployment ar43a; C29R and C42b runs of AR40-AR42 are reused.
cd /home/claude/neumann/stage3
export AR3_DEV=/home/claude/neumann/deploy/neumann_worker_ar43a
mk() { rm -rf $1; cp -r results/L3/ar30/store_warm $1; for f in $1/C29R_*.json; do cp $f ${f/C29R_/${2}_}; done; }
r() { [ -f $3/${1}_${2}.json ] || AR29_STORE=$4 python3 l3ar_harness.py $1 $2 $3 > $3/${1}_${2}.log 2>&1; }
O=results/L3/ar43/runs; mkdir -p $O
OLD="X21 X22 R24 L26 probe eval1 attention memory E1 E2 R1 R2 TC S1 S2 S3 S3N"
seq() { a=$1; mk results/L3/ar43/st_old_$a $a; for s in $OLD; do r $s $a $O results/L3/ar43/st_old_$a; done
        for s in S4 S5 S6B; do mk results/L3/ar43/st_${s}_$a $a; r $s $a $O results/L3/ar43/st_${s}_$a; done; }
(seq C43Q; seq C43L) & (seq C43) & wait
echo done
