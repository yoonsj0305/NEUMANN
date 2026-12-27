#!/bin/bash
# AR54: OEIS54 (C29R, M54S, M54, STD), S19 / S18 (M54S, M54); M54S on the 26 regression sets.
cd /home/claude/neumann/stage3
D43=/home/claude/neumann/deploy/neumann_worker_ar43a
mk() { rm -rf $1; mkdir -p $1; cp -r results/L3/ar30/store_warm/. $1/; }
r() { [ -f $3/${1}_${2}.json ] || AR3_DEV=$5 AR29_STORE=$4 python3 l3ar_harness.py $1 $2 $3 > $3/${1}_${2}.log 2>&1; }
O=results/L3/ar54/runs; R=results/L3/ar54/runs_reg; mkdir -p $O $R
e() { mk results/L3/ar54/st_${1}_$2; r $1 $2 $O results/L3/ar54/st_${1}_$2 $3; }
reg() { mk results/L3/ar54/st_reg
  for s in X21 X22 R24 L26 probe eval1 attention memory E1 E2 R1 R2 TC S1 S2 S3 S3N S4 S5 S6B S7 S8B S9 S10B S11 S12B; do r $s M54S $R results/L3/ar54/st_reg $D43; done; }
(e OEIS54 C29R $D43; e OEIS54 M54S $D43; e OEIS54 M54 $D43; [ -f $O/OEIS54_STD.json ] || python3 l3std53.py OEIS54 STD $O > $O/OEIS54_STD.log 2>&1;
 e S19 M54S $D43; e S19 M54 $D43; e S18 M54S $D43; e S18 M54 $D43) & (reg) & wait
echo done
