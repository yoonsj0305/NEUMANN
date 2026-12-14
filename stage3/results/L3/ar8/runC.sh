#!/bin/bash
# AR8 C: V8 (= D8G + chain_virtual), deployment ar8c
cd /home/claude/neumann/stage3
export AR3_DEV=/home/claude/neumann/deploy/neumann_worker_ar8c
O=results/L3/ar8/runsC
for s in eval1 probe attention memory E1 E2 R1 R2; do python3 l3ar_harness.py $s V8 $O > $O/${s}_V8.log 2>&1; done
echo done
