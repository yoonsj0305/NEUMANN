#!/bin/bash
# AR42b: C42b and C42bM0 on every set (deployment ar42b). C29R/C40c/C42/C42M0 results of AR42 are reused.
cd /home/claude/neumann/stage3
export AR3_DEV=/home/claude/neumann/deploy/neumann_worker_ar42b
mk() { rm -rf $1; cp -r results/L3/ar30/store_warm $1; for f in $1/C29R_*.json; do cp $f ${f/C29R_/${2}_}; done; }
r() { [ -f $3/${1}_${2}.json ] || AR29_STORE=$4 python3 l3ar_harness.py $1 $2 $3 > $3/${1}_${2}.log 2>&1; }
O=results/L3/ar42/runs_old_b; mkdir -p $O
OLD="X21 X22 R24 L26 probe eval1 attention memory E1 E2 R1 R2 TC S1 S2 S3 S3N"
mk results/L3/ar42/stb_old_C42b C42b; mk results/L3/ar42/stb_old_C42bM0 C42bM0
(for s in $OLD; do r $s C42b $O results/L3/ar42/stb_old_C42b; done) & (for s in $OLD; do r $s C42bM0 $O results/L3/ar42/stb_old_C42bM0; done) & wait
O=results/L3/ar42/runs_new_b; mkdir -p $O
for s in S4 S5 S6B; do
  mk results/L3/ar42/stb_${s}_C42b C42b; mk results/L3/ar42/stb_${s}_C42bM0 C42bM0
  (r $s C42b $O results/L3/ar42/stb_${s}_C42b) & (r $s C42bM0 $O results/L3/ar42/stb_${s}_C42bM0) & wait
done
echo done
