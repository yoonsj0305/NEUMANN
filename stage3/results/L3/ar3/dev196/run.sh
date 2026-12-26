#!/bin/bash
# AR3 f: dev196 regression of the integrated candidate I (= B2 base + reserve 4) under the existing conditions and under
# initial 16 / cap 16. Two at a time.
cd /home/claude/neumann/stage3
export W=/home/claude/neumann/deploy/neumann_worker_ar3g O=results/L3/ar3/dev196
echo "list:I nat:I rel:I list:I16 nat:I16 rel:I16" | tr ' ' '\n' | xargs -P 2 -I{} bash -c 'j={}; d=${j%%:*}; t=${j##*:}; extra=""; [ "$t" = "I16" ] && extra="--query-cap 16 --fit-n 16"; python3 l3w_host.py LQYU $d $O/dev196_${t}_${d}.json --worker $W --task-cpu 24 --ar3 results/L3/ar3/I_OPTS.json $extra > $O/dev196_${t}_${d}.log 2>&1'
