#!/bin/bash
# AR11 B: dev196 with B11 and, in the same time window, C11 (C10 options) on ar11a (B11 judged)
cd /home/claude/neumann/stage3
export W=/home/claude/neumann/deploy/neumann_worker_ar11a O=results/L3/ar11/dev196
for d in list rel nat; do for a in B11 C11; do echo "$a $d"; done; done | xargs -P 2 -L 1 bash -c 'python3 l3w_host.py LQYU $1 $O/dev196_${0}_${1}.json --worker $W --task-cpu 24 --ar3 results/L3/ar11/${0}_OPTS.json > $O/dev196_${0}_${1}.log 2>&1'
python3 l3ar4_dev196.py $O B11 > $O/judge_B11.out 2>&1
