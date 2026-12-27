#!/bin/bash
# AR4: dev196 existing conditions with the candidate SSR3 (SS + lazy K + revision)
cd /home/claude/neumann/stage3
export W=/home/claude/neumann/deploy/neumann_worker_ar4d O=results/L3/ar4/dev196
echo "list rel nat" | tr ' ' '\n' | xargs -P 2 -I{} bash -c 'd={}; python3 l3w_host.py LQYU $d $O/dev196_SSR3_${d}.json --worker $W --task-cpu 24 --ar3 results/L3/ar4/SSR3_OPTS.json > $O/dev196_SSR3_${d}.log 2>&1'
