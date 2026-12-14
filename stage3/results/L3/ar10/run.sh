#!/bin/bash
# AR10 C runs on ar10a (contract): paired repeated 174 (P), lineage sets (S1, TC), revision gates, then dev196 pair
cd /home/claude/neumann/stage3
export AR3_DEV=/home/claude/neumann/deploy/neumann_worker_ar10a
S="eval1 probe attention memory E1 E2 R1 R2"
run() { python3 l3ar_harness.py $1 $2 $3 > $3/${1}_${2}.log 2>&1; }
P1=results/L3/ar10/runsP/rep1; P2=results/L3/ar10/runsP/rep2; O=results/L3/ar10/runs
mkdir -p $P1 $P2
( for s in $S; do run $s BASE10 $P1; done; for s in $S; do run $s C10 $P2; done
  for f in S1 TC; do for a in BASE10 M10; do run $f $a $O; done; done
  for s in E1 E2 R1 R2; do run $s C10NOREV $O; done ) &
( for s in $S; do run $s C10 $P1; done; for s in $S; do run $s BASE10 $P2; done
  for f in S1 TC; do for a in C10 STDINCG C10MEMOFF; do run $f $a $O; done; done
  for s in R1 R2; do run $s C10MEMOFF $O; done ) &
wait
echo done
