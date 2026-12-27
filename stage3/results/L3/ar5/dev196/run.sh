#!/bin/bash
# AR5: dev196 existing conditions with the integrated candidate I5 (= SS6 options)
cd /home/claude/neumann/stage3
export W=/home/claude/neumann/deploy/neumann_worker_ar5b O=results/L3/ar5/dev196
echo "list rel nat" | tr ' ' '\n' | xargs -P 2 -I{} bash -c 'd={}; python3 l3w_host.py LQYU $d $O/dev196_I5_${d}.json --worker $W --task-cpu 24 --ar3 results/L3/ar5/I5_OPTS.json > $O/dev196_I5_${d}.log 2>&1'
