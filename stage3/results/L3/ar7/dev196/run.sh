#!/bin/bash
# AR7: dev196 existing conditions with the integrated candidate I7 (= I7LC4 options)
cd /home/claude/neumann/stage3
export W=/home/claude/neumann/deploy/neumann_worker_ar7d O=results/L3/ar7/dev196
echo "list rel nat" | tr ' ' '\n' | xargs -P 2 -I{} bash -c 'd={}; python3 l3w_host.py LQYU $d $O/dev196_I7_${d}.json --worker $W --task-cpu 24 --ar3 results/L3/ar7/I7_OPTS.json > $O/dev196_I7_${d}.log 2>&1'
