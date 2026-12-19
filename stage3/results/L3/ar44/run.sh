#!/bin/bash
# AR44 main runs. C29R / C43NL / C43QL on the frozen deployment ar43a; C44S (shared evidence) on ar44a.
cd /home/claude/neumann/stage3
mk() { rm -rf $1; cp -r results/L3/ar30/store_warm $1; for f in $1/C29R_*.json; do [ $2 = C29R ] || cp $f ${f/C29R_/${2}_}; done; }
r() { [ -f $3/${1}_${2}.json ] || AR3_DEV=$5 AR29_STORE=$4 python3 l3ar_harness.py $1 $2 $3 > $3/${1}_${2}.log 2>&1; }
D43=/home/claude/neumann/deploy/neumann_worker_ar43a; D44=/home/claude/neumann/deploy/neumann_worker_ar44a
O=results/L3/ar44/runs; mkdir -p $O
newset() { a=$1; d=$2; for s in S7 S8B; do mk results/L3/ar44/st_${s}_$a $a; r $s $a $O results/L3/ar44/st_${s}_$a $d; done; }
reg() { R=results/L3/ar44/runs_reg; mkdir -p $R; mk results/L3/ar44/st_reg_old C44S
  for s in X21 X22 R24 L26 probe eval1 attention memory E1 E2 R1 R2 TC S1 S2 S3 S3N; do r $s C44S $R results/L3/ar44/st_reg_old $D44; done
  for s in S4 S5 S6B; do mk results/L3/ar44/st_reg_$s C44S; r $s C44S $R results/L3/ar44/st_reg_$s $D44; done; }
(newset C29R $D43; newset C43NL $D43; newset C43QL $D43; newset C44S $D44) & (reg) & wait
echo done
