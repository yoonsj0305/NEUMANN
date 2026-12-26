#!/bin/bash
# AR16 baseline check: C16 (= C10 + ripple_recursive + domain_guard + epistemic_labels) on ar16a, compared with F15 (ar15a)
cd /home/claude/neumann/stage3
export AR3_DEV=/home/claude/neumann/deploy/neumann_worker_ar16a
O=results/L3/ar16/C16/runs
for s in eval1 probe attention memory E1 E2 R1 R2 TC S1 S2 S3; do python3 l3ar_harness.py $s C16 $O > $O/${s}_C16.log 2>&1; done
echo done
