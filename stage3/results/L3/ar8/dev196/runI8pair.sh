#!/bin/bash
# AR8 E/F: dev196 with I8 and, in the same time window, BASE8 (I5 options) on ar8d (cost pairing; BASE8 not judged)
cd /home/claude/neumann/stage3
export W=/home/claude/neumann/deploy/neumann_worker_ar8d O=results/L3/ar8/dev196
for d in list rel nat; do for a in I8 BASE8; do echo "$a $d"; done; done | xargs -P 2 -L 1 bash -c 'python3 l3w_host.py LQYU $1 $O/dev196_${0}_${1}.json --worker $W --task-cpu 24 --ar3 results/L3/ar8/${0}_OPTS.json > $O/dev196_${0}_${1}.log 2>&1'
python3 l3ar4_dev196.py $O I8 > $O/judge_I8.out 2>&1
