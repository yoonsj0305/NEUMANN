#!/bin/bash
# AR4 B: dev196 existing conditions (all observations, unlimited queries, 24 s per task) with the SS candidate
cd /home/claude/neumann/stage3
export W=/home/claude/neumann/deploy/neumann_worker_ar4b O=results/L3/ar4/dev196
echo "list rel nat" | tr ' ' '\n' | xargs -P 2 -I{} bash -c 'd={}; python3 l3w_host.py LQYU $d $O/dev196_SS_${d}.json --worker $W --task-cpu 24 --ar3 results/L3/ar4/SS_OPTS.json > $O/dev196_SS_${d}.log 2>&1'
