#!/bin/bash
# AR8 C: V8B (= V8 + virtual_rank), deployment ar8d
cd /home/claude/neumann/stage3
export AR3_DEV=/home/claude/neumann/deploy/neumann_worker_ar8d
O=results/L3/ar8/runsD
for s in eval1 probe attention memory E1 E2 R1 R2; do python3 l3ar_harness.py $s V8B $O > $O/${s}_V8B.log 2>&1; done
echo done
