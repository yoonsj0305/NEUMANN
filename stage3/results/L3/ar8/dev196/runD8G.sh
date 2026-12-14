#!/bin/bash
# AR8 C/D: dev196 existing conditions with D8G (A8 + gate_all) on ar8b
cd /home/claude/neumann/stage3
export W=/home/claude/neumann/deploy/neumann_worker_ar8b O=results/L3/ar8/dev196
echo "list rel nat" | tr ' ' '\n' | xargs -P 2 -I{} bash -c 'd={}; python3 l3w_host.py LQYU $d $O/dev196_D8G_${d}.json --worker $W --task-cpu 24 --ar3 results/L3/ar8/D8G_OPTS.json > $O/dev196_D8G_${d}.log 2>&1'
python3 l3ar4_dev196.py $O D8G > $O/judge_D8G.out 2>&1
