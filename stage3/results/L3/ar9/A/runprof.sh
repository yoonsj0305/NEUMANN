#!/bin/bash
# AR8 diagnosis only: py-spy raw stacks of A9 (residual cost map), deployment ar9a
cd /home/claude/neumann/stage3
export AR3_DEV=/home/claude/neumann/deploy/neumann_worker_ar9a AR3_PROFILE=/home/claude/neumann/stage3/results/L3/ar9/A/prof
for s in eval1 probe attention memory E1 E2 R1 R2; do python3 l3ar_harness.py $s A9 results/L3/ar9/A/profile_runs > results/L3/ar9/A/profile_runs/$s.log 2>&1; done
echo done
