#!/bin/bash
# AR44 selection: C29R alone on the S8 candidate pool (frozen deployment ar43a), then the frozen rule.
cd /home/claude/neumann/stage3
export AR3_DEV=/home/claude/neumann/deploy/neumann_worker_ar43a
O=results/L3/ar44/select; mkdir -p $O; S=results/L3/ar44/store_select; rm -rf $S; cp -r results/L3/ar30/store_warm $S
[ -f $O/S8_C29R.json ] || AR29_STORE=$S python3 l3ar_harness.py S8 C29R $O > $O/S8_C29R.log 2>&1
python3 l3ar44_lineages.py select
