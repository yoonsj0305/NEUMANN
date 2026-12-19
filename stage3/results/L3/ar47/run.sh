#!/bin/bash
# AR47: S13 (evaluation) with C29R (ar43a), I47 / I47NOLIB / STD47 / I47MOFF (ar47a); I47 on the 26 regression sets.
cd /home/claude/neumann/stage3
D43=/home/claude/neumann/deploy/neumann_worker_ar43a; D47=/home/claude/neumann/deploy/neumann_worker_ar47a
mk() { rm -rf $1; mkdir -p $1; [ $2 = I47MOFF ] && return; cp -r results/L3/ar30/store_warm/. $1/; for f in $1/C29R_*.json; do [ $2 = C29R ] || cp $f ${f/C29R_/${2}_}; done; }
r() { [ -f $3/${1}_${2}.json ] || AR3_DEV=$5 AR29_STORE=$4 python3 l3ar_harness.py $1 $2 $3 > $3/${1}_${2}.log 2>&1; }
O=results/L3/ar47/runs; R=results/L3/ar47/runs_reg; mkdir -p $O $R
s13() { a=$1; d=$2; mk results/L3/ar47/st_S13_$a $a; r S13 $a $O results/L3/ar47/st_S13_$a $d; }
reg() { mk results/L3/ar47/st_reg_old I47
  for s in X21 X22 R24 L26 probe eval1 attention memory E1 E2 R1 R2 TC S1 S2 S3 S3N; do r $s I47 $R results/L3/ar47/st_reg_old $D47; done
  for s in S4 S5 S6B S7 S8B S9 S10B S11 S12B; do mk results/L3/ar47/st_reg_$s I47; r $s I47 $R results/L3/ar47/st_reg_$s $D47; done; }
(s13 C29R $D43; s13 I47 $D47; s13 I47NOLIB $D47; s13 STD47 $D47; s13 I47MOFF $D47) & (reg) & wait
echo done
