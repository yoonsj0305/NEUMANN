#!/bin/bash
# AR8 diagnosis only: py-spy raw stacks of I8 (residual cost map), deployment ar8d
cd /home/claude/neumann/stage3
export AR3_DEV=/home/claude/neumann/deploy/neumann_worker_ar8d AR3_PROFILE=/home/claude/neumann/stage3/results/L3/ar8/prof
for s in eval1 probe attention memory E1 E2 R1 R2; do python3 l3ar_harness.py $s I8 results/L3/ar8/profile_runs > results/L3/ar8/profile_runs/$s.log 2>&1; done
echo done
