#!/bin/bash
# AR52: S18 with C29R, Q49NOLIB, Q49, I51S, G51S, G52; G52 on the 26 regression sets.
cd /home/claude/neumann/stage3
D43=/home/claude/neumann/deploy/neumann_worker_ar43a; D49=/home/claude/neumann/deploy/neumann_worker_ar49a
D50=/home/claude/neumann/deploy/neumann_worker_ar50a; D51=/home/claude/neumann/deploy/neumann_worker_ar51a; D52=/home/claude/neumann/deploy/neumann_worker_ar52a
mk() { rm -rf $1; mkdir -p $1; cp -r results/L3/ar30/store_warm/. $1/; for f in $1/C29R_*.json; do [ $2 = C29R ] || cp $f ${f/C29R_/${2}_}; done; }
r() { [ -f $3/${1}_${2}.json ] || AR3_DEV=$5 AR29_STORE=$4 python3 l3ar_harness.py $1 $2 $3 > $3/${1}_${2}.log 2>&1; }
O=results/L3/ar52/runs; R=results/L3/ar52/runs_reg; mkdir -p $O $R
s18() { a=$1; d=$2; mk results/L3/ar52/st_S18_$a $a; r S18 $a $O results/L3/ar52/st_S18_$a $d; }
reg() { mk results/L3/ar52/st_reg_old G52
  for s in X21 X22 R24 L26 probe eval1 attention memory E1 E2 R1 R2 TC S1 S2 S3 S3N; do r $s G52 $R results/L3/ar52/st_reg_old $D52; done
  for s in S4 S5 S6B S7 S8B S9 S10B S11 S12B; do mk results/L3/ar52/st_reg_$s G52; r $s G52 $R results/L3/ar52/st_reg_$s $D52; done; }
(s18 G52 $D52; s18 Q49NOLIB $D49; s18 G51S $D51; s18 I51S $D51; s18 C29R $D43; s18 Q49 $D49) & (reg) & wait
echo done
