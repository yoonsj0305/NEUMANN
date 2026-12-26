#!/bin/bash
# AR42 main runs (after run_select.sh). One deployment (ar42a) for every arm; arms differ only in harness options.
cd /home/claude/neumann/stage3
export AR3_DEV=/home/claude/neumann/deploy/neumann_worker_ar42a
mk() { rm -rf $1; cp -r results/L3/ar30/store_warm $1; for f in $1/C29R_*.json; do [ $2 = C29R ] || cp $f ${f/C29R_/${2}_}; done; }
r() { [ -f $3/${1}_${2}.json ] || AR29_STORE=$4 python3 l3ar_harness.py $1 $2 $3 > $3/${1}_${2}.log 2>&1; }
O=results/L3/ar42/runs_old; mkdir -p $O
OLD="X21 X22 R24 L26 probe eval1 attention memory E1 E2 R1 R2 TC S1 S2 S3 S3N"
mk results/L3/ar42/st_old_C42 C42; mk results/L3/ar42/st_old_C42M0 C42M0
(for s in $OLD; do r $s C42 $O results/L3/ar42/st_old_C42; done) & (for s in $OLD; do r $s C42M0 $O results/L3/ar42/st_old_C42M0; done) & wait
O=results/L3/ar42/runs_new; mkdir -p $O
for s in S4 S5 S6B; do
  for a in C29R C40c C42 C42M0; do mk results/L3/ar42/st_${s}_$a $a; done
  if [ $s = S4 ]; then
    (r S4 C42 $O results/L3/ar42/st_S4_C42) & (r S4 C42M0 $O results/L3/ar42/st_S4_C42M0) & wait
  else
    (r $s C29R $O results/L3/ar42/st_${s}_C29R; r $s C40c $O results/L3/ar42/st_${s}_C40c) & \
    (r $s C42 $O results/L3/ar42/st_${s}_C42; r $s C42M0 $O results/L3/ar42/st_${s}_C42M0) & wait
  fi
done
echo done
