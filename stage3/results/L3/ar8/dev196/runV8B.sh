#!/bin/bash
# AR8 C: dev196 existing conditions with V8B on ar8d
cd /home/claude/neumann/stage3
export W=/home/claude/neumann/deploy/neumann_worker_ar8d O=results/L3/ar8/dev196
echo "list rel nat" | tr ' ' '\n' | xargs -P 2 -I{} bash -c 'd={}; python3 l3w_host.py LQYU $d $O/dev196_V8B_${d}.json --worker $W --task-cpu 24 --ar3 results/L3/ar8/V8B_OPTS.json > $O/dev196_V8B_${d}.log 2>&1'
python3 l3ar4_dev196.py $O V8B > $O/judge_V8B.out 2>&1
