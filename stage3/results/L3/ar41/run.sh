#!/bin/bash
# AR41: frozen C40c deployment (ar40c, sha256 1cc6c485) for every arm; arms differ only in harness options.
cd /home/claude/neumann/stage3
export AR3_DEV=/home/claude/neumann/deploy/neumann_worker_ar40c
r() { [ -f $3/${1}_${2}.json ] || AR29_STORE=$4 python3 l3ar_harness.py $1 $2 $3 > $3/${1}_${2}.log 2>&1; }
# 1) S4 for each arm, each from its own copy of the warm store
O=results/L3/ar41/runs; mkdir -p $O
for a in C29R C39 C40c C40cM0; do
  S=results/L3/ar41/store_S4_$a; rm -rf $S; cp -r results/L3/ar30/store_warm $S
  for f in $S/C29R_*.json; do [ $a = C29R ] || cp $f ${f/C29R_/${a}_}; done
done
(r S4 C29R $O results/L3/ar41/store_S4_C29R; r S4 C39 $O results/L3/ar41/store_S4_C39) &
(r S4 C40c $O results/L3/ar41/store_S4_C40c; r S4 C40cM0 $O results/L3/ar41/store_S4_C40cM0) & wait
# 2) maintenance ablation on the AR40 sets, in the AR40 order (sequential: one shared store)
O=results/L3/ar41/runs_m0; mkdir -p $O; S=results/L3/ar41/store_m0; rm -rf $S; cp -r results/L3/ar30/store_warm $S
for f in $S/C29R_*.json; do cp $f ${f/C29R_/C40cM0_}; done
for s in X21 X22 R24 L26 probe eval1 attention memory E1 E2 R1 R2 TC S1 S2 S3 S3N; do r $s C40cM0 $O $S; done
echo done
