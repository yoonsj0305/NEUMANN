#!/bin/bash
cd /home/claude/neumann/stage3
export AR3_DEV=/home/claude/neumann/deploy/neumann_worker_ar5b AR3_PROFILE=/home/claude/neumann/stage3/results/L3/ar6/prof
echo "E1 E2 R1 R2 eval1 probe attention memory" | tr ' ' '\n' | xargs -P 2 -I{} bash -c 'python3 l3ar_harness.py {} SS6 results/L3/ar6/profile_runs > results/L3/ar6/profile_runs/{}.log 2>&1'
