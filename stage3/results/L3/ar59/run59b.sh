#!/bin/bash
cd /home/claude/neumann/stage3
O=results/L3/ar59/lruns
mkdir -p $O
r() { [ -f $O/${1}_${2}.json ] || python3 l3lst.py run $1 $2 $O > $O/${1}_${2}.log 2>&1; }
(r eval RES; r eval FIX) &
(r eval STD; r eval RES_RETAIN) &
wait; echo done
