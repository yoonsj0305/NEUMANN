#!/bin/bash
# AR51: S17 with C29R (ar43a), Q49I / Q49NOLIB (ar49a), G50I (ar50a), I51 / G51 (ar51a); I51 on the 26 regression sets.
cd /home/claude/neumann/stage3
D43=/home/claude/neumann/deploy/neumann_worker_ar43a; D49=/home/claude/neumann/deploy/neumann_worker_ar49a
D50=/home/claude/neumann/deploy/neumann_worker_ar50a; D51=/home/claude/neumann/deploy/neumann_worker_ar51a
mk() { rm -rf $1; mkdir -p $1; cp -r results/L3/ar30/store_warm/. $1/; for f in $1/C29R_*.json; do [ $2 = C29R ] || cp $f ${f/C29R_/${2}_}; done; }
r() { [ -f $3/${1}_${2}.json ] || AR3_DEV=$5 AR29_STORE=$4 python3 l3ar_harness.py $1 $2 $3 > $3/${1}_${2}.log 2>&1; }
O=results/L3/ar51/runs; R=results/L3/ar51/runs_reg; mkdir -p $O $R
s17() { a=$1; d=$2; mk results/L3/ar51/st_S17_$a $a; r S17 $a $O results/L3/ar51/st_S17_$a $d; }
reg() { mk results/L3/ar51/st_reg_old I51
  for s in X21 X22 R24 L26 probe eval1 attention memory E1 E2 R1 R2 TC S1 S2 S3 S3N; do r $s I51 $R results/L3/ar51/st_reg_old $D51; done
  for s in S4 S5 S6B S7 S8B S9 S10B S11 S12B; do mk results/L3/ar51/st_reg_$s I51; r $s I51 $R results/L3/ar51/st_reg_$s $D51; done; }
(s17 I51 $D51; s17 G51 $D51; s17 Q49NOLIB $D49; s17 G50I $D50; s17 C29R $D43; s17 Q49I $D49) & (reg) & wait
echo done
