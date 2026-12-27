#!/bin/bash
# AR53: S19 (C29R, N53, N53SCAN, N53NOVOCAB, STD, STDLIB), OEIS53 (C29R, N53, STD); N53 on the 26 regression sets.
cd /home/claude/neumann/stage3
D43=/home/claude/neumann/deploy/neumann_worker_ar43a; D53=/home/claude/neumann/deploy/neumann_worker_ar53a
mk() { rm -rf $1; mkdir -p $1; cp -r results/L3/ar30/store_warm/. $1/; for f in $1/C29R_*.json; do [ $2 = C29R ] || cp $f ${f/C29R_/${2}_}; done; }
r() { [ -f $3/${1}_${2}.json ] || AR3_DEV=$5 AR29_STORE=$4 python3 l3ar_harness.py $1 $2 $3 > $3/${1}_${2}.log 2>&1; }
O=results/L3/ar53/runs; R=results/L3/ar53/runs_reg; mkdir -p $O $R
e() { s=$1; a=$2; d=$3; mk results/L3/ar53/st_${s}_$a $a; r $s $a $O results/L3/ar53/st_${s}_$a $d; }
std() { [ -f $O/${1}_${2}.json ] || python3 l3std53.py $1 $2 $O $3 > $O/${1}_${2}.log 2>&1; }
reg() { mk results/L3/ar53/st_reg_old N53
  for s in X21 X22 R24 L26 probe eval1 attention memory E1 E2 R1 R2 TC S1 S2 S3 S3N; do r $s N53 $R results/L3/ar53/st_reg_old $D53; done
  for s in S4 S5 S6B S7 S8B S9 S10B S11 S12B; do mk results/L3/ar53/st_reg_$s N53; r $s N53 $R results/L3/ar53/st_reg_$s $D53; done; }
(e S19 N53 $D53; e S19 N53SCAN $D53; e S19 N53NOVOCAB $D53; e S19 C29R $D43; std S19 STDLIB $O/S19_N53.json; std S19 STD; e OEIS53 N53 $D53; e OEIS53 C29R $D43; std OEIS53 STD) & (reg) & wait
echo done
