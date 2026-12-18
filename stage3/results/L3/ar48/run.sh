#!/bin/bash
# AR48: S14 with C29R (ar43a), T48 / NOSRC48 / X48 / GEN48 (ar48a); T48 on the 26 regression sets.
cd /home/claude/neumann/stage3
D43=/home/claude/neumann/deploy/neumann_worker_ar43a; D48=/home/claude/neumann/deploy/neumann_worker_ar48a
mk() { rm -rf $1; mkdir -p $1; cp -r results/L3/ar30/store_warm/. $1/; for f in $1/C29R_*.json; do [ $2 = C29R ] || cp $f ${f/C29R_/${2}_}; done; }
r() { [ -f $3/${1}_${2}.json ] || AR3_DEV=$5 AR29_STORE=$4 python3 l3ar_harness.py $1 $2 $3 > $3/${1}_${2}.log 2>&1; }
O=results/L3/ar48/runs; R=results/L3/ar48/runs_reg; mkdir -p $O $R
s14() { a=$1; d=$2; mk results/L3/ar48/st_S14_$a $a; r S14 $a $O results/L3/ar48/st_S14_$a $d; }
reg() { mk results/L3/ar48/st_reg_old T48
  for s in X21 X22 R24 L26 probe eval1 attention memory E1 E2 R1 R2 TC S1 S2 S3 S3N; do r $s T48 $R results/L3/ar48/st_reg_old $D48; done
  for s in S4 S5 S6B S7 S8B S9 S10B S11 S12B; do mk results/L3/ar48/st_reg_$s T48; r $s T48 $R results/L3/ar48/st_reg_$s $D48; done; }
(s14 T48 $D48; s14 GEN48 $D48; s14 NOSRC48 $D48; s14 X48 $D48; s14 C29R $D43) & (reg) & wait
echo done
