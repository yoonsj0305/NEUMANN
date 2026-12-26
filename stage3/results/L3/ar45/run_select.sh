#!/bin/bash
# AR45 selection: C29R alone on the S10 candidate pool (frozen deployment ar43a), then the frozen rule.
cd /home/claude/neumann/stage3
export AR3_DEV=/home/claude/neumann/deploy/neumann_worker_ar43a
O=results/L3/ar45/select; mkdir -p $O; S=results/L3/ar45/store_select; rm -rf $S; cp -r results/L3/ar30/store_warm $S
[ -f $O/S10_C29R.json ] || AR29_STORE=$S python3 l3ar_harness.py S10 C29R $O > $O/S10_C29R.log 2>&1
python3 l3ar45_lineages.py select
