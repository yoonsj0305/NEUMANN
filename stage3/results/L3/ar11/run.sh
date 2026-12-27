#!/bin/bash
# AR11 runs on ar11a (contract, sealing section)
cd /home/claude/neumann/stage3
export AR3_DEV=/home/claude/neumann/deploy/neumann_worker_ar11a
S="eval1 probe attention memory E1 E2 R1 R2"
O=results/L3/ar11/runs; P1=results/L3/ar11/runsP/rep1; P2=results/L3/ar11/runsP/rep2
run() { python3 l3ar_harness.py $1 $2 $3 > $3/${1}_${2}.log 2>&1; }
( run S2 C11 $O; run S2 F11 $O; run S1 C11 $O; run S3 C11 $O
  for s in $S; do run $s C11 $P1; done; for s in $S; do run $s F11 $P1; done; for s in $S; do run $s B11 $P2; done ) &
( run S2 B11 $O; run S1 B11 $O; run S1 F11 $O; run S3 RIP0 $O
  for s in $S; do run $s B11 $P1; done; for s in $S; do run $s C11 $P2; done ) &
wait
echo done
