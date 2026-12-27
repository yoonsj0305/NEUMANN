#!/bin/bash
# AR8 A: dev196 existing conditions with A8 (I7E4 options + consts_snapshot) on ar8a
cd /home/claude/neumann/stage3
export W=/home/claude/neumann/deploy/neumann_worker_ar8a O=results/L3/ar8/dev196
echo "list rel nat" | tr ' ' '\n' | xargs -P 2 -I{} bash -c 'd={}; python3 l3w_host.py LQYU $d $O/dev196_A8_${d}.json --worker $W --task-cpu 24 --ar3 results/L3/ar8/A8_OPTS.json > $O/dev196_A8_${d}.log 2>&1'
python3 l3ar4_dev196.py $O A8 > $O/judge_A8.out 2>&1
