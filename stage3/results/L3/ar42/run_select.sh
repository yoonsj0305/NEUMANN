#!/bin/bash
# AR42 selection run: C29R alone on the S6 candidate pool, then the frozen rule (l3ar42_lineages.select).
cd /home/claude/neumann/stage3
export AR3_DEV=/home/claude/neumann/deploy/neumann_worker_ar42a
O=results/L3/ar42/select; mkdir -p $O; S=results/L3/ar42/store_select; rm -rf $S; cp -r results/L3/ar30/store_warm $S
[ -f $O/S6_C29R.json ] || AR29_STORE=$S python3 l3ar_harness.py S6 C29R $O > $O/S6_C29R.log 2>&1
python3 l3ar42_lineages.py select
